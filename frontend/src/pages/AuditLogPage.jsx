import React, { useEffect, useMemo, useState } from "react";
import {
  ClipboardList,
  Search,
  Sparkles,
  CalendarClock,
  ShoppingBag,
  BookOpen,
  HardDrive,
  ShieldCheck,
  Loader2,
} from "lucide-react";
import { dashboardService } from "../services/dashboardService";
import { useI18n } from "../context/I18nContext";
import { EmptyState } from "../components/common/EmptyState";

function classifyAction(action = "") {
  const lower = action.toLowerCase();
  if (lower.includes("ai")) return { category: "AI", icon: Sparkles, chip: "bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-900" };
  if (lower.includes("reminder")) return { category: "Reminders", icon: CalendarClock, chip: "bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-900" };
  if (lower.includes("shopping")) return { category: "Shopping", icon: ShoppingBag, chip: "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-900" };
  if (lower.includes("study")) return { category: "Study", icon: BookOpen, chip: "bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-950/50 dark:text-indigo-300 dark:border-indigo-900" };
  if (lower.includes("storage")) return { category: "Storage", icon: HardDrive, chip: "bg-teal-50 text-teal-700 border-teal-200 dark:bg-teal-950/50 dark:text-teal-300 dark:border-teal-900" };
  return { category: "Account", icon: ShieldCheck, chip: "bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700" };
}

export function AuditLogPage() {
  const { t, formatNumber, language } = useI18n();
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [dateFilter, setDateFilter] = useState("");

  useEffect(() => {
    setLoading(true);
    dashboardService
      .getAuditLogs(150)
      .then((data) => setLogs(Array.isArray(data) ? data : []))
      .catch(() => setLogs([]))
      .finally(() => setLoading(false));
  }, []);

  const enriched = useMemo(() => {
    return logs.map((row) => ({
      ...row,
      meta: classifyAction(row.action),
      detailStr: row.details ? JSON.stringify(row.details) : "",
    }));
  }, [logs]);

  const todayStr = new Date().toLocaleDateString("en-CA");
  const todayCount = enriched.filter((r) => String(r.created_at || "").slice(0, 10) === todayStr).length;
  const categories = Array.from(new Set(enriched.map((r) => r.meta.category)));

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return enriched.filter((r) => {
      if (categoryFilter && r.meta.category !== categoryFilter) return false;
      if (dateFilter && String(r.created_at || "").slice(0, 10) !== dateFilter) return false;
      if (q) {
        const hay = `${r.action} ${r.meta.category} ${r.detailStr}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [enriched, search, categoryFilter, dateFilter]);

  return (
    <div className="space-y-5">
      {/* Header */}
      <header className="rounded-card-lg bg-gradient-to-br from-blue-50/80 via-surface-light to-surface-warm dark:from-blue-950/30 dark:via-surface-dark dark:to-surface-dark border border-edge-light dark:border-edge-dark p-6 shadow-subtle">
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-ink-primary dark:text-white">
          {t("auditPage.title")}
        </h1>
        <div className="mt-2 w-14 h-[4px] rounded-full bg-gradient-to-r from-blue-400 to-blue-700" />
        <p className="mt-2 text-xs sm:text-sm text-ink-secondary dark:text-slate-400">
          {t("auditPage.subtitle")}
        </p>
      </header>

      {/* 3 Hero Stat Cards (matching reference audit.css) */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card-ai-border rounded-card p-4">
          <p className="text-xs font-semibold text-ink-muted dark:text-slate-400">
            {t("auditPage.totalRecords")}
          </p>
          <p className="mt-1 text-2xl font-extrabold text-blue-700 dark:text-blue-300 font-mono">
            {formatNumber(enriched.length)}
          </p>
        </div>
        <div className="rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark p-4 shadow-subtle">
          <p className="text-xs font-semibold text-ink-muted dark:text-slate-400">
            {t("auditPage.today")}
          </p>
          <p className="mt-1 text-2xl font-extrabold text-ink-primary dark:text-white font-mono">
            {formatNumber(todayCount)}
          </p>
        </div>
        <div className="rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark p-4 shadow-subtle">
          <p className="text-xs font-semibold text-ink-muted dark:text-slate-400">
            {t("auditPage.categories")}
          </p>
          <p className="mt-1 text-2xl font-extrabold text-ink-primary dark:text-white font-mono">
            {formatNumber(categories.length)}
          </p>
        </div>
      </div>

      {/* Main Log Card */}
      <section className="rounded-card-lg bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-card overflow-hidden">
        <div className="px-5 py-4 bg-gradient-to-b from-blue-50/70 to-transparent dark:from-blue-950/30 border-b border-edge-light dark:border-edge-dark flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <ClipboardList className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <h2 className="text-sm font-bold text-ink-primary dark:text-white">
              {t("auditPage.title")}
            </h2>
          </div>
          <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">
            {formatNumber(filtered.length)} / {formatNumber(enriched.length)}
          </span>
        </div>

        <div className="p-5 space-y-4">
          {/* Pill Filter Bar */}
          <div className="flex flex-col sm:flex-row gap-2.5">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-ink-muted absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder={t("auditPage.searchPlaceholder")}
                className="w-full h-10 pl-10 pr-4 text-xs sm:text-sm rounded-full bg-surface-warm dark:bg-slate-900 border border-edge-strong dark:border-edge-dark text-ink-primary dark:text-slate-100 focus:outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-600/15"
              />
            </div>

            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="h-10 px-4 text-xs font-semibold rounded-full bg-surface-warm dark:bg-slate-900 border border-edge-strong dark:border-edge-dark text-ink-primary dark:text-slate-100 focus:outline-none focus:border-blue-600"
            >
              <option value="">{t("auditPage.allCategories")}</option>
              {categories.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>

            <input
              type="date"
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
              className="h-10 px-4 text-xs font-semibold rounded-full bg-surface-warm dark:bg-slate-900 border border-edge-strong dark:border-edge-dark text-ink-primary dark:text-slate-100 focus:outline-none focus:border-blue-600"
            />
          </div>

          {loading ? (
            <div className="py-12 flex items-center justify-center gap-2 text-xs text-ink-muted">
              <Loader2 className="w-5 h-5 animate-spin text-blue-600" />
              <span>{t("common.loading")}</span>
            </div>
          ) : filtered.length === 0 ? (
            <EmptyState icon={ClipboardList} title={t("auditPage.empty")} />
          ) : (
            <div className="divide-y divide-edge-light dark:divide-edge-dark">
              {filtered.map((row) => {
                const Icon = row.meta.icon;
                return (
                  <div
                    key={row.id}
                    className="py-3 px-3 -mx-2 rounded-card-sm hover:bg-blue-50/40 dark:hover:bg-slate-800/50 transition-colors flex items-center justify-between gap-3"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="w-10 h-10 rounded-xl bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-300 flex items-center justify-center shrink-0">
                        <Icon className="w-4 h-4" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-xs sm:text-sm font-semibold text-ink-primary dark:text-slate-100 capitalize truncate">
                          {row.action.replaceAll("_", " ")}
                        </p>
                        <p className="text-[11px] text-ink-muted dark:text-slate-400 truncate">
                          {new Date(row.created_at).toLocaleString(language === "bn" ? "bn-BD" : "en-US")}
                          {row.detailStr ? ` • ${row.detailStr.slice(0, 75)}` : ""}
                        </p>
                      </div>
                    </div>

                    <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold border shrink-0 ${row.meta.chip}`}>
                      {row.meta.category}
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
