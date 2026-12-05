import React, { useState, useEffect, useMemo, useRef } from "react";
import { motion } from "framer-motion";
import {
  MapPin,
  LayoutGrid,
  Star,
  Search,
  Layers,
  Box,
  Plus,
  Minus,
  Crosshair,
  Loader2,
  Map as MapIcon,
} from "lucide-react";
import { mapService } from "../services/mapService";
import { BangladeshMapCanvas } from "../components/map/BangladeshMapCanvas";
import { DistrictDetailPanel } from "../components/map/DistrictDetailPanel";
import { useI18n } from "../context/I18nContext";
import { useToast } from "../components/common/Toast";

const QUICK_DISTRICT_IDS = ["dhaka", "coxs-bazar", "sylhet", "chattogram", "bandarban", "khulna"];

export function MapPage() {
  const { t, language, formatNumber } = useI18n();
  const { addToast } = useToast();

  const [overview, setOverview] = useState(null);
  const [geojson, setGeojson] = useState(null);
  const [loading, setLoading] = useState(true);

  const [viewMode, setViewMode] = useState("3d");
  const [activeDivision, setActiveDivision] = useState("all");
  const [selectedDistrictId, setSelectedDistrictId] = useState(null);

  const [searchText, setSearchText] = useState("");
  const [searchFocused, setSearchFocused] = useState(false);
  const searchBoxRef = useRef(null);

  const [weather, setWeather] = useState(null);
  const [weatherLoading, setWeatherLoading] = useState(false);

  const [aiAnswer, setAiAnswer] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");

  const [zoomSignal, setZoomSignal] = useState(0);
  const [zoomDelta, setZoomDelta] = useState(0);
  const [resetSignal, setResetSignal] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);

    Promise.all([mapService.getOverview(), mapService.getGeoJSON()])
      .then(([ov, geo]) => {
        if (!active) return;
        setOverview(ov);
        setGeojson(geo);
      })
      .catch(() => {
        if (active) addToast("Failed to load Bangladesh map data.", "danger");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [addToast]);

  useEffect(() => {
    const onOutside = (e) => {
      if (searchBoxRef.current && !searchBoxRef.current.contains(e.target)) {
        setSearchFocused(false);
      }
    };
    document.addEventListener("mousedown", onOutside);
    return () => document.removeEventListener("mousedown", onOutside);
  }, []);

  const districts = overview?.districts || [];
  const divisions = overview?.divisions || [];

  const selectedDistrict = useMemo(
    () => districts.find((d) => d.id === selectedDistrictId) || null,
    [districts, selectedDistrictId]
  );

  const quickDistricts = useMemo(() => {
    if (activeDivision !== "all") {
      return districts.filter((d) => d.division_en === activeDivision);
    }
    return QUICK_DISTRICT_IDS.map((id) => districts.find((d) => d.id === id)).filter(Boolean);
  }, [districts, activeDivision]);

  const searchMatches = useMemo(() => {
    const q = searchText.trim().toLowerCase();
    if (!q) return [];
    return districts
      .filter((d) => {
        if (d.name_en.toLowerCase().includes(q)) return true;
        if (d.name_bn.includes(searchText.trim())) return true;
        if (d.geo_name.toLowerCase().includes(q)) return true;
        if ((d.aliases || []).some((a) => a.toLowerCase().includes(q))) return true;
        return false;
      })
      .slice(0, 8);
  }, [districts, searchText]);

  // Fetch live weather whenever selected district changes
  useEffect(() => {
    if (!selectedDistrictId) {
      setWeather(null);
      setAiAnswer("");
      setAiError("");
      return;
    }

    let active = true;
    setWeatherLoading(true);
    setAiAnswer("");
    setAiError("");

    mapService
      .getDistrictWeather(selectedDistrictId)
      .then((res) => {
        if (active) setWeather(res);
      })
      .catch(() => {
        if (active) {
          setWeather({
            available: false,
            error: "Could not retrieve live weather data.",
          });
        }
      })
      .finally(() => {
        if (active) setWeatherLoading(false);
      });

    return () => {
      active = false;
    };
  }, [selectedDistrictId]);

  const handleSelectDistrict = (districtId) => {
    setSelectedDistrictId(districtId);
    setSearchFocused(false);
    const match = districts.find((d) => d.id === districtId);
    if (match) {
      setSearchText(language === "bn" ? match.name_bn : match.name_en);
    }
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    if (searchMatches.length > 0) {
      handleSelectDistrict(searchMatches[0].id);
    } else if (searchText.trim()) {
      addToast("No matching district found in Bangla or English.", "info");
    }
  };

  const handleSelectDivision = (divName) => {
    setActiveDivision(divName);
    setSelectedDistrictId(null);
  };

  const handleResetView = () => {
    setActiveDivision("all");
    setSelectedDistrictId(null);
    setSearchText("");
    setResetSignal((n) => n + 1);
  };

  const handleAskAI = async (question) => {
    if (!selectedDistrictId) return;
    setAiLoading(true);
    setAiError("");
    try {
      const res = await mapService.askDistrictAssistant(selectedDistrictId, question, language);
      setAiAnswer(res.answer);
    } catch (err) {
      setAiError(err.response?.data?.detail || "AI District Assistant could not respond right now.");
    } finally {
      setAiLoading(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Premium Light-Blue & White Hero Banner */}
      <motion.section
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
        className="relative overflow-hidden rounded-[22px] bg-gradient-to-br from-sky-50 via-white to-blue-100/80 dark:from-slate-900 dark:via-slate-900 dark:to-sky-950/60 border border-sky-200/90 dark:border-sky-900/60 p-5 sm:p-6 shadow-[0_14px_36px_-14px_rgba(37,99,235,0.2)]"
      >
        {/* Decorative Bangladesh Monument & Sky Backdrop */}
        <svg
          aria-hidden="true"
          viewBox="0 0 360 150"
          className="hidden md:block absolute right-0 bottom-0 h-full w-80 pointer-events-none opacity-85"
        >
          <defs>
            <linearGradient id="skyFade" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#bae6fd" stopOpacity="0.15" />
              <stop offset="100%" stopColor="#60a5fa" stopOpacity="0.32" />
            </linearGradient>
          </defs>
          <path d="M40 150 Q160 80 360 115 L360 150 Z" fill="url(#skyFade)" />
          <path d="M180 128 L235 28 L290 128 Z" fill="#93c5fd" opacity="0.4" />
          <path d="M210 128 L235 28 L260 128 Z" fill="#3b82f6" opacity="0.22" />
          <rect x="295" y="42" width="4" height="82" rx="2" fill="#475569" opacity="0.45" />
          <rect x="299" y="44" width="44" height="26" rx="3" fill="#15803d" opacity="0.82" />
          <circle cx="319" cy="57" r="7.5" fill="#dc2626" opacity="0.9" />
        </svg>

        <div className="relative z-10 space-y-5">
          {/* Title Row */}
          <div className="flex items-start gap-4">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-600 text-white flex items-center justify-center shadow-md shrink-0">
              <MapIcon className="w-7 h-7 stroke-[2]" />
            </div>
            <div className="min-w-0">
              <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white leading-tight">
                {t("map.title")}
              </h1>
              <p className="mt-1 text-xs sm:text-sm text-slate-600 dark:text-slate-300 max-w-2xl leading-relaxed">
                {t("map.subtitle")}
              </p>
            </div>
          </div>

          {/* 3 Statistics Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 max-w-3xl">
            <div className="flex items-center gap-3.5 px-4 py-3 rounded-2xl bg-white/90 dark:bg-slate-800/85 border border-sky-200/80 dark:border-slate-700 shadow-sm backdrop-blur-sm">
              <div className="w-10 h-10 rounded-full bg-blue-600 text-white flex items-center justify-center shrink-0 shadow-sm">
                <MapPin className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xl font-extrabold text-slate-900 dark:text-white leading-none">
                  {formatNumber(overview?.total_districts ?? 64)}
                </p>
                <p className="mt-1 text-xs font-medium text-slate-500 dark:text-slate-400">
                  {t("map.statsDistricts")}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3.5 px-4 py-3 rounded-2xl bg-white/90 dark:bg-slate-800/85 border border-emerald-200/80 dark:border-slate-700 shadow-sm backdrop-blur-sm">
              <div className="w-10 h-10 rounded-full bg-emerald-500 text-white flex items-center justify-center shrink-0 shadow-sm">
                <LayoutGrid className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xl font-extrabold text-slate-900 dark:text-white leading-none">
                  {formatNumber(overview?.total_divisions ?? 8)}
                </p>
                <p className="mt-1 text-xs font-medium text-slate-500 dark:text-slate-400">
                  {t("map.statsDivisions")}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3.5 px-4 py-3 rounded-2xl bg-white/90 dark:bg-slate-800/85 border border-violet-200/80 dark:border-slate-700 shadow-sm backdrop-blur-sm">
              <div className="w-10 h-10 rounded-full bg-violet-600 text-white flex items-center justify-center shrink-0 shadow-sm">
                <Star className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xl font-extrabold text-slate-900 dark:text-white leading-none">
                  {formatNumber(overview?.total_famous_places ?? 192)}
                </p>
                <p className="mt-1 text-xs font-medium text-slate-500 dark:text-slate-400">
                  {t("map.statsFamous")}
                </p>
              </div>
            </div>
          </div>
        </div>
      </motion.section>

      {/* Search Bar + Flat/3D Switch + Zoom Controls */}
      <div className="flex flex-col lg:flex-row lg:items-center gap-3">
        <form
          ref={searchBoxRef}
          onSubmit={handleSearchSubmit}
          className="relative flex-1 flex items-center gap-2 p-1.5 rounded-full bg-white/95 dark:bg-slate-900 border border-sky-200 dark:border-slate-700 shadow-sm"
        >
          <Search className="w-4 h-4 text-slate-400 ml-3 shrink-0" />
          <input
            type="text"
            value={searchText}
            onFocus={() => setSearchFocused(true)}
            onChange={(e) => {
              setSearchText(e.target.value);
              setSearchFocused(true);
            }}
            placeholder={t("map.searchPlaceholder")}
            className="flex-1 h-9 bg-transparent text-xs sm:text-sm text-slate-800 dark:text-slate-100 placeholder:text-slate-400 focus:outline-none"
          />
          <button
            type="submit"
            className="h-9 px-5 rounded-full bg-gradient-to-r from-blue-600 to-sky-500 hover:from-blue-700 hover:to-sky-600 text-white text-xs sm:text-sm font-semibold inline-flex items-center gap-1.5 shadow-sm transition-all shrink-0"
          >
            <Search className="w-3.5 h-3.5" />
            <span>{t("common.search")}</span>
          </button>

          {/* Search Autocomplete Dropdown */}
          {searchFocused && searchMatches.length > 0 && (
            <div className="absolute left-3 right-3 top-full mt-2 z-30 rounded-2xl bg-white dark:bg-slate-900 border border-sky-200 dark:border-slate-700 shadow-xl py-1.5 max-h-64 overflow-y-auto">
              {searchMatches.map((d) => (
                <button
                  key={d.id}
                  type="button"
                  onClick={() => handleSelectDistrict(d.id)}
                  className="w-full px-4 py-2 text-left flex items-center justify-between gap-2 hover:bg-sky-50 dark:hover:bg-slate-800 transition-colors text-xs"
                >
                  <span className="font-semibold text-slate-800 dark:text-slate-100">
                    {d.name_en} <span className="text-blue-600 dark:text-sky-300">({d.name_bn})</span>
                  </span>
                  <span className="inline-flex items-center gap-1.5 text-[11px] text-slate-500 dark:text-slate-400">
                    <span
                      className="w-2 h-2 rounded-full"
                      style={{ backgroundColor: d.division_color }}
                    />
                    <span>{language === "bn" ? d.division_bn : d.division_en}</span>
                  </span>
                </button>
              ))}
            </div>
          )}
        </form>

        {/* View Mode + Zoom Controls */}
        <div className="flex items-center justify-between sm:justify-end gap-2.5">
          {/* Flat / 3D Pill */}
          <div className="inline-flex items-center p-1 rounded-full bg-white dark:bg-slate-900 border border-sky-200 dark:border-slate-700 shadow-sm">
            <button
              type="button"
              onClick={() => setViewMode("flat")}
              className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold transition-all ${
                viewMode === "flat"
                  ? "bg-gradient-to-r from-blue-600 to-sky-500 text-white shadow-sm"
                  : "text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white"
              }`}
            >
              <Layers className="w-3.5 h-3.5" />
              <span>{t("map.viewFlat")}</span>
            </button>
            <button
              type="button"
              onClick={() => setViewMode("3d")}
              className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold transition-all ${
                viewMode === "3d"
                  ? "bg-gradient-to-r from-blue-600 to-sky-500 text-white shadow-sm"
                  : "text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white"
              }`}
            >
              <Box className="w-3.5 h-3.5" />
              <span>{t("map.view3d")}</span>
            </button>
          </div>

          {/* Zoom In / Out / Reset */}
          <div className="inline-flex items-center p-1 rounded-full bg-white dark:bg-slate-900 border border-sky-200 dark:border-slate-700 shadow-sm gap-0.5">
            <button
              type="button"
              onClick={() => {
                setZoomDelta(1);
                setZoomSignal((n) => n + 1);
              }}
              title="Zoom in"
              aria-label="Zoom in"
              className="w-8 h-8 rounded-full flex items-center justify-center text-slate-700 dark:text-slate-200 hover:bg-sky-50 dark:hover:bg-slate-800 transition-colors"
            >
              <Plus className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => {
                setZoomDelta(-1);
                setZoomSignal((n) => n + 1);
              }}
              title="Zoom out"
              aria-label="Zoom out"
              className="w-8 h-8 rounded-full flex items-center justify-center text-slate-700 dark:text-slate-200 hover:bg-sky-50 dark:hover:bg-slate-800 transition-colors"
            >
              <Minus className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={handleResetView}
              title="Reset view"
              aria-label="Reset map view"
              className="w-8 h-8 rounded-full flex items-center justify-center text-slate-700 dark:text-slate-200 hover:bg-sky-50 dark:hover:bg-slate-800 transition-colors"
            >
              <Crosshair className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* 8 Divisions Filter Bar */}
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => handleSelectDivision("all")}
          className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold border transition-all ${
            activeDivision === "all"
              ? "bg-sky-100 dark:bg-sky-900/50 border-blue-400 text-blue-800 dark:text-sky-200 shadow-sm"
              : "bg-white/90 dark:bg-slate-900 border-sky-200/80 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-sky-300"
          }`}
        >
          <LayoutGrid className="w-3.5 h-3.5 text-blue-600 dark:text-sky-400" />
          <span>{t("map.allDivisions")}</span>
        </button>

        {divisions.map((div) => {
          const isActive = activeDivision === div.name_en;
          return (
            <button
              key={div.id}
              type="button"
              onClick={() => handleSelectDivision(div.name_en)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium border transition-all ${
                isActive
                  ? "bg-white dark:bg-slate-800 border-blue-500 text-slate-900 dark:text-white shadow-sm ring-2 ring-blue-500/20"
                  : "bg-white/90 dark:bg-slate-900 border-sky-200/80 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:border-sky-300"
              }`}
            >
              <span
                className="w-2.5 h-2.5 rounded-full shrink-0"
                style={{ backgroundColor: div.color }}
              />
              <span>{language === "bn" ? div.name_bn : div.name_en}</span>
            </button>
          );
        })}
      </div>

      {/* Map Canvas & District Information Panel */}
      {loading ? (
        <div className="py-20 flex flex-col items-center justify-center gap-2.5 text-xs text-slate-500 dark:text-slate-400 rounded-[20px] bg-white/80 dark:bg-slate-900/60 border border-sky-200/80 dark:border-slate-800">
          <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
          <span>Loading Bangladesh 64-district GeoJSON boundaries...</span>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
          <div className="lg:col-span-7">
            <BangladeshMapCanvas
              geojson={geojson}
              viewMode={viewMode}
              activeDivision={activeDivision}
              selectedDistrictId={selectedDistrictId}
              onSelectDistrict={handleSelectDistrict}
              zoomSignal={zoomSignal}
              zoomDelta={zoomDelta}
              resetSignal={resetSignal}
              language={language}
            />
          </div>

          <div className="lg:col-span-5">
            <DistrictDetailPanel
              district={selectedDistrict}
              weather={weather}
              weatherLoading={weatherLoading}
              onClearSelection={() => setSelectedDistrictId(null)}
              onAskAI={handleAskAI}
              aiAnswer={aiAnswer}
              aiLoading={aiLoading}
              aiError={aiError}
              quickDistricts={quickDistricts}
              activeDivision={activeDivision}
              onSelectQuickDistrict={handleSelectDistrict}
              language={language}
            />
          </div>
        </div>
      )}
    </div>
  );
}
