import io
import mimetypes
import secrets
import wave
from pathlib import Path
from typing import Optional, Tuple

from fastapi import HTTPException, status
from fastapi.responses import Response


IMAGE_MIME_MAP = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "gif": "image/gif",
    "webp": "image/webp",
}

VIDEO_MIME_MAP = {
    "mp4": "video/mp4",
    "mov": "video/quicktime",
    "webm": "video/webm",
}

AUDIO_MIME_MAP = {
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
    "ogg": "audio/ogg",
    "m4a": "audio/mp4",
}


def detect_image_ext(data: bytes, filename: str) -> Optional[str]:
    """Validate image extension and magic bytes (png, jpg/jpeg, gif, webp)."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""
    if ext == "jpeg":
        ext = "jpg"
    if ext not in IMAGE_MIME_MAP:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and ext == "png":
        return "png"
    if data[:3] == b"\xff\xd8\xff" and ext == "jpg":
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a") and ext == "gif":
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP" and ext == "webp":
        return "webp"
    return None


def detect_video_ext(data: bytes, filename: str) -> Optional[str]:
    """Validate video extension and magic bytes (mp4, mov, webm)."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""
    if ext not in VIDEO_MIME_MAP:
        return None
    if ext in ("mp4", "mov") and len(data) >= 12 and data[4:8] == b"ftyp":
        return ext
    if ext == "webm" and data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    return None


def detect_audio_ext(data: bytes, filename: str) -> Optional[str]:
    """Validate audio extension and magic bytes (mp3, wav, ogg, m4a)."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""
    if ext == "mp3" and (
        data[:3] == b"ID3"
        or (len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0)
    ):
        return "mp3"
    if ext == "wav" and len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if ext == "ogg" and data[:4] == b"OggS":
        return "ogg"
    if ext == "m4a" and len(data) >= 12 and data[4:8] == b"ftyp":
        return "m4a"
    return None


def extract_wav_duration(data: bytes) -> Optional[float]:
    """Compute exact WAV duration in seconds via stdlib wave, or None."""
    try:
        with wave.open(io.BytesIO(data), "rb") as wav_file:
            frames = wav_file.getnframes()
            rate = wav_file.getframerate()
            if rate > 0:
                return round(frames / float(rate), 2)
    except Exception:
        pass
    return None


def resolve_media_dir(base_dir: str) -> Path:
    """Resolve and ensure the media upload directory exists."""
    root = Path(base_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def resolve_safe_media_path(base_dir: str, filename: str) -> Path:
    """Resolve a stored filename safely inside base_dir, rejecting path traversal."""
    root = resolve_media_dir(base_dir)
    safe_name = Path(filename or "").name
    if not safe_name or safe_name in {".", ".."} or safe_name != filename:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid media file path")
    candidate = (root / safe_name).resolve()
    if not candidate.is_relative_to(root):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid media file path")
    return candidate


def save_media_bytes(base_dir: str, ext: str, data: bytes) -> Tuple[str, Path]:
    """Write bytes under a random 32-hex filename in base_dir and return (filename, path)."""
    root = resolve_media_dir(base_dir)
    stored_name = f"{secrets.token_hex(16)}.{ext}"
    target = (root / stored_name).resolve()
    target.write_bytes(data)
    return stored_name, target


def delete_media_file(base_dir: str, filename: Optional[str]) -> None:
    """Best-effort deletion of a stored media file."""
    if not filename:
        return
    try:
        path = resolve_safe_media_path(base_dir, filename)
        if path.is_file():
            path.unlink()
    except (OSError, HTTPException):
        pass


def build_range_response(
    file_path: Path,
    media_type: Optional[str],
    range_header: Optional[str],
) -> Response:
    """Serve full media bytes (200) or HTTP byte-range slice (206 / 416)."""
    if not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media file not found")

    data = file_path.read_bytes()
    size = len(data)
    guessed, _ = mimetypes.guess_type(str(file_path))
    ctype = media_type or guessed or "application/octet-stream"

    hdr = (range_header or "").strip()
    if hdr.startswith("bytes="):
        spec = hdr[len("bytes="):].split(",", 1)[0].split("-", 1)
        if len(spec) == 2:
            try:
                if size == 0:
                    return Response(
                        status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
                        headers={
                            "Content-Range": "bytes */0",
                            "Accept-Ranges": "bytes",
                        },
                    )
                if spec[0] == "" and spec[1] != "":
                    suffix_len = int(spec[1])
                    if suffix_len <= 0:
                        raise ValueError("invalid suffix length")
                    start = max(0, size - suffix_len)
                    end = size - 1
                else:
                    start = int(spec[0]) if spec[0] else 0
                    end = int(spec[1]) if spec[1] else size - 1
                end = min(end, size - 1)
                if start < 0 or start >= size or start > end:
                    return Response(
                        status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
                        headers={
                            "Content-Range": f"bytes */{size}",
                            "Accept-Ranges": "bytes",
                        },
                    )
                chunk = data[start : end + 1]
                return Response(
                    content=chunk,
                    status_code=status.HTTP_206_PARTIAL_CONTENT,
                    media_type=ctype,
                    headers={
                        "Accept-Ranges": "bytes",
                        "Content-Range": f"bytes {start}-{end}/{size}",
                    },
                )
            except ValueError:
                return Response(
                    status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
                    headers={
                        "Content-Range": f"bytes */{size}",
                        "Accept-Ranges": "bytes",
                    },
                )

    return Response(
        content=data,
        status_code=status.HTTP_200_OK,
        media_type=ctype,
        headers={"Accept-Ranges": "bytes"},
    )
