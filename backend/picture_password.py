"""Picture password — AIVERSE auth (2026-12-08).

A user may log in with 1-3 pictures instead of, or in addition to, a
text password (auth_mode: password | picture | both; "both" means
both are set up and EITHER one logs you in).

Privacy / storage rule: the raw picture is NEVER stored — no file
write, no DB blob. Each picture is processed in memory and only
fingerprints + metadata are kept (picture_passwords table):
  * exact SHA-256 of the file bytes (all formats), and
  * for PNG, a perceptual 8x8 average-hash (aHash) decoded with the
    stdlib only (zlib + manual unfiltering), so a re-saved or
    slightly-noised copy of the same PNG still matches
    (Hamming distance <= AHASH_THRESHOLD of 64 bits).
  * format / width / height / size_bytes metadata.
JPEG/GIF/WebP are exact-file only: the same file must be presented
again. Edited, cropped or resized pictures may fail to match — that
is documented to the user, never papered over.

Stdlib only. No image library, no third-party API, zero cost.
"""
import base64
import hashlib
import secrets
import struct
import zlib

MAX_PICTURES = 3
MAX_PICTURE_BYTES = 5 * 1024 * 1024
AHASH_THRESHOLD = 8  # of 64 bits


# ------------------------------------------------------------ decoding

def decode_base64_picture(value):
    """Accept raw base64 or a data: URL. Returns bytes or raises
    ValueError with a user-facing message."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("each picture must be a base64 string")
    s = value.strip()
    if s.startswith("data:"):
        head, _, s = s.partition(",")
        if ";base64" not in head:
            raise ValueError("picture data URL must be base64")
    if len(s) > (MAX_PICTURE_BYTES * 4 // 3) + 1024:
        raise ValueError("picture is too large (max 5 MB each)")
    try:
        data = base64.b64decode(s, validate=True)
    except Exception:
        raise ValueError("picture is not valid base64")
    if not data:
        raise ValueError("picture is empty")
    if len(data) > MAX_PICTURE_BYTES:
        raise ValueError("picture is too large (max 5 MB each)")
    return data


def sniff_format(data):
    """Format from magic bytes (never from a filename)."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def _jpeg_dimensions(data):
    """Width/height from the first SOF marker, or (None, None)."""
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/1/2
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if i + 4 > len(data):
            break
        seglen = struct.unpack(">H", data[i + 2:i + 4])[0]
        if seglen < 2:
            break
        i += 2 + seglen
    return None, None


