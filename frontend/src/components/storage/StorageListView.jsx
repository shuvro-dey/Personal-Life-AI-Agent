import React from "react";
import {
  Folder,
  Star,
  Download,
  ExternalLink,
  Edit2,
  FolderInput,
  Share2,
  Trash2,
  RotateCcw,
  Info,
} from "lucide-react";
import { useI18n } from "../../context/I18nContext";
import { formatBytes, formatStorageDate, getCategoryVisual } from "./storageUtils";

export function StorageListView({
  folders = [],
  files = [],
  isTrash = false,
  onOpenFolder,
  onRenameFolder,
  onTrashFolder,
  onRestoreFolder,
  onDeleteFolderForever,
  onOpenFile,
  onDownloadFile,
  onRenameFile,
  onMoveFile,
  onShareFile,
  onToggleStar,
  onDetailsFile,
  onTrashFile,
  onRestoreFile,
  onDeleteFileForever,
}) {
  const { t, formatNumber, language } = useI18n();

  return (
    <div className="bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card shadow-subtle overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-edge-light dark:border-edge-dark bg-surface-warm/80 dark:bg-stone-900/50 text-[11px] font-semibold uppercase tracking-wider text-ink-muted dark:text-stone-400">
              <th className="py-3 px-4">Name</th>
              <th className="py-3 px-3 hidden sm:table-cell">Type</th>
              <th className="py-3 px-3">Size</th>
              <th className="py-3 px-3 hidden md:table-cell">Uploaded</th>
              <th className="py-3 px-4 text-right">{t("common.actions")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-edge-light dark:divide-edge-dark text-xs sm:text-[13px]">
            {folders.map((folder) => (
              <tr
                key={`folder-${folder.id}`}
                onClick={() => !isTrash && onOpenFolder(folder)}
                className={`group hover:bg-surface-warm/70 dark:hover:bg-stone-800/40 transition-colors ${
                  !isTrash ? "cursor-pointer" : ""
                }`}
              >
                <td className="py-3 px-4">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-8 h-8 rounded-element bg-ochre-50 dark:bg-ochre-700/25 border border-ochre-200/70 dark:border-ochre-700/40 flex items-center justify-center shrink-0">
                      <Folder className="w-4 h-4 text-ochre-600 dark:text-ochre-200" />
                    </div>
                    <div className="min-w-0">
                      <p className="font-semibold text-ink-primary dark:text-stone-100 truncate">
                        {folder.name}
                      </p>
                      <p className="text-[11px] text-ink-muted dark:text-stone-400">
                        {formatNumber(folder.item_count)} {folder.item_count === 1 ? "item" : "items"}
                      </p>
                    </div>
                  </div>
                </td>
                <td className="py-3 px-3 hidden sm:table-cell text-xs text-ink-secondary dark:text-stone-400">
                  Folder
                </td>
                <td className="py-3 px-3 font-mono text-xs text-ink-muted dark:text-stone-400">
                  —
                </td>
                <td className="py-3 px-3 hidden md:table-cell text-xs text-ink-secondary dark:text-stone-400">
                  {formatStorageDate(folder.created_at, language)}
                </td>
                <td className="py-3 px-4 text-right" onClick={(e) => e.stopPropagation()}>
                  <div className="inline-flex items-center gap-1">
                    {isTrash ? (
                      <>
                        <button
                          type="button"
                          onClick={() => onRestoreFolder(folder)}
                          title={t("storage.actions.restore")}
                          className="p-1.5 rounded-element text-forest-700 dark:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900/40 transition-colors"
                        >
                          <RotateCcw className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => onDeleteFolderForever(folder)}
                          title={t("storage.actions.deleteForever")}
                          className="p-1.5 rounded-element text-status-danger hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          type="button"
                          onClick={() => onRenameFolder(folder)}
                          title={t("storage.actions.rename")}
                          className="p-1.5 rounded-element text-ink-muted hover:text-ink-primary dark:hover:text-stone-100 hover:bg-stone-200/60 dark:hover:bg-stone-800 transition-colors"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => onTrashFolder(folder)}
                          title={t("storage.actions.moveToTrash")}
                          className="p-1.5 rounded-element text-ink-muted hover:text-status-danger hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </>
                    )}
                  </div>
                </td>
              </tr>
            ))}

            {files.map((file) => {
              const visual = getCategoryVisual(file.file_category);
              const Icon = visual.icon;
              const canDownload = !file.is_shared_with_me || file.shared_permission !== "view";

              return (
                <tr
                  key={`file-${file.id}`}
                  onClick={() => !isTrash && onOpenFile(file)}
                  className={`group hover:bg-surface-warm/70 dark:hover:bg-stone-800/40 transition-colors ${
                    !isTrash ? "cursor-pointer" : ""
                  }`}
                >
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-3 min-w-0">
                      <div className={`w-8 h-8 rounded-element border flex items-center justify-center shrink-0 ${visual.badgeClass}`}>
                        <Icon className="w-4 h-4" />
                      </div>
                      <div className="min-w-0">
                        <div className="flex items-center gap-1.5">
                          <p className="font-medium text-ink-primary dark:text-stone-100 truncate max-w-[210px] sm:max-w-[300px]" title={file.original_name}>
                            {file.original_name}
                          </p>
                          {file.is_starred && !isTrash && (
                            <Star className="w-3 h-3 fill-ochre-500 text-ochre-500 shrink-0" />
                          )}
                        </div>
                        {file.is_shared_with_me && file.owner_name && (
                          <p className="text-[11px] text-forest-700 dark:text-forest-300">
                            Shared by {file.owner_name} ({file.shared_permission})
                          </p>
                        )}
                      </div>
                    </div>
                  </td>
                  <td className="py-3 px-3 hidden sm:table-cell">
                    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium capitalize border border-edge-light dark:border-edge-dark bg-surface-warm dark:bg-stone-900 text-ink-secondary dark:text-stone-300">
                      {file.file_category} ({file.file_extension})
                    </span>
                  </td>
                  <td className="py-3 px-3 font-mono text-xs text-ink-secondary dark:text-stone-300 whitespace-nowrap">
                    {formatBytes(file.size_bytes)}
                  </td>
                  <td className="py-3 px-3 hidden md:table-cell text-xs text-ink-secondary dark:text-stone-400 whitespace-nowrap">
                    {formatStorageDate(file.created_at, language)}
                  </td>
                  <td className="py-3 px-4 text-right" onClick={(e) => e.stopPropagation()}>
                    <div className="inline-flex items-center gap-1">
                      {isTrash ? (
                        <>
                          <button
                            type="button"
                            onClick={() => onRestoreFile(file)}
                            title={t("storage.actions.restore")}
                            className="p-1.5 rounded-element text-forest-700 dark:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900/40 transition-colors"
                          >
                            <RotateCcw className="w-3.5 h-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => onDeleteFileForever(file)}
                            title={t("storage.actions.deleteForever")}
                            className="p-1.5 rounded-element text-status-danger hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </>
                      ) : (
                        <>
                          <button
                            type="button"
                            onClick={() => onOpenFile(file)}
                            title={t("storage.actions.open")}
                            className="p-1.5 rounded-element text-ink-muted hover:text-forest-700 dark:hover:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900/40 transition-colors"
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                          </button>
                          {canDownload && (
                            <button
                              type="button"
                              onClick={() => onDownloadFile(file)}
                              title={t("storage.actions.download")}
                              className="p-1.5 rounded-element text-ink-muted hover:text-forest-700 dark:hover:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900/40 transition-colors"
                            >
                              <Download className="w-3.5 h-3.5" />
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => onDetailsFile(file)}
                            title={t("storage.actions.details")}
                            className="p-1.5 rounded-element text-ink-muted hover:text-ink-primary dark:hover:text-stone-100 hover:bg-stone-200/60 dark:hover:bg-stone-800 transition-colors"
                          >
                            <Info className="w-3.5 h-3.5" />
                          </button>
                          {!file.is_shared_with_me && (
                            <>
                              <button
                                type="button"
                                onClick={() => onToggleStar(file)}
                                title={file.is_starred ? t("storage.actions.unstar") : t("storage.actions.star")}
                                className="p-1.5 rounded-element text-ink-muted hover:text-ochre-500 hover:bg-ochre-50 dark:hover:bg-ochre-700/20 transition-colors"
                              >
                                <Star className={`w-3.5 h-3.5 ${file.is_starred ? "fill-ochre-500 text-ochre-500" : ""}`} />
                              </button>
                              <button
                                type="button"
                                onClick={() => onRenameFile(file)}
                                title={t("storage.actions.rename")}
                                className="p-1.5 rounded-element text-ink-muted hover:text-ink-primary dark:hover:text-stone-100 hover:bg-stone-200/60 dark:hover:bg-stone-800 transition-colors"
                              >
                                <Edit2 className="w-3.5 h-3.5" />
                              </button>
                              <button
                                type="button"
                                onClick={() => onMoveFile(file)}
                                title={t("storage.actions.move")}
                                className="p-1.5 rounded-element text-ink-muted hover:text-ink-primary dark:hover:text-stone-100 hover:bg-stone-200/60 dark:hover:bg-stone-800 transition-colors"
                              >
                                <FolderInput className="w-3.5 h-3.5" />
                              </button>
                              <button
                                type="button"
                                onClick={() => onShareFile(file)}
                                title={t("storage.actions.share")}
                                className="p-1.5 rounded-element text-ink-muted hover:text-forest-700 dark:hover:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900/40 transition-colors"
                              >
                                <Share2 className="w-3.5 h-3.5" />
                              </button>
                              <button
                                type="button"
                                onClick={() => onTrashFile(file)}
                                title={t("storage.actions.moveToTrash")}
                                className="p-1.5 rounded-element text-ink-muted hover:text-status-danger hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </button>
                            </>
                          )}
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
