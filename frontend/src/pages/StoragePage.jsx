import React, { useState, useEffect, useCallback, useRef } from "react";
import {
  Upload,
  FolderPlus,
  Search,
  LayoutGrid,
  List,
  ChevronRight,
  ArrowUpDown,
  CloudUpload,
  Trash2,
  FolderOpen,
  Users,
  Clock,
  Star,
  Files,
  Loader2,
} from "lucide-react";
import { storageService } from "../services/storageService";
import { StorageSidebar } from "../components/storage/StorageSidebar";
import { FolderCard, FileCard } from "../components/storage/StorageCard";
import { StorageListView } from "../components/storage/StorageListView";
import {
  FolderFormModal,
  RenameFileModal,
  MoveFileModal,
  FilePreviewModal,
  FileDetailsModal,
  ShareFileModal,
} from "../components/storage/StorageModals";
import { Button } from "../components/common/Button";
import { ConfirmDialog } from "../components/common/ConfirmDialog";
import { EmptyState } from "../components/common/EmptyState";
import { useToast } from "../components/common/Toast";
import { useI18n } from "../context/I18nContext";

const SECTION_ICONS = {
  my_drive: FolderOpen,
  shared: Users,
  recent: Clock,
  starred: Star,
  trash: Trash2,
  all: Files,
};