def _png_chunks(data):
    """Yield (type, payload) for a PNG, or raise ValueError."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    i = 8
    while i + 8 <= len(data):
        length = struct.unpack(">I", data[i:i + 4])[0]
        ctype = data[i + 4:i + 8]
        payload = data[i + 8:i + 8 + length]
        if len(payload) < length:
            raise ValueError("truncated PNG")
        yield ctype, payload
        i += 12 + length
        if ctype == b"IEND":
            break


def _png_grayscale(data):
    """Decode a PNG to (width, height, rows of 0-255 gray values).

    Supports colour types 0 (gray), 2 (RGB), 3 (palette), 4
    (gray+alpha), 6 (RGBA) at bit depth 8, and 16 (high byte).
    Interlaced (Adam7) and sub-byte depths return None — the caller
    then falls back to exact-hash matching only.
    """
    width = height = bit_depth = color_type = interlace = None
    palette = []
    idat = b""
    for ctype, payload in _png_chunks(data):
        if ctype == b"IHDR":
            (width, height, bit_depth, color_type, _comp, _filt,
             interlace) = struct.unpack(">IIBBBBB", payload[:13])
        elif ctype == b"PLTE":
            palette = [tuple(payload[j:j + 3])
                       for j in range(0, len(payload) - 2, 3)]
        elif ctype == b"IDAT":
            idat += payload
    if not width or not height or interlace:
        return None
    if bit_depth not in (8, 16):
        return None
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color_type)
    if channels is None:
        return None
    if width * height > 40_000_000:  # sanity cap against zip bombs
        return None
    try:
        raw = zlib.decompress(idat)
    except Exception:
        return None
    step = channels * (bit_depth // 8)       # bytes per pixel
    stride = width * step
    if len(raw) < height * (stride + 1):
        return None
    rows = []
    prev = bytearray(stride)
    pos = 0
    for _y in range(height):
        ftype = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += stride + 1
        if ftype == 1:      # Sub
            for x in range(step, stride):
                line[x] = (line[x] + line[x - step]) & 0xFF
        elif ftype == 2:    # Up
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 0xFF
        elif ftype == 3:    # Average
            for x in range(stride):
                left = line[x - step] if x >= step else 0
                line[x] = (line[x] + ((left + prev[x]) >> 1)) & 0xFF
        elif ftype == 4:    # Paeth
            for x in range(stride):
                a = line[x - step] if x >= step else 0
                b = prev[x]
                c = prev[x - step] if x >= step else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pred) & 0xFF
        elif ftype != 0:
            return None
        prev = line
        gray = []
        hi = 0 if bit_depth == 8 else 0  # 16-bit: high byte is first
        for x in range(width):
            o = x * step + hi
            if color_type == 0 or color_type == 4:
                gray.append(line[o])
            elif color_type == 3:
                idx = line[o]
                r, g, b = palette[idx] if idx < len(palette) else (0, 0, 0)
                gray.append((r * 299 + g * 587 + b * 114) // 1000)
            else:  # RGB / RGBA
                o2 = x * step
                s = 1 if bit_depth == 8 else 2
                r, g, b = line[o2], line[o2 + s], line[o2 + 2 * s]
                gray.append((r * 299 + g * 587 + b * 114) // 1000)
        rows.append(gray)
    return width, height, rows


def png_ahash(data):
    """64-bit average hash as 16 hex chars, or None if undecodable."""
    decoded = _png_grayscale(data)
    if decoded is None:
        return None
    width, height, rows = decoded
    cells = []
    for cy in range(8):
        y0, y1 = cy * height // 8, max(cy * height // 8 + 1, (cy + 1) * height // 8)
        for cx in range(8):
            x0, x1 = cx * width // 8, max(cx * width // 8 + 1, (cx + 1) * width // 8)
            total = count = 0
            for y in range(y0, min(y1, height)):
                row = rows[y]
                for x in range(x0, min(x1, width)):
                    total += row[x]
                    count += 1
            cells.append(total / count if count else 0)
    mean = sum(cells) / 64.0
    bits = 0
    for i, v in enumerate(cells):
        if v > mean:
            bits |= 1 << (63 - i)
    return "%016x" % bits


def analyse(data):
    """Fingerprint one picture. Returns dict of storable metadata
    (never the raw bytes). Raises ValueError on bad type."""
    fmt = sniff_format(data)
    if fmt is None:
        raise ValueError("picture must be a PNG, JPEG, GIF or WebP image")
    width = height = None
    ahash = None
    if fmt == "png":
        try:
            for ctype, payload in _png_chunks(data):
                if ctype == b"IHDR":
                    width, height = struct.unpack(">II", payload[:8])
                    break
        except ValueError:
            raise ValueError("picture is a damaged PNG")
        ahash = png_ahash(data)
    elif fmt == "jpeg":
        width, height = _jpeg_dimensions(data)
    elif fmt == "gif" and len(data) >= 10:
        width, height = struct.unpack("<HH", data[6:10])
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "ahash": ahash,
        "format": fmt,
        "width": width,
        "height": height,
        "size_bytes": len(data),
    }


def analyse_all(values):
    """Validate + fingerprint a list of 1-3 base64 pictures."""
    if not isinstance(values, list) or not (1 <= len(values) <= MAX_PICTURES):
        raise ValueError("choose 1 to 3 pictures")
    return [analyse(decode_base64_picture(v)) for v in values]


# ------------------------------------------------------------ matching

def _hamming(a_hex, b_hex):
    return bin(int(a_hex, 16) ^ int(b_hex, 16)).count("1")


def _one_matches(submitted, stored):
    if secrets.compare_digest(submitted["sha256"], stored["sha256"]):
        return True
    if submitted.get("ahash") and stored.get("ahash"):
        return _hamming(submitted["ahash"], stored["ahash"]) <= AHASH_THRESHOLD
    return False


def matches(submitted, stored):
    """Order-independent set match: same count, and every submitted
    picture matches a distinct stored picture (exact first, then
    perceptual). `stored` rows are dicts with sha256/ahash keys."""
    if not stored or len(submitted) != len(stored):
        return False
    remaining = list(stored)
    deferred = []
    for pic in submitted:
        hit = None
        for row in remaining:
            if secrets.compare_digest(pic["sha256"], row["sha256"]):
                hit = row
                break
        if hit is not None:
            remaining.remove(hit)
        else:
            deferred.append(pic)
    for pic in deferred:
        hit = None
        for row in remaining:
            if _one_matches(pic, row):
                hit = row
                break
        if hit is None:
            return False
        remaining.remove(hit)
    return not remaining


# ------------------------------------------------------------ storage

def store(conn, user_id, fingerprints):
    """Replace the user's picture password with these fingerprints.
    Caller commits. Raw pictures never reach this function."""
    conn.execute("DELETE FROM picture_passwords WHERE user_id=?", (user_id,))
    for slot, fp in enumerate(fingerprints, start=1):
        conn.execute(
            "INSERT INTO picture_passwords "
            "(user_id, slot, sha256, ahash, format, width, height, size_bytes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, slot, fp["sha256"], fp["ahash"], fp["format"],
             fp["width"], fp["height"], fp["size_bytes"]))


def load(conn, user_id):
    rows = conn.execute(
        "SELECT slot, sha256, ahash, format, width, height, size_bytes "
        "FROM picture_passwords WHERE user_id=? ORDER BY slot",
        (user_id,)).fetchall()
    return [dict(r) for r in rows]


def public_status(conn, user_id, auth_mode):
    """Status for the client — metadata only, never any hash."""
    pics = load(conn, user_id)
    return {
        "auth_mode": auth_mode,
        "picture_count": len(pics),
        "pictures": [{"slot": p["slot"], "format": p["format"],
                      "width": p["width"], "height": p["height"],
                      "size_bytes": p["size_bytes"]} for p in pics],
    }
