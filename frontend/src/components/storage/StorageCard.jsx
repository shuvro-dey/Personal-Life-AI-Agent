import React, { useEffect, useState, useRef } from "react";
import {
  Folder,
  MoreHorizontal,
  Star,
  Download,
  ExternalLink,
  Edit2,
  FolderInput,
  Share2,
  Trash2,
  RotateCcw,
  Info,
  Sparkles,
} from "lucide-react";
import { storageService } from "../../services/storageService";
import { useI18n } from "../../context/I18nContext";
import { formatBytes, formatStorageDate, getCategoryVisual } from "./storageUtils";

function CardMenu({ isOpen, onClose, items }) {
  const menuRef = useRef(null);

  useEffect(() => {
    if (!isOpen) return;
    const handleClickOutside = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        onClose();
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div
      ref={menuRef}
      onClick={(e) => e.stopPropagation()}
      className="absolute right-2 bottom-10 z-30 w-44 rounded-card-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-card-hover py-1.5 text-xs"
    >
      {items.map((action, idx) => {
        if (action.divider) {
          return <div key={`div-${idx}`} className="my-1 border-t border-edge-light dark:border-edge-dark" />;
        }
        const Icon = action.icon;
        return (
          <button
            key={action.label}
            type="button"
            onClick={() => {
              onClose();
              action.onClick();
            }}
            className={`w-full flex items-center gap-2.5 px-3 py-1.5 text-left transition-colors ${
              action.danger
                ? "text-status-danger hover:bg-red-50 dark:hover:bg-red-950/40"
                : "text-ink-primary dark:text-stone-200 hover:bg-surface-warm dark:hover:bg-stone-800"
            }`}
          >
            <Icon className="w-3.5 h-3.5 shrink-0 opacity-85" />
            <span className="truncate">{action.label}</span>
          </button>
        );
      })}
    </div>
  );
}

export function FolderCard({
  folder,
  isTrash = false,
  onOpen,
  onRename,
  onTrash,
  onRestore,
  onDeleteForever,
}) {
  const { t, formatNumber, language } = useI18n();
  const [menuOpen, setMenuOpen] = useState(false);

  const menuItems = isTrash
    ? [
        { label: t("storage.actions.restore"), icon: RotateCcw, onClick: () => onRestore(folder) },
        { divider: true },
        { label: t("storage.actions.deleteForever"), icon: Trash2, danger: true, onClick: () => onDeleteForever(folder) },
      ]
    : [
        { label: t("storage.actions.open"), icon: ExternalLink, onClick: () => onOpen(folder) },
        { label: t("storage.actions.rename"), icon: Edit2, onClick: () => onRename(folder) },
        { divider: true },
        { label: t("storage.actions.moveToTrash"), icon: Trash2, danger: true, onClick: () => onTrash(folder) },
      ];

  return (
    <div
      onClick={() => !isTrash && onOpen(folder)}
      className={`group relative rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-subtle hover:shadow-card-hover hover:border-edge-strong dark:hover:border-stone-600 transition-all duration-150 overflow-visible ${
        !isTrash ? "cursor-pointer" : ""
      }`}
    >
      <div className="h-28 rounded-t-card bg-gradient-to-br from-forest-50/70 via-surface-warm to-ochre-50 dark:from-stone-800 dark:via-surface-dark dark:to-ochre-700/20 flex items-center justify-center border-b border-edge-light/70 dark:border-edge-dark">
        <div className="w-12 h-12 rounded-card-sm bg-surface-light dark:bg-stone-900 border border-edge-light dark:border-edge-dark shadow-subtle flex items-center justify-center group-hover:scale-105 transition-transform duration-150">
          <Folder className="w-6 h-6 text-ochre-500 fill-ochre-200/70 dark:text-ochre-200 dark:fill-ochre-700/40" />
        </div>
      </div>

      <div className="p-3.5 flex items-start justify-between gap-2">
        <div className="min-w-0">
          <h4 className="text-xs sm:text-[13px] font-semibold text-ink-primary dark:text-stone-100 truncate" title={folder.name}>
            {folder.name}
          </h4>
          <p className="mt-0.5 text-[11px] text-ink-muted dark:text-stone-400 truncate">
            {formatNumber(folder.item_count)} {folder.item_count === 1 ? "item" : "items"} • {formatStorageDate(folder.created_at, language)}
          </p>
        </div>

        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            setMenuOpen((prev) => !prev);
          }}
          className="p-1.5 rounded-element text-ink-muted hover:text-ink-primary dark:hover:text-stone-100 hover:bg-stone-200/60 dark:hover:bg-stone-800 transition-colors shrink-0"
          aria-label="Folder actions"
        >
          <MoreHorizontal className="w-4 h-4" />
        </button>
      </div>

      <CardMenu isOpen={menuOpen} onClose={() => setMenuOpen(false)} items={menuItems} />
    </div>
  );
}

