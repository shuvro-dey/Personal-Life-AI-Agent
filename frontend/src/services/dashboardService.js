import api from "./api";

export const dashboardService = {
  async getOverview() {
    const res = await api.get("/dashboard/overview");
    return res.data;
  },

  async executeCommand(query) {
    const res = await api.post("/dashboard/command", { query });
    return res.data;
  },

  async getAuditLogs(limit = 100) {
    const res = await api.get("/dashboard/audit-logs", { params: { limit } });
    return res.data;
  },

  async exportUserData() {
    const res = await api.get("/dashboard/export");
    return res.data;
  },

  async askAIAssistant(message, language = "en", file = null) {
    const formData = new FormData();
    formData.append("message", message);
    formData.append("language", language);
    if (file) {
      formData.append("file", file);
    }
    const res = await api.post("/dashboard/ai-chat", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 35000,
    });
    return res.data;
  },
};
