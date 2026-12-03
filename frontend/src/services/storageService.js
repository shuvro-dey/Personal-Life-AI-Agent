import api from "./api";

export const storageService = {
  async getUsage() {
    const res = await api.get("/storage/usage");
    return res.data;
  },

  async browseItems({
    section = "my_drive",
    folderId = null,
    search = "",
    category = "all",
    sortBy = "date",
    sortOrder = "desc",
  } = {}) {
    const params = {
      section,
      category,
      sort_by: sortBy,
      sort_order: sortOrder,
    };
    if (folderId !== null && folderId !== undefined) {
      params.folder_id = folderId;
    }
    if (search && search.trim()) {
      params.search = search.trim();
    }
    const res = await api.get("/storage/items", { params });
    return res.data;
  },

  async getFolders() {
    const res = await api.get("/storage/folders");
    return res.data;
  },

  async createFolder(name, parentId = null) {
    const res = await api.post("/storage/folders", {
      name,
      parent_id: parentId,
    });
    return res.data;
  },

  async updateFolder(folderId, payload) {
    const res = await api.patch(`/storage/folders/${folderId}`, payload);
    return res.data;
  },

  async trashFolder(folderId) {
    const res = await api.post(`/storage/folders/${folderId}/trash`);
    return res.data;
  },

  async restoreFolder(folderId) {
    const res = await api.post(`/storage/folders/${folderId}/restore`);
    return res.data;
  },

  async deleteFolderPermanently(folderId) {
    const res = await api.delete(`/storage/folders/${folderId}`);
    return res.data;
  },

  async uploadFiles(files, folderId = null, onProgress = null) {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append("files", file);
    });
    if (folderId !== null && folderId !== undefined) {
      formData.append("folder_id", String(folderId));
    }

    const res = await api.post("/storage/files/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(percent);
        }
      },
    });
    return res.data;
  },

  async getFileDetails(fileId) {
    const res = await api.get(`/storage/files/${fileId}`);
    return res.data;
  },

  async fetchFileBlob(fileId, download = false) {
    const res = await api.get(`/storage/files/${fileId}/content`, {
      params: { download },
      responseType: "blob",
      timeout: 60000,
    });
    return res.data;
  },

  async updateFile(fileId, payload) {
    const res = await api.patch(`/storage/files/${fileId}`, payload);
    return res.data;
  },

  async trashFile(fileId) {
    const res = await api.post(`/storage/files/${fileId}/trash`);
    return res.data;
  },

  async restoreFile(fileId) {
    const res = await api.post(`/storage/files/${fileId}/restore`);
    return res.data;
  },

  async deleteFilePermanently(fileId) {
    const res = await api.delete(`/storage/files/${fileId}`);
    return res.data;
  },

  async emptyTrash() {
    const res = await api.delete("/storage/trash");
    return res.data;
  },

  async shareFile(fileId, email, permission = "download") {
    const res = await api.post(`/storage/files/${fileId}/share`, {
      email,
      permission,
    });
    return res.data;
  },

  async revokeShare(fileId, shareId) {
    const res = await api.delete(`/storage/files/${fileId}/share/${shareId}`);
    return res.data;
  },

  async getFileAIContext(fileId) {
    const res = await api.get(`/storage/files/${fileId}/ai-context`);
    return res.data;
  },
};
