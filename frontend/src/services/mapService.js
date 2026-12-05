import api from "./api";

export const mapService = {
  async getOverview() {
    const res = await api.get("/map/overview");
    return res.data;
  },

  async getGeoJSON(division = null) {
    const params = {};
    if (division && division !== "all") {
      params.division = division;
    }
    const res = await api.get("/map/geojson", { params });
    return res.data;
  },

  async getDistrictDetail(districtId) {
    const res = await api.get(`/map/districts/${encodeURIComponent(districtId)}`);
    return res.data;
  },

  async getDistrictWeather(districtId) {
    const res = await api.get(`/map/districts/${encodeURIComponent(districtId)}/weather`);
    return res.data;
  },

  async askDistrictAssistant(districtId, question, language = "en") {
    const res = await api.post(
      `/map/districts/${encodeURIComponent(districtId)}/ask`,
      { question, language },
      { timeout: 35000 }
    );
    return res.data;
  },
};