export function StoragePage() {
  const { t } = useI18n();
  const { addToast } = useToast();
  const fileInputRef = useRef(null);

  const [section, setSection] = useState("my_drive");
  const [currentFolderId, setCurrentFolderId] = useState(null);
  const [breadcrumbs, setBreadcrumbs] = useState([]);
  const [folders, setFolders] = useState([]);
  const [files, setFiles] = useState([]);
  const [usage, setUsage] = useState(null);

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [sortBy, setSortBy] = useState("date");
  const [sortOrder, setSortOrder] = useState("desc");
  const [viewMode, setViewMode] = useState("grid");

  const [loading, setLoading] = useState(true);
  const [isDragging, setIsDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadFileNames, setUploadFileNames] = useState([]);

  // Modal states
  const [isCreateFolderOpen, setIsCreateFolderOpen] = useState(false);
  const [renameFolderTarget, setRenameFolderTarget] = useState(null);
  const [renameFileTarget, setRenameFileTarget] = useState(null);
  const [moveFileTarget, setMoveFileTarget] = useState(null);
  const [allActiveFolders, setAllActiveFolders] = useState([]);
  const [previewFileTarget, setPreviewFileTarget] = useState(null);
  const [detailsFileTarget, setDetailsFileTarget] = useState(null);
  const [shareFileTarget, setShareFileTarget] = useState(null);
  const [deleteConfirm, setDeleteConfirm] = useState(null); // { type: 'file'|'folder'|'empty_trash', target }
  const [actionLoading, setActionLoading] = useState(false);

  const loadStorage = useCallback(async () => {
    setLoading(true);
    try {
      const data = await storageService.browseItems({
        section,
        folderId: section === "my_drive" ? currentFolderId : null,
        search,
        category,
        sortBy,
        sortOrder,
      });
      setFolders(data.folders || []);
      setFiles(data.files || []);
      setBreadcrumbs(data.breadcrumbs || []);
      setUsage(data.usage || null);
    } catch (err) {
      addToast(err.response?.data?.detail || "Failed to load storage items.", "danger");
    } finally {
      setLoading(false);
    }
  }, [section, currentFolderId, search, category, sortBy, sortOrder, addToast]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadStorage();
    }, search ? 200 : 0);
    return () => clearTimeout(timer);
  }, [loadStorage, search]);

  const handleSelectSection = (nextSection) => {
    setSection(nextSection);
    if (nextSection !== "my_drive") {
      setCurrentFolderId(null);
    }
  };

  const handleOpenFolder = (folder) => {
    setSection("my_drive");
    setCurrentFolderId(folder.id);
  };

  const handleUploadList = async (fileList) => {
    const picked = Array.from(fileList || []);
    if (picked.length === 0) return;

    const maxBytes = 50 * 1024 * 1024;
    const oversized = picked.find((f) => f.size > maxBytes);
    if (oversized) {
      addToast(`"${oversized.name}" exceeds the 50 MB file size limit.`, "danger");
      return;
    }

    setUploading(true);
    setUploadProgress(0);
    setUploadFileNames(picked.map((f) => f.name));
    try {
      const targetFolder = section === "my_drive" ? currentFolderId : null;
      const uploaded = await storageService.uploadFiles(picked, targetFolder, (pct) => {
        setUploadProgress(pct);
      });
      addToast(
        uploaded.length === 1
          ? `Uploaded "${uploaded[0].original_name}".`
          : `Uploaded ${uploaded.length} files successfully.`,
        "success"
      );
      await loadStorage();
    } catch (err) {
      addToast(err.response?.data?.detail || "File upload failed.", "danger");
    } finally {
      setUploading(false);
      setUploadProgress(0);
      setUploadFileNames([]);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer?.files?.length) {
      handleUploadList(e.dataTransfer.files);
    }
  };

  const handleDownloadFile = async (file) => {
    try {
      const blob = await storageService.fetchFileBlob(file.id, true);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.original_name;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      addToast(err.response?.data?.detail || "Failed to download file.", "danger");
    }
  };

  const handleCreateFolder = async (name) => {
    setActionLoading(true);
    try {
      await storageService.createFolder(name, section === "my_drive" ? currentFolderId : null);
      addToast(`Folder "${name}" created.`, "success");
      setIsCreateFolderOpen(false);
      await loadStorage();
    } catch (err) {
      addToast(err.response?.data?.detail || "Could not create folder.", "danger");
    } finally {
      setActionLoading(false);
    }
  };

  const handleRenameFolder = async (name) => {
    if (!renameFolderTarget) return;
    setActionLoading(true);
    try {
      await storageService.updateFolder(renameFolderTarget.id, { name });
      addToast("Folder renamed.", "success");
      setRenameFolderTarget(null);
      await loadStorage();
    } catch (err) {
      addToast(err.response?.data?.detail || "Could not rename folder.", "danger");
    } finally {
      setActionLoading(false);
    }
  };

  const handleRenameFile = async (name) => {
    if (!renameFileTarget) return;
    setActionLoading(true);
    try {
      await storageService.updateFile(renameFileTarget.id, { original_name: name });
      addToast("File renamed.", "success");
      setRenameFileTarget(null);
      await loadStorage();
    } catch (err) {
      addToast(err.response?.data?.detail || "Could not rename file.", "danger");
    } finally {
      setActionLoading(false);
    }
  };

  const openMoveModal = async (file) => {
    setMoveFileTarget(file);
    try {
      const folderList = await storageService.getFolders();
      setAllActiveFolders(folderList);
    } catch {
      setAllActiveFolders([]);
    }
  };

  const handleMoveFile = async (destinationFolderId) => {
    if (!moveFileTarget) return;
    setActionLoading(true);
    try {
      const payload =
        destinationFolderId === null
          ? { move_to_root: true }
          : { folder_id: destinationFolderId };
      await storageService.updateFile(moveFileTarget.id, payload);
      addToast("File moved.", "success");
      setMoveFileTarget(null);
      await loadStorage();
    } catch (err) {
      addToast(err.response?.data?.detail || "Could not move file.", "danger");
    } finally {
      setActionLoading(false);
    }
  };

  const handleToggleStar = async (file) => {
    try {
      await storageService.updateFile(file.id, { is_starred: !file.is_starred });
      await loadStorage();
    } catch {
      addToast("Could not update star status.", "danger");
    }
  };

  const handleTrashFile = async (file) => {
    try {
      await storageService.trashFile(file.id);
      addToast(`Moved "${file.original_name}" to Trash.`, "info");
      await loadStorage();
    } catch {
      addToast("Could not move file to Trash.", "danger");
    }
  };

  const handleRestoreFile = async (file) => {
    try {
      await storageService.restoreFile(file.id);
      addToast(`Restored "${file.original_name}".`, "success");
      await loadStorage();
    } catch {
      addToast("Could not restore file.", "danger");
    }
  };

  const handleTrashFolder = async (folder) => {
    try {
      await storageService.trashFolder(folder.id);
      addToast(`Moved "${folder.name}" to Trash.`, "info");
      await loadStorage();
    } catch {
      addToast("Could not move folder to Trash.", "danger");
    }
  };

  const handleRestoreFolder = async (folder) => {
    try {
      await storageService.restoreFolder(folder.id);
      addToast(`Restored "${folder.name}".`, "success");
      await loadStorage();
    } catch {
      addToast("Could not restore folder.", "danger");
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteConfirm) return;
    setActionLoading(true);
    try {
      if (deleteConfirm.type === "file") {
        await storageService.deleteFilePermanently(deleteConfirm.target.id);
        addToast("File permanently deleted.", "success");
      } else if (deleteConfirm.type === "folder") {
        await storageService.deleteFolderPermanently(deleteConfirm.target.id);
        addToast("Folder permanently deleted.", "success");
      } else if (deleteConfirm.type === "empty_trash") {
        await storageService.emptyTrash();
        addToast("Trash emptied.", "success");
      }
      setDeleteConfirm(null);
      await loadStorage();
    } catch {
      addToast("Permanent delete failed.", "danger");
    } finally {
      setActionLoading(false);
    }
  };

  const isTrash = section === "trash";
  const hasItems = folders.length > 0 || files.length > 0;
  const EmptyIcon = SECTION_ICONS[section] || FolderOpen;

  return (
    <div className="space-y-6">
      {/* Reference Glass Header */}
      <header className="rounded-card-lg bg-gradient-to-br from-blue-50/80 via-surface-light to-surface-warm dark:from-blue-950/30 dark:via-surface-dark dark:to-surface-dark border border-edge-light dark:border-edge-dark p-6 shadow-subtle">
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-ink-primary dark:text-white">
          {t("storage.title")}
        </h1>
        <div className="mt-2 w-14 h-[4px] rounded-full bg-gradient-to-r from-blue-400 to-blue-700" />
        <p className="mt-3 text-xs sm:text-sm text-ink-secondary dark:text-slate-400 max-w-2xl leading-relaxed">
          {t("storage.subtitle")}
        </p>
      </header>

      {/* Main 2-Column Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-[240px_1fr] gap-6 items-start">
        {/* Left Navigation & Storage Usage */}
        <StorageSidebar
          activeSection={section}
          onSelectSection={handleSelectSection}
          usage={usage}
        />

        {/* Right Drive Canvas */}
        <div className="space-y-4 min-w-0">
          {/* Primary Action Buttons */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <input
                ref={fileInputRef}
                type="file"
                multiple
                className="hidden"
                onChange={(e) => handleUploadList(e.target.files)}
              />
              {!isTrash && (
                <>
                  <Button
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploading}
                  >
                    <Upload className="w-4 h-4" />
                    <span>{t("storage.upload")}</span>
                  </Button>

                  <Button
                    variant="secondary"
                    onClick={() => setIsCreateFolderOpen(true)}
                  >
                    <FolderPlus className="w-4 h-4 text-ochre-600 dark:text-ochre-200" />
                    <span>{t("storage.newFolder")}</span>
                  </Button>
                </>
              )}

              {isTrash && hasItems && (
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => setDeleteConfirm({ type: "empty_trash", target: null })}
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>{t("storage.emptyTrash")}</span>
                </Button>
              )}
            </div>

            {/* Segmented Grid / List Toggle */}
            <div className="inline-flex items-center p-1 rounded-card-sm bg-surface-sidebar dark:bg-stone-900 border border-edge-light dark:border-edge-dark">
              <button
                type="button"
                onClick={() => setViewMode("grid")}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-element text-xs font-medium transition-colors ${
                  viewMode === "grid"
                    ? "bg-forest-700 text-white shadow-subtle"
                    : "text-ink-secondary dark:text-stone-400 hover:text-ink-primary dark:hover:text-stone-200"
                }`}
              >
                <LayoutGrid className="w-3.5 h-3.5" />
                <span>{t("storage.views.grid")}</span>
              </button>
              <button
                type="button"
                onClick={() => setViewMode("list")}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-element text-xs font-medium transition-colors ${
                  viewMode === "list"
                    ? "bg-forest-700 text-white shadow-subtle"
                    : "text-ink-secondary dark:text-stone-400 hover:text-ink-primary dark:hover:text-stone-200"
                }`}
              >
                <List className="w-3.5 h-3.5" />
                <span>{t("storage.views.list")}</span>
              </button>
            </div>
          </div>

          {/* Search, Type Filter & Sort Toolbar */}
          <div className="grid grid-cols-1 sm:grid-cols-[1fr_auto_auto] gap-2.5">
            <div className="relative">
              <Search className="w-4 h-4 text-ink-muted absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder={t("storage.searchPlaceholder")}
                className="w-full h-10 pl-10 pr-3.5 text-xs sm:text-sm rounded-card-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-primary dark:text-stone-100 placeholder:text-ink-muted focus:outline-none focus:ring-2 focus:ring-forest-600/20 focus:border-forest-600"
              />
            </div>

            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              aria-label="Filter by file type"
              className="h-10 px-3 text-xs font-medium rounded-card-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-primary dark:text-stone-100 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
            >
              <option value="all">{t("storage.filters.all")}</option>
              <option value="document">{t("storage.filters.document")}</option>
              <option value="image">{t("storage.filters.image")}</option>
              <option value="audio">{t("storage.filters.audio")}</option>
              <option value="video">{t("storage.filters.video")}</option>
              <option value="archive">{t("storage.filters.archive")}</option>
            </select>

            <div className="flex items-center gap-1.5">
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                aria-label="Sort files"
                className="h-10 px-3 text-xs font-medium rounded-card-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-primary dark:text-stone-100 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
              >
                <option value="date">{t("storage.sort.date")}</option>
                <option value="name">{t("storage.sort.name")}</option>
                <option value="size">{t("storage.sort.size")}</option>
              </select>

              <button
                type="button"
                onClick={() => setSortOrder((prev) => (prev === "desc" ? "asc" : "desc"))}
                title={sortOrder === "desc" ? "Descending" : "Ascending"}
                className="h-10 w-10 flex items-center justify-center rounded-card-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-secondary dark:text-stone-300 hover:bg-surface-warm dark:hover:bg-stone-800 transition-colors"
              >
                <ArrowUpDown className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          {/* Drag-and-drop Upload Zone */}
          {!isTrash && section !== "shared" && (
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={handleDrop}
              onClick={() => !uploading && fileInputRef.current?.click()}
              className={`rounded-card border-2 border-dashed px-4 py-4 text-center cursor-pointer transition-all duration-150 ${
                isDragging
                  ? "border-forest-700 bg-forest-50/80 dark:bg-forest-900/30 scale-[1.005]"
                  : "border-edge-strong dark:border-edge-dark bg-surface-sidebar/50 dark:bg-surface-dark/40 hover:border-forest-600/60 hover:bg-forest-50/30 dark:hover:bg-stone-900/60"
              }`}
            >
              {uploading ? (
                <div className="max-w-md mx-auto space-y-2">
                  <div className="flex items-center justify-between text-xs font-medium text-forest-800 dark:text-forest-200">
                    <span className="truncate">{t("storage.uploading")} ({uploadFileNames.join(", ")})</span>
                    <span className="font-mono ml-2 shrink-0">{uploadProgress}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-page-light dark:bg-stone-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-forest-700 dark:bg-forest-500 transition-all duration-150"
                      style={{ width: `${uploadProgress}%` }}
                    />
                  </div>
                </div>
              ) : (
                <div className="flex flex-col sm:flex-row items-center justify-center gap-2 text-xs">
                  <CloudUpload className="w-4 h-4 text-forest-700 dark:text-forest-300 shrink-0" />
                  <span className="font-semibold text-ink-primary dark:text-stone-200">
                    {t("storage.dropzoneTitle")}
                  </span>
                  <span className="text-[11px] text-ink-muted dark:text-stone-400">
                    — {t("storage.dropzoneHint")}
                  </span>
                </div>
              )}
            </div>
          )}

          {/* Section Title & Breadcrumbs */}
          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            {section === "my_drive" && breadcrumbs.length > 0 ? (
              <nav className="flex flex-wrap items-center gap-1 text-xs font-semibold text-ink-primary dark:text-stone-100">
                {breadcrumbs.map((crumb, index) => {
                  const isLast = index === breadcrumbs.length - 1;
                  return (
                    <React.Fragment key={crumb.id ?? "root"}>
                      {index > 0 && <ChevronRight className="w-3.5 h-3.5 text-ink-muted" />}
                      <button
                        type="button"
                        onClick={() => setCurrentFolderId(crumb.id)}
                        className={`px-2 py-1 rounded-element transition-colors ${
                          isLast
                            ? "text-ink-primary dark:text-stone-100 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark"
                            : "text-ink-secondary dark:text-stone-400 hover:text-forest-700 dark:hover:text-forest-300 hover:bg-surface-warm dark:hover:bg-stone-800"
                        }`}
                      >
                        {index === 0 ? t("storage.sections.my_drive") : crumb.name}
                      </button>
                    </React.Fragment>
                  );
                })}
              </nav>
            ) : (
              <h2 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
                {t(`storage.sections.${section}`)}
              </h2>
            )}
          </div>

          {/* Content Area */}
          {loading ? (
            <div className="py-14 flex flex-col items-center justify-center gap-2 text-xs text-ink-muted dark:text-stone-400">
              <Loader2 className="w-5 h-5 animate-spin text-forest-700 dark:text-forest-300" />
              <span>{t("common.loading")}</span>
            </div>
          ) : !hasItems ? (
            <EmptyState
              icon={EmptyIcon}
              title={t(`storage.empty.${section}`)}
              description={t(`storage.empty.${section}Desc`)}
              actionLabel={
                !isTrash && section !== "shared" ? t("storage.upload") : undefined
              }
              onAction={
                !isTrash && section !== "shared"
                  ? () => fileInputRef.current?.click()
                  : undefined
              }
            />
          ) : viewMode === "grid" ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
              {folders.map((folder) => (
                <FolderCard
                  key={`folder-${folder.id}`}
                  folder={folder}
                  isTrash={isTrash}
                  onOpen={handleOpenFolder}
                  onRename={setRenameFolderTarget}
                  onTrash={handleTrashFolder}
                  onRestore={handleRestoreFolder}
                  onDeleteForever={(target) => setDeleteConfirm({ type: "folder", target })}
                />
              ))}

              {files.map((file) => (
                <FileCard
                  key={`file-${file.id}`}
                  file={file}
                  isTrash={isTrash}
                  onOpen={setPreviewFileTarget}
                  onDownload={handleDownloadFile}
                  onRename={setRenameFileTarget}
                  onMove={openMoveModal}
                  onShare={setShareFileTarget}
                  onToggleStar={handleToggleStar}
                  onDetails={setDetailsFileTarget}
                  onTrash={handleTrashFile}
                  onRestore={handleRestoreFile}
                  onDeleteForever={(target) => setDeleteConfirm({ type: "file", target })}
                />
              ))}
            </div>
          ) : (
            <StorageListView
              folders={folders}
              files={files}
              isTrash={isTrash}
              onOpenFolder={handleOpenFolder}
              onRenameFolder={setRenameFolderTarget}
              onTrashFolder={handleTrashFolder}
              onRestoreFolder={handleRestoreFolder}
              onDeleteFolderForever={(target) => setDeleteConfirm({ type: "folder", target })}
              onOpenFile={setPreviewFileTarget}
              onDownloadFile={handleDownloadFile}
              onRenameFile={setRenameFileTarget}
              onMoveFile={openMoveModal}
              onShareFile={setShareFileTarget}
              onToggleStar={handleToggleStar}
              onDetailsFile={setDetailsFileTarget}
              onTrashFile={handleTrashFile}
              onRestoreFile={handleRestoreFile}
              onDeleteFileForever={(target) => setDeleteConfirm({ type: "file", target })}
            />
          )}
        </div>
      </div>

      {/* Modals */}
      <FolderFormModal
        isOpen={isCreateFolderOpen}
        onClose={() => setIsCreateFolderOpen(false)}
        mode="create"
        onSubmit={handleCreateFolder}
        loading={actionLoading}
      />

      <FolderFormModal
        isOpen={Boolean(renameFolderTarget)}
        onClose={() => setRenameFolderTarget(null)}
        mode="rename"
        initialName={renameFolderTarget?.name || ""}
        onSubmit={handleRenameFolder}
        loading={actionLoading}
      />

      <RenameFileModal
        isOpen={Boolean(renameFileTarget)}
        onClose={() => setRenameFileTarget(null)}
        file={renameFileTarget}
        onSubmit={handleRenameFile}
        loading={actionLoading}
      />

      <MoveFileModal
        isOpen={Boolean(moveFileTarget)}
        onClose={() => setMoveFileTarget(null)}
        file={moveFileTarget}
        folders={allActiveFolders}
        onSubmit={handleMoveFile}
        loading={actionLoading}
      />

      <FilePreviewModal
        isOpen={Boolean(previewFileTarget)}
        onClose={() => setPreviewFileTarget(null)}
        file={previewFileTarget}
        onDownload={handleDownloadFile}
      />

      <FileDetailsModal
        isOpen={Boolean(detailsFileTarget)}
        onClose={() => setDetailsFileTarget(null)}
        file={detailsFileTarget}
      />

      <ShareFileModal
        isOpen={Boolean(shareFileTarget)}
        onClose={() => setShareFileTarget(null)}
        file={shareFileTarget}
        onShareAdded={loadStorage}
        onShareRevoked={loadStorage}
      />

      <ConfirmDialog
        isOpen={Boolean(deleteConfirm)}
        onClose={() => setDeleteConfirm(null)}
        onConfirm={handleConfirmDelete}
        loading={actionLoading}
        title={
          deleteConfirm?.type === "empty_trash"
            ? t("storage.emptyTrash")
            : t("storage.actions.deleteForever")
        }
        itemName={deleteConfirm?.target?.original_name || deleteConfirm?.target?.name}
        message={
          deleteConfirm?.type === "empty_trash"
            ? "Permanently delete all items in Trash? This action cannot be undone and will free up storage space."
            : undefined
        }
      />
    </div>
  );
}
