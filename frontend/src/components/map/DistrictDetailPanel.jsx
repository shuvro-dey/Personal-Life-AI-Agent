import React, { useState } from "react";
import {
  MapPin,
  CloudSun,
  Droplets,
  Wind,
  Thermometer,
  Sparkles,
  Send,
  Compass,
  Landmark,
  Loader2,
  X,
  MousePointerClick,
  AlertCircle,
} from "lucide-react";

const QUICK_AI_PROMPTS = [
  "What is famous in this district?",
  "Which places should I visit?",
  "What is the history of this district?",
  "What are the best tourist locations?",
];

const QUICK_AI_PROMPTS_BN = [
  "এই জেলা কীসের জন্য বিখ্যাত?",
  "এখানে কোন কোন জায়গা ঘুরতে যাওয়া উচিত?",
  "এই জেলার ইতিহাস কী?",
  "সেরা দর্শনীয় স্থানগুলো কী কী?",
];

export function DistrictDetailPanel({
  district,
  weather,
  weatherLoading,
  onClearSelection,
  onAskAI,
  aiAnswer,
  aiLoading,
  aiError,
  quickDistricts = [],
  activeDivision = "all",
  onSelectQuickDistrict,
  language = "en",
}) {
  const [question, setQuestion] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!question.trim() || aiLoading || !district) return;
    onAskAI(question.trim());
  };

  if (!district) {
    return (
      <div className="relative h-full min-h-[380px] lg:min-h-[490px] rounded-[20px] bg-white/90 dark:bg-slate-900/85 border border-sky-200/80 dark:border-slate-700/80 shadow-[0_14px_34px_-12px_rgba(37,99,235,0.14)] overflow-hidden flex flex-col justify-between p-6">
        <div className="flex-1 flex flex-col items-center justify-center text-center border-2 border-dashed border-sky-200 dark:border-slate-700 rounded-2xl p-6 bg-gradient-to-b from-sky-50/60 to-white dark:from-slate-800/40 dark:to-slate-900">
          <div className="w-12 h-12 rounded-2xl bg-sky-100 dark:bg-sky-900/50 text-blue-600 dark:text-sky-300 flex items-center justify-center mb-3 shadow-sm">
            <MousePointerClick className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">
            {language === "bn"
              ? "মানচিত্রে যেকোনো জেলায় ট্যাপ করুন — বিস্তারিত এখানে দেখাবে।"
              : "Tap any district on the map — its details will show here."}
          </h3>
          <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400 max-w-xs leading-relaxed">
            {language === "bn"
              ? "দর্শনীয় স্থান, লাইভ আবহাওয়া এবং AI জেলা সহকারীর উত্তর দেখতে যেকোনো জেলা নির্বাচন করুন।"
              : "Select any of the 64 districts to inspect famous places, live Open-Meteo weather, and ask the AI assistant."}
          </p>

          {quickDistricts.length > 0 && (
            <div className="mt-5 w-full max-w-sm">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-sky-700 dark:text-sky-300 mb-2">
                {activeDivision !== "all"
                  ? language === "bn"
                    ? `${activeDivision} বিভাগের জেলাসমূহ`
                    : `Districts in ${activeDivision}`
                  : language === "bn"
                  ? "জনপ্রিয় জেলা"
                  : "Quick explore"}
              </p>
              <div className="flex flex-wrap items-center justify-center gap-1.5">
                {quickDistricts.map((qd) => (
                  <button
                    key={qd.id}
                    type="button"
                    onClick={() => onSelectQuickDistrict(qd.id)}
                    className="px-2.5 py-1 rounded-full text-xs font-medium bg-white dark:bg-slate-800 border border-sky-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:border-blue-400 hover:text-blue-700 dark:hover:text-sky-300 transition-colors shadow-sm"
                  >
                    {language === "bn" ? qd.name_bn : qd.name_en}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Subtle bottom sky-green decorative wave echoing reference card */}
        <div className="mt-4 h-3 rounded-full bg-gradient-to-r from-sky-200 via-emerald-300 to-sky-300 opacity-70" />
      </div>
    );
  }

  const prompts = language === "bn" ? QUICK_AI_PROMPTS_BN : QUICK_AI_PROMPTS;

  return (
    <div className="rounded-[20px] bg-white/95 dark:bg-slate-900/90 border border-sky-200/90 dark:border-slate-700 shadow-[0_14px_34px_-12px_rgba(37,99,235,0.16)] p-5 space-y-4 max-h-[680px] overflow-y-auto">
      {/* District Title & Division */}
      <div className="flex items-start justify-between gap-3 pb-3 border-b border-sky-100 dark:border-slate-800">
        <div className="min-w-0">
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-sky-50 dark:bg-slate-800 border border-sky-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 mb-1.5">
            <span
              className="w-2 h-2 rounded-full"
              style={{ backgroundColor: district.division_color }}
            />
            <span>
              {language === "bn"
                ? `${district.division_bn} বিভাগ`
                : `${district.division_en} Division`}
            </span>
          </div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-white leading-tight">
            {district.name_en}
            <span className="ml-2 text-base font-semibold text-blue-700 dark:text-sky-300">
              ({district.name_bn})
            </span>
          </h2>
          <p className="mt-1 text-[11px] font-mono text-slate-500 dark:text-slate-400">
            {district.lat.toFixed(3)}° N, {district.lon.toFixed(3)}° E
          </p>
        </div>

        <button
          type="button"
          onClick={onClearSelection}
          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-sky-50 dark:hover:bg-slate-800 transition-colors"
          aria-label="Clear selected district"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Live Weather Widget (Real Open-Meteo Data) */}
      <div className="rounded-2xl p-3.5 bg-gradient-to-br from-sky-50 via-blue-50/70 to-white dark:from-slate-800 dark:via-slate-800/80 dark:to-slate-900 border border-sky-200/80 dark:border-slate-700">
        <div className="flex items-center justify-between gap-2 mb-2">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-800 dark:text-sky-300">
            <CloudSun className="w-4 h-4" />
            <span>{language === "bn" ? "লাইভ আবহাওয়া" : "Live Weather"}</span>
          </span>
          <span className="text-[10px] font-medium text-slate-500 dark:text-slate-400">
            Open-Meteo API
          </span>
        </div>

        {weatherLoading ? (
          <div className="py-3 flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
            <Loader2 className="w-4 h-4 animate-spin text-blue-600" />
            <span>Fetching real-time weather...</span>
          </div>
        ) : weather && weather.available ? (
          <div className="grid grid-cols-3 gap-2 text-xs">
            <div className="rounded-xl bg-white/85 dark:bg-slate-900/70 border border-sky-100 dark:border-slate-700 p-2.5">
              <div className="flex items-center gap-1 text-[10px] text-slate-500 dark:text-slate-400">
                <Thermometer className="w-3 h-3 text-blue-600" />
                <span>{language === "bn" ? "তাপমাত্রা" : "Temp"}</span>
              </div>
              <p className="mt-1 text-base font-bold text-slate-900 dark:text-white font-mono">
                {weather.temperature_c}°C
              </p>
            </div>

            <div className="rounded-xl bg-white/85 dark:bg-slate-900/70 border border-sky-100 dark:border-slate-700 p-2.5">
              <div className="flex items-center gap-1 text-[10px] text-slate-500 dark:text-slate-400">
                <Droplets className="w-3 h-3 text-sky-600" />
                <span>{language === "bn" ? "আর্দ্রতা" : "Humidity"}</span>
              </div>
              <p className="mt-1 text-base font-bold text-slate-900 dark:text-white font-mono">
                {weather.humidity_percent ?? "—"}%
              </p>
            </div>

            <div className="rounded-xl bg-white/85 dark:bg-slate-900/70 border border-sky-100 dark:border-slate-700 p-2.5">
              <div className="flex items-center gap-1 text-[10px] text-slate-500 dark:text-slate-400">
                <Wind className="w-3 h-3 text-teal-600" />
                <span>{language === "bn" ? "অবস্থা" : "Condition"}</span>
              </div>
              <p className="mt-1 text-xs font-semibold text-slate-800 dark:text-slate-100 leading-snug">
                {language === "bn" ? weather.condition_bn : weather.condition_en}
              </p>
            </div>
          </div>
        ) : (
          <div className="flex items-start gap-2 text-xs text-amber-700 dark:text-amber-300 py-1">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>
              {weather?.error || "Live weather data is currently unavailable."}
            </span>
          </div>
        )}
      </div>

      {/* Description */}
      <p className="text-xs sm:text-[13px] text-slate-600 dark:text-slate-300 leading-relaxed">
        {district.description}
      </p>

      {/* Famous Tourist Places & Important Locations */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div className="rounded-2xl p-3 bg-sky-50/70 dark:bg-slate-800/60 border border-sky-100 dark:border-slate-700/80 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-blue-800 dark:text-sky-300">
            <Compass className="w-3.5 h-3.5" />
            <span>{language === "bn" ? "বিখ্যাত দর্শনীয় স্থান" : "Famous Tourist Places"}</span>
          </div>
          <ul className="space-y-1.5">
            {district.famous_places.map((place) => (
              <li
                key={place}
                className="flex items-start gap-1.5 text-xs text-slate-700 dark:text-slate-200"
              >
                <MapPin className="w-3 h-3 text-blue-600 dark:text-sky-400 shrink-0 mt-0.5" />
                <span>{place}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-2xl p-3 bg-slate-50 dark:bg-slate-800/60 border border-slate-200/80 dark:border-slate-700/80 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-800 dark:text-slate-200">
            <Landmark className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
            <span>{language === "bn" ? "গুরুত্বপূর্ণ স্থান" : "Important Locations"}</span>
          </div>
          <ul className="space-y-1.5">
            {district.important_locations.map((loc) => (
              <li
                key={loc}
                className="flex items-start gap-1.5 text-xs text-slate-700 dark:text-slate-200"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 shrink-0 mt-1.5" />
                <span>{loc}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* AI District Assistant */}
      <div className="rounded-2xl p-3.5 bg-gradient-to-br from-blue-50/80 via-white to-sky-50/80 dark:from-slate-800/80 dark:to-slate-900 border border-blue-200/80 dark:border-slate-700 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 text-xs font-bold text-blue-800 dark:text-sky-300">
            <Sparkles className="w-3.5 h-3.5" />
            <span>{language === "bn" ? "AI জেলা সহকারী" : "AI District Assistant"}</span>
          </div>
          <span className="text-[10px] font-medium text-blue-600 dark:text-sky-400">
            Gemini AI
          </span>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {prompts.map((p) => (
            <button
              key={p}
              type="button"
              disabled={aiLoading}
              onClick={() => {
                setQuestion(p);
                onAskAI(p);
              }}
              className="px-2.5 py-1 rounded-full text-[11px] font-medium bg-white dark:bg-slate-800 border border-sky-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:border-blue-400 hover:text-blue-700 dark:hover:text-sky-300 transition-colors disabled:opacity-50 text-left"
            >
              {p}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="flex items-center gap-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={
              language === "bn"
                ? `${district.name_bn} সম্পর্কে যেকোনো প্রশ্ন করুন...`
                : `Ask anything about ${district.name_en}...`
            }
            className="flex-1 h-9 px-3 text-xs rounded-xl bg-white dark:bg-slate-900 border border-sky-200 dark:border-slate-700 text-slate-800 dark:text-slate-100 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/25 focus:border-blue-500"
          />
          <button
            type="submit"
            disabled={aiLoading || !question.trim()}
            className="h-9 px-3.5 rounded-xl bg-gradient-to-r from-blue-600 to-sky-500 hover:from-blue-700 hover:to-sky-600 text-white text-xs font-semibold inline-flex items-center gap-1.5 shadow-sm disabled:opacity-50 transition-all"
          >
            {aiLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
            <span>{language === "bn" ? "জিজ্ঞাসা" : "Ask"}</span>
          </button>
        </form>

        {aiLoading && (
          <div className="flex items-center gap-2 text-xs text-blue-700 dark:text-sky-300 py-1">
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            <span>Generating answer for {district.name_en}...</span>
          </div>
        )}

        {aiError && !aiLoading && (
          <div className="rounded-xl p-2.5 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-xs text-red-700 dark:text-red-300">
            {aiError}
          </div>
        )}

        {aiAnswer && !aiLoading && (
          <div className="rounded-xl p-3 bg-white dark:bg-slate-900/90 border border-sky-200/80 dark:border-slate-700 text-xs text-slate-700 dark:text-slate-200 leading-relaxed whitespace-pre-line">
            {aiAnswer}
          </div>
        )}
      </div>
    </div>
  );
}
