import React, { useEffect, useState } from "react";
import {
  Folder,
  Download,
  Loader2,
  Share2,
  Trash2,
  Sparkles,
  FileText,
  HardDrive,
} from "lucide-react";
import { Modal } from "../common/Modal";
import { Button } from "../common/Button";
import { Input } from "../common/Input";
import { storageService } from "../../services/storageService";
import { formatBytes, formatStorageDate, getCategoryVisual } from "./storageUtils";
import { useI18n } from "../../context/I18nContext";

export function FolderFormModal({
  isOpen,
  onClose,
  mode = "create",
  initialName = "",
  onSubmit,
  loading = false,
}) {
  const { t } = useI18n();
  const [name, setName] = useState(initialName);

  useEffect(() => {
    if (isOpen) setName(initialName || "");
  }, [isOpen, initialName]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    onSubmit(name.trim());
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={mode === "create" ? t("storage.newFolder") : t("storage.actions.rename")}
      maxWidth="max-w-md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          label="Folder name"
          placeholder="e.g. Semester Documents"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
          autoFocus
        />
        <div className="flex justify-end gap-2 pt-2 border-t border-edge-light dark:border-edge-dark">
          <Button variant="secondary" onClick={onClose} disabled={loading}>
            {t("common.cancel")}
          </Button>
          <Button type="submit" loading={loading}>
            {mode === "create" ? t("common.create") : t("common.save")}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function RenameFileModal({ isOpen, onClose, file, onSubmit, loading = false }) {
  const { t } = useI18n();
  const [name, setName] = useState("");

  useEffect(() => {
    if (isOpen && file) setName(file.original_name || "");
  }, [isOpen, file]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    onSubmit(name.trim());
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t("storage.actions.rename")}
      maxWidth="max-w-md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          label="File name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
          autoFocus
        />
        <div className="flex justify-end gap-2 pt-2 border-t border-edge-light dark:border-edge-dark">
          <Button variant="secondary" onClick={onClose} disabled={loading}>
            {t("common.cancel")}
          </Button>
          <Button type="submit" loading={loading}>
            {t("common.save")}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function MoveFileModal({ isOpen, onClose, file, folders = [], onSubmit, loading = false }) {
  const { t } = useI18n();
  const [targetFolderId, setTargetFolderId] = useState("root");

  useEffect(() => {
    if (isOpen && file) {
      setTargetFolderId(file.folder_id ? String(file.folder_id) : "root");
    }
  }, [isOpen, file]);

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit(targetFolderId === "root" ? null : Number(targetFolderId));
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t("storage.actions.move")}
      description={file ? file.original_name : ""}
      maxWidth="max-w-md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="space-y-1.5 max-h-64 overflow-y-auto pr-1">
          <button
            type="button"
            onClick={() => setTargetFolderId("root")}
            className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-element border text-xs font-medium text-left transition-colors ${
              targetFolderId === "root"
                ? "bg-forest-50 dark:bg-forest-900/30 border-forest-600 text-forest-800 dark:text-forest-100"
                : "border-edge-light dark:border-edge-dark text-ink-primary dark:text-stone-200 hover:bg-surface-warm dark:hover:bg-stone-800"
            }`}
          >
            <HardDrive className="w-4 h-4 text-forest-700 dark:text-forest-300 shrink-0" />
            <span>{t("storage.sections.my_drive")} (Root)</span>
          </button>

          {folders.map((folder) => (
            <button
              key={folder.id}
              type="button"
              onClick={() => setTargetFolderId(String(folder.id))}
              className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-element border text-xs font-medium text-left transition-colors ${
                targetFolderId === String(folder.id)
                  ? "bg-forest-50 dark:bg-forest-900/30 border-forest-600 text-forest-800 dark:text-forest-100"
                  : "border-edge-light dark:border-edge-dark text-ink-primary dark:text-stone-200 hover:bg-surface-warm dark:hover:bg-stone-800"
              }`}
            >
              <Folder className="w-4 h-4 text-ochre-600 dark:text-ochre-200 shrink-0" />
              <span className="truncate">{folder.name}</span>
            </button>
          ))}
        </div>

        <div className="flex justify-end gap-2 pt-2 border-t border-edge-light dark:border-edge-dark">
          <Button variant="secondary" onClick={onClose} disabled={loading}>
            {t("common.cancel")}
          </Button>
          <Button type="submit" loading={loading}>
            {t("common.confirm")}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function FilePreviewModal({ isOpen, onClose, file, onDownload }) {
  const { t, language } = useI18n();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [blobUrl, setBlobUrl] = useState(null);
  const [textContent, setTextContent] = useState(null);

  const ext = (file?.file_extension || "").toLowerCase();
  const isText = [".txt", ".md", ".csv", ".json"].includes(ext);
  const isPdf = ext === ".pdf";
  const isImage = file?.file_category === "image" && ext !== ".svg";
  const isAudio = file?.file_category === "audio";
  const isVideo = file?.file_category === "video";
  const canPreview = isText || isPdf || isImage || isAudio || isVideo;
  const canDownload = !file?.is_shared_with_me || file?.shared_permission !== "view";

  useEffect(() => {
    let active = true;
    let objectUrl = null;

    if (!isOpen || !file || !canPreview) {
      setBlobUrl(null);
      setTextContent(null);
      setError(null);
      return;
    }

    setLoading(true);
    setError(null);
    setTextContent(null);
    setBlobUrl(null);

    storageService
      .fetchFileBlob(file.id, false)
      .then(async (blob) => {
        if (!active) return;
        if (isText) {
          const text = await blob.text();
          if (active) setTextContent(text);
        } else {
          objectUrl = URL.createObjectURL(blob);
          setBlobUrl(objectUrl);
        }
      })
      .catch(() => {
        if (active) setError("Could not load file preview.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [isOpen, file, canPreview, isText]);

  if (!file) return null;

  const visual = getCategoryVisual(file.file_category);
  const CategoryIcon = visual.icon;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={file.original_name}
      description={`${formatBytes(file.size_bytes)} • ${formatStorageDate(file.created_at, language)}`}
      maxWidth="max-w-3xl"
    >
      <div className="space-y-4">
        <div className="min-h-[260px] max-h-[65vh] rounded-card-sm border border-edge-light dark:border-edge-dark bg-page-light dark:bg-stone-950/60 overflow-auto flex items-center justify-center p-3">
          {loading ? (
            <div className="flex flex-col items-center gap-2 text-xs text-ink-secondary dark:text-stone-400">
              <Loader2 className="w-5 h-5 animate-spin text-forest-700 dark:text-forest-300" />
              <span>Loading preview...</span>
            </div>
          ) : error ? (
            <p className="text-xs text-status-danger">{error}</p>
          ) : !canPreview ? (
            <div className="text-center py-8 px-4 space-y-3">
              <div className="w-12 h-12 rounded-card-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark mx-auto flex items-center justify-center">
                <CategoryIcon className={`w-6 h-6 ${visual.iconColor}`} />
              </div>
              <p className="text-xs text-ink-secondary dark:text-stone-300">
                Inline preview is not available for <span className="font-mono">{file.file_extension}</span> files.
              </p>
              {canDownload && (
                <Button size="sm" onClick={() => onDownload(file)}>
                  <Download className="w-3.5 h-3.5" />
                  <span>{t("storage.actions.download")}</span>
                </Button>
              )}
            </div>
          ) : isImage && blobUrl ? (
            <img src={blobUrl} alt={file.original_name} className="max-w-full max-h-[58vh] rounded-element object-contain" />
          ) : isPdf && blobUrl ? (
            <iframe src={blobUrl} title={file.original_name} className="w-full h-[58vh] rounded-element border-0" />
          ) : isAudio && blobUrl ? (
            <div className="w-full max-w-md py-8 px-4 space-y-4 text-center">
              <div className="w-14 h-14 rounded-full bg-ochre-50 dark:bg-ochre-700/30 text-ochre-600 dark:text-ochre-200 mx-auto flex items-center justify-center">
                <CategoryIcon className="w-6 h-6" />
              </div>
              <audio controls src={blobUrl} className="w-full" />
            </div>
          ) : isVideo && blobUrl ? (
            <video controls src={blobUrl} className="w-full max-h-[58vh] rounded-element bg-black" />
          ) : isText && textContent !== null ? (
            <pre className="w-full text-xs text-ink-primary dark:text-stone-200 whitespace-pre-wrap font-mono p-3 leading-relaxed">
              {textContent}
            </pre>
          ) : null}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-edge-light dark:border-edge-dark">
          <div className="flex items-center gap-2 text-[11px] text-ink-muted dark:text-stone-400">
            {file.has_extracted_text && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-forest-50 dark:bg-forest-900/40 text-forest-700 dark:text-forest-200 border border-forest-200/70 dark:border-forest-800/40">
                <Sparkles className="w-3 h-3" />
                <span>AI text index ready</span>
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            {canDownload && (
              <Button variant="secondary" size="sm" onClick={() => onDownload(file)}>
                <Download className="w-3.5 h-3.5" />
                <span>{t("storage.actions.download")}</span>
              </Button>
            )}
            <Button size="sm" onClick={onClose}>
              {t("common.close")}
            </Button>
          </div>
        </div>
      </div>
    </Modal>
  );
}

export function FileDetailsModal({ isOpen, onClose, file }) {
  const { t, language } = useI18n();
  const [details, setDetails] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!isOpen || !file) return;
    setLoading(true);
    storageService
      .getFileDetails(file.id)
      .then((data) => setDetails(data))
      .catch(() => setDetails(file))
      .finally(() => setLoading(false));
  }, [isOpen, file]);

  if (!file) return null;
  const info = details || file;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t("storage.actions.details")}
      description={info.original_name}
      maxWidth="max-w-lg"
    >
      {loading ? (
        <div className="py-8 flex justify-center">
          <Loader2 className="w-5 h-5 animate-spin text-forest-700 dark:text-forest-300" />
        </div>
      ) : (
        <div className="space-y-4 text-xs">
          <div className="grid grid-cols-2 gap-3 p-3.5 rounded-card-sm bg-surface-warm dark:bg-stone-900/50 border border-edge-light dark:border-edge-dark">
            <div>
              <p className="text-ink-muted dark:text-stone-400">Category</p>
              <p className="mt-0.5 font-semibold capitalize text-ink-primary dark:text-stone-100">
                {info.file_category} ({info.file_extension})
              </p>
            </div>
            <div>
              <p className="text-ink-muted dark:text-stone-400">Size</p>
              <p className="mt-0.5 font-mono font-semibold text-ink-primary dark:text-stone-100">
                {formatBytes(info.size_bytes)}
              </p>
            </div>
            <div>
              <p className="text-ink-muted dark:text-stone-400">MIME Type</p>
              <p className="mt-0.5 font-mono text-ink-primary dark:text-stone-100 truncate">
                {info.mime_type}
              </p>
            </div>
            <div>
              <p className="text-ink-muted dark:text-stone-400">Uploaded</p>
              <p className="mt-0.5 text-ink-primary dark:text-stone-100">
                {formatStorageDate(info.created_at, language)}
              </p>
            </div>
            {info.folder_name && (
              <div>
                <p className="text-ink-muted dark:text-stone-400">Location</p>
                <p className="mt-0.5 text-ink-primary dark:text-stone-100">{info.folder_name}</p>
              </div>
            )}
            <div>
              <p className="text-ink-muted dark:text-stone-400">AI Indexing</p>
              <p className="mt-0.5 text-ink-primary dark:text-stone-100">
                {info.has_extracted_text ? "Extracted text ready" : "Metadata indexed"}
              </p>
            </div>
          </div>

          {info.sha256_hash && (
            <div className="p-3 rounded-card-sm border border-edge-light dark:border-edge-dark bg-surface-light dark:bg-stone-900/30">
              <p className="text-[11px] text-ink-muted dark:text-stone-400 mb-1">SHA-256 Checksum</p>
              <p className="font-mono text-[11px] break-all text-ink-secondary dark:text-stone-300">
                {info.sha256_hash}
              </p>
            </div>
          )}

          {info.extracted_text_preview && (
            <div className="p-3 rounded-card-sm border border-edge-light dark:border-edge-dark bg-surface-light dark:bg-stone-900/30 space-y-1.5">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold text-forest-700 dark:text-forest-300">
                <FileText className="w-3.5 h-3.5" />
                <span>Extracted Document Text Preview (AI-Ready)</span>
              </div>
              <p className="text-[11px] text-ink-secondary dark:text-stone-300 leading-relaxed line-clamp-4">
                {info.extracted_text_preview}
              </p>
            </div>
          )}

          <div className="flex justify-end pt-2 border-t border-edge-light dark:border-edge-dark">
            <Button size="sm" onClick={onClose}>
              {t("common.close")}
            </Button>
          </div>
        </div>
      )}
    </Modal>
  );
}