export function FileCard({
  file,
  isTrash = false,
  onOpen,
  onDownload,
  onRename,
  onMove,
  onShare,
  onToggleStar,
  onDetails,
  onTrash,
  onRestore,
  onDeleteForever,
}) {
  const { t, language } = useI18n();
  const [menuOpen, setMenuOpen] = useState(false);
  const [thumbUrl, setThumbUrl] = useState(null);

  const visual = getCategoryVisual(file.file_category);
  const CategoryIcon = visual.icon;
  const isPreviewableImage =
    file.file_category === "image" &&
    file.file_extension !== ".svg" &&
    file.size_bytes <= 8 * 1024 * 1024;

  useEffect(() => {
    let active = true;
    let createdUrl = null;

    if (isPreviewableImage && !isTrash) {
      storageService
        .fetchFileBlob(file.id, false)
        .then((blob) => {
          if (!active) return;
          createdUrl = URL.createObjectURL(blob);
          setThumbUrl(createdUrl);
        })
        .catch(() => {
          // Keep clean fallback icon
        });
    }

    return () => {
      active = false;
      if (createdUrl) {
        URL.revokeObjectURL(createdUrl);
      }
    };
  }, [file.id, isPreviewableImage, isTrash]);

  const canDownload = !file.is_shared_with_me || file.shared_permission !== "view";

  const menuItems = isTrash
    ? [
        { label: t("storage.actions.restore"), icon: RotateCcw, onClick: () => onRestore(file) },
        { label: t("storage.actions.details"), icon: Info, onClick: () => onDetails(file) },
        { divider: true },
        { label: t("storage.actions.deleteForever"), icon: Trash2, danger: true, onClick: () => onDeleteForever(file) },
      ]
    : file.is_shared_with_me
    ? [
        { label: t("storage.actions.open"), icon: ExternalLink, onClick: () => onOpen(file) },
        ...(canDownload ? [{ label: t("storage.actions.download"), icon: Download, onClick: () => onDownload(file) }] : []),
        { label: t("storage.actions.details"), icon: Info, onClick: () => onDetails(file) },
      ]
    : [
        { label: t("storage.actions.open"), icon: ExternalLink, onClick: () => onOpen(file) },
        { label: t("storage.actions.download"), icon: Download, onClick: () => onDownload(file) },
        { label: t("storage.actions.rename"), icon: Edit2, onClick: () => onRename(file) },
        { label: t("storage.actions.move"), icon: FolderInput, onClick: () => onMove(file) },
        { label: t("storage.actions.share"), icon: Share2, onClick: () => onShare(file) },
        {
          label: file.is_starred ? t("storage.actions.unstar") : t("storage.actions.star"),
          icon: Star,
          onClick: () => onToggleStar(file),
        },
        { label: t("storage.actions.details"), icon: Info, onClick: () => onDetails(file) },
        { divider: true },
        { label: t("storage.actions.moveToTrash"), icon: Trash2, danger: true, onClick: () => onTrash(file) },
      ];

  return (
    <div
      onClick={() => !isTrash && onOpen(file)}
      className={`group relative rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-subtle hover:shadow-card-hover hover:border-edge-strong dark:hover:border-stone-600 transition-all duration-150 overflow-visible ${
        !isTrash ? "cursor-pointer" : ""
      }`}
    >
      {/* Top Preview Area */}
      <div className={`relative h-28 rounded-t-card overflow-hidden border-b border-edge-light/70 dark:border-edge-dark ${visual.tintBg} flex items-center justify-center`}>
        {thumbUrl ? (
          <img
            src={thumbUrl}
            alt={file.original_name}
            className="w-full h-full object-cover group-hover:scale-[1.03] transition-transform duration-200"
          />
        ) : (
          <div className="w-12 h-12 rounded-card-sm bg-surface-light/90 dark:bg-stone-900/90 border border-edge-light dark:border-edge-dark shadow-subtle flex items-center justify-center group-hover:scale-105 transition-transform duration-150">
            <CategoryIcon className={`w-5 h-5 ${visual.iconColor}`} />
          </div>
        )}

        {/* Extension & AI-ready subtle badges */}
        <div className="absolute top-2 left-2 flex items-center gap-1">
          <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold uppercase bg-surface-light/90 dark:bg-stone-900/85 text-ink-secondary dark:text-stone-300 border border-edge-light/80 dark:border-edge-dark backdrop-blur-sm">
            {file.file_extension.replace(".", "")}
          </span>
          {file.has_extracted_text && (
            <span
              title="Indexed text available for future AI search & Q&A"
              className="p-1 rounded bg-forest-50/95 dark:bg-forest-900/80 text-forest-700 dark:text-forest-200 border border-forest-200/70 dark:border-forest-700/60"
            >
              <Sparkles className="w-2.5 h-2.5" />
            </span>
          )}
        </div>

        {/* Quick Star button */}
        {!isTrash && !file.is_shared_with_me && (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onToggleStar(file);
            }}
            className={`absolute top-2 right-2 p-1.5 rounded-full transition-all ${
              file.is_starred
                ? "bg-ochre-50 text-ochre-500 border border-ochre-200 shadow-subtle"
                : "opacity-0 group-hover:opacity-100 bg-surface-light/90 dark:bg-stone-900/85 text-ink-muted hover:text-ochre-500 border border-edge-light dark:border-edge-dark"
            }`}
            aria-label={file.is_starred ? "Unstar file" : "Star file"}
          >
            <Star className={`w-3.5 h-3.5 ${file.is_starred ? "fill-ochre-500 text-ochre-500" : ""}`} />
          </button>
        )}
      </div>

      {/* Footer Info */}
      <div className="p-3.5 flex items-start justify-between gap-2">
        <div className="min-w-0">
          <h4 className="text-xs sm:text-[13px] font-semibold text-ink-primary dark:text-stone-100 truncate" title={file.original_name}>
            {file.original_name}
          </h4>
          <p className="mt-0.5 text-[11px] text-ink-muted dark:text-stone-400 truncate">
            {formatBytes(file.size_bytes)} • {formatStorageDate(file.created_at, language)}
          </p>
          {file.is_shared_with_me && file.owner_name && (
            <p className="mt-1 text-[10px] font-medium text-forest-700 dark:text-forest-300 truncate">
              From {file.owner_name} ({file.shared_permission})
            </p>
          )}
          {!file.is_shared_with_me && file.folder_name && (
            <p className="mt-1 text-[10px] text-ink-secondary dark:text-stone-400 truncate">
              In {file.folder_name}
            </p>
          )}
        </div>

        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            setMenuOpen((prev) => !prev);
          }}
          className="p-1.5 rounded-element text-ink-muted hover:text-ink-primary dark:hover:text-stone-100 hover:bg-stone-200/60 dark:hover:bg-stone-800 transition-colors shrink-0"
          aria-label="File actions"
        >
          <MoreHorizontal className="w-4 h-4" />
        </button>
      </div>

      <CardMenu isOpen={menuOpen} onClose={() => setMenuOpen(false)} items={menuItems} />
    </div>
  );
}