export function ShareFileModal({ isOpen, onClose, file, onShareAdded, onShareRevoked }) {
  const { t } = useI18n();
  const [email, setEmail] = useState("");
  const [permission, setPermission] = useState("download");
  const [shares, setShares] = useState([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isOpen || !file) return;
    setEmail("");
    setError("");
    setLoading(true);
    storageService
      .getFileDetails(file.id)
      .then((data) => setShares(data.shares || []))
      .catch(() => setShares([]))
      .finally(() => setLoading(false));
  }, [isOpen, file]);

  const handleShare = async (e) => {
    e.preventDefault();
    if (!email.trim() || !file) return;
    setSubmitting(true);
    setError("");
    try {
      const created = await storageService.shareFile(file.id, email.trim(), permission);
      setShares((prev) => {
        const filtered = prev.filter((s) => s.id !== created.id);
        return [...filtered, created];
      });
      setEmail("");
      if (onShareAdded) onShareAdded();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not share file with this email.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRevoke = async (shareId) => {
    if (!file) return;
    try {
      await storageService.revokeShare(file.id, shareId);
      setShares((prev) => prev.filter((s) => s.id !== shareId));
      if (onShareRevoked) onShareRevoked();
    } catch {
      setError("Failed to revoke share permission.");
    }
  };

  if (!file) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t("storage.actions.share")}
      description={file.original_name}
      maxWidth="max-w-md"
    >
      <div className="space-y-4">
        <form onSubmit={handleShare} className="space-y-3">
          <Input
            label="Recipient email (registered user)"
            type="email"
            placeholder="colleague@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={error}
            required
          />

          <div className="flex items-center gap-2">
            <select
              value={permission}
              onChange={(e) => setPermission(e.target.value)}
              className="flex-1 h-9 px-3 text-xs rounded-element border border-edge-light dark:border-edge-dark bg-surface-light dark:bg-stone-900 text-ink-primary dark:text-stone-100 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
            >
              <option value="download">Can view & download</option>
              <option value="view">View only</option>
            </select>
            <Button type="submit" size="sm" loading={submitting}>
              <Share2 className="w-3.5 h-3.5" />
              <span>Share</span>
            </Button>
          </div>
        </form>

        <div className="border-t border-edge-light dark:border-edge-dark pt-3 space-y-2">
          <p className="text-xs font-semibold text-ink-secondary dark:text-stone-300">
            Shared access ({shares.length})
          </p>
          {loading ? (
            <div className="py-3 flex justify-center">
              <Loader2 className="w-4 h-4 animate-spin text-forest-700" />
            </div>
          ) : shares.length === 0 ? (
            <p className="text-xs text-ink-muted dark:text-stone-400">
              Private file — only you can access it.
            </p>
          ) : (
            <div className="space-y-1.5 max-h-40 overflow-y-auto">
              {shares.map((s) => (
                <div
                  key={s.id}
                  className="flex items-center justify-between gap-2 px-3 py-2 rounded-element bg-surface-warm dark:bg-stone-900/50 border border-edge-light dark:border-edge-dark text-xs"
                >
                  <div className="min-w-0">
                    <p className="font-medium text-ink-primary dark:text-stone-100 truncate">
                      {s.shared_with_name}
                    </p>
                    <p className="text-[11px] text-ink-muted dark:text-stone-400 truncate">
                      {s.shared_with_email} • {s.permission}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleRevoke(s.id)}
                    className="p-1.5 rounded-element text-ink-muted hover:text-status-danger hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
                    title="Revoke access"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}
