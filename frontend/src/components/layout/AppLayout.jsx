import React, { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sidebar } from "./Sidebar";
import { MobileNav } from "./MobileNav";
import {
  Globe,
  Sun,
  Moon,
  LogOut,
  Bell,
  BellRing,
  Check,
  X,
  Search,
  CalendarClock,
  ShoppingBag,
  BookOpen,
  HardDrive,
  MapPin,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useI18n } from "../../context/I18nContext";
import { useTheme } from "../../context/ThemeContext";
import { useNotifications } from "../../context/NotificationContext";
import { formatTimeAmPm } from "../../utils/dateUtils";
import { reminderService } from "../../services/reminderService";
import { shoppingService } from "../../services/shoppingService";
import { studyService } from "../../services/studyService";
import { storageService } from "../../services/storageService";
import { mapService } from "../../services/mapService";

export function AppLayout({ currentTab, onSelectTab, children }) {
  const { user, logout } = useAuth();
  const { t, language, setLanguage } = useI18n();
  const { theme, setTheme } = useTheme();
  const { dueAlerts, dismissAlert, markAlertDone, permission, requestPermission } = useNotifications();

  const [searchQuery, setSearchQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchResults, setSearchResults] = useState([]);
  const [notifOpen, setNotifOpen] = useState(false);

  const searchRef = useRef(null);
  const notifRef = useRef(null);

  const toggleLanguage = () => {
    setLanguage(language === "en" ? "bn" : "en");
  };

  const toggleTheme = () => {
    if (theme === "light") setTheme("dark");
    else if (theme === "dark") setTheme("system");
    else setTheme("light");
  };

  const getInitials = (name) => {
    if (!name) return "U";
    return name
      .split(" ")
      .map((part) => part[0])
      .join("")
      .toUpperCase()
      .substring(0, 2);
  };

  useEffect(() => {
    const onOutside = (e) => {
      if (searchRef.current && !searchRef.current.contains(e.target)) {
        setSearchOpen(false);
      }
      if (notifRef.current && !notifRef.current.contains(e.target)) {
        setNotifOpen(false);
      }
    };
    document.addEventListener("mousedown", onOutside);
    return () => document.removeEventListener("mousedown", onOutside);
  }, []);

  // Live workspace search across real backend modules
  useEffect(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) {
      setSearchResults([]);
      return;
    }

    let active = true;
    const timer = setTimeout(async () => {
      try {
        const [remRes, shopRes, studyRes, storRes, mapRes] = await Promise.allSettled([
          reminderService.getReminders(),
          shoppingService.getLists(),
          studyService.getSessions(),
          storageService.browseItems({ section: "all", search: q }),
          mapService.getOverview(),
        ]);

        if (!active) return;
        const hits = [];

        if (remRes.status === "fulfilled") {
          (remRes.value || [])
            .filter((r) => r.title?.toLowerCase().includes(q))
            .slice(0, 3)
            .forEach((r) =>
              hits.push({
                id: `rem-${r.id}`,
                tab: "reminders",
                title: r.title,
                subtitle: `${r.due_date} • ${formatTimeAmPm(r.due_time)}`,
                icon: CalendarClock,
              })
            );
        }

        if (shopRes.status === "fulfilled") {
          (shopRes.value || [])
            .filter((s) => s.title?.toLowerCase().includes(q))
            .slice(0, 3)
            .forEach((s) =>
              hits.push({
                id: `shop-${s.id}`,
                tab: "shopping",
                title: s.title,
                subtitle: `${s.item_count} items`,
                icon: ShoppingBag,
              })
            );
        }

        if (studyRes.status === "fulfilled") {
          (studyRes.value || [])
            .filter((st) => st.title?.toLowerCase().includes(q))
            .slice(0, 3)
            .forEach((st) =>
              hits.push({
                id: `study-${st.id}`,
                tab: "study",
                title: st.title,
                subtitle: "Study session",
                icon: BookOpen,
              })
            );
        }

        if (storRes.status === "fulfilled") {
          (storRes.value?.files || [])
            .slice(0, 3)
            .forEach((fl) =>
              hits.push({
                id: `stor-${fl.id}`,
                tab: "storage",
                title: fl.original_name,
                subtitle: `Storage • ${fl.file_category}`,
                icon: HardDrive,
              })
            );
        }

        if (mapRes.status === "fulfilled") {
          (mapRes.value?.districts || [])
            .filter(
              (d) =>
                d.name_en.toLowerCase().includes(q) ||
                d.name_bn.includes(searchQuery.trim())
            )
            .slice(0, 3)
            .forEach((d) =>
              hits.push({
                id: `map-${d.id}`,
                tab: "map",
                title: `${d.name_en} (${d.name_bn})`,
                subtitle: `${d.division_en} Division`,
                icon: MapPin,
              })
            );
        }

        setSearchResults(hits.slice(0, 10));
      } catch {
        if (active) setSearchResults([]);
      }
    }, 220);

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [searchQuery]);

  return (
    <div className="min-h-screen bg-page-light dark:bg-page-dark editorial-canvas text-ink-primary dark:text-slate-100 font-sans">
      {/* Reference Glass Sticky Topbar */}
      <header className="sticky top-0 z-40 h-16 bg-white/85 dark:bg-[#171E2E]/85 backdrop-blur-lg border-b border-edge-light dark:border-edge-dark">
        <div className="max-w-[1360px] mx-auto h-full px-3 sm:px-5 flex items-center gap-3">
          {/* Brand */}
          <button
            type="button"
            onClick={() => onSelectTab("dashboard")}
            className="flex items-center gap-2.5 text-left shrink-0 group"
          >
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-400 via-blue-600 to-blue-800 text-white font-extrabold text-lg flex items-center justify-center shadow-accent group-hover:-translate-y-0.5 transition-transform">
              S
            </div>
            <div className="hidden sm:block leading-tight">
              <p className="text-sm font-extrabold text-ink-primary dark:text-white tracking-tight">
                {t("app.name")}
              </p>
              <p className="text-[11px] text-ink-muted dark:text-slate-400">
                Life AI Agent &amp; Workspace
              </p>
            </div>
          </button>

          {/* Global Workspace Search */}
          <div ref={searchRef} className="relative flex-1 max-w-md mx-auto">
            <Search className="w-4 h-4 text-ink-muted absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="search"
              value={searchQuery}
              onFocus={() => setSearchOpen(true)}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setSearchOpen(true);
              }}
              placeholder={t("topbar.searchPlaceholder")}
              className="w-full h-10 pl-10 pr-4 text-xs sm:text-sm rounded-full bg-surface-muted dark:bg-slate-800/80 border border-edge-light dark:border-edge-dark text-ink-primary dark:text-slate-100 placeholder:text-ink-muted focus:outline-none focus:bg-surface-light dark:focus:bg-slate-900 focus:border-blue-600 focus:ring-4 focus:ring-blue-600/15 transition-all"
            />

            {searchOpen && searchQuery.trim() && (
              <div className="absolute left-0 right-0 top-12 z-50 rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-card-hover py-1.5 max-h-72 overflow-y-auto">
                {searchResults.length === 0 ? (
                  <p className="px-4 py-3 text-xs text-ink-muted dark:text-slate-400">
                    {t("topbar.noMatches")}
                  </p>
                ) : (
                  searchResults.map((hit) => {
                    const HitIcon = hit.icon;
                    return (
                      <button
                        key={hit.id}
                        type="button"
                        onClick={() => {
                          onSelectTab(hit.tab);
                          setSearchOpen(false);
                          setSearchQuery("");
                        }}
                        className="w-full px-3.5 py-2 text-left flex items-center gap-3 hover:bg-blue-50 dark:hover:bg-slate-800 transition-colors"
                      >
                        <div className="w-8 h-8 rounded-element bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-300 flex items-center justify-center shrink-0">
                          <HitIcon className="w-4 h-4" />
                        </div>
                        <div className="min-w-0">
                          <p className="text-xs font-semibold text-ink-primary dark:text-slate-100 truncate">
                            {hit.title}
                          </p>
                          <p className="text-[11px] text-ink-muted dark:text-slate-400 truncate">
                            {hit.subtitle}
                          </p>
                        </div>
                      </button>
                    );
                  })
                )}
              </div>
            )}
          </div>

          {/* Right Topbar Actions */}
          <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
            <button
              type="button"
              onClick={toggleLanguage}
              className="h-9 sm:h-10 px-3 rounded-full bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-xs font-bold text-ink-primary dark:text-slate-200 hover:bg-surface-muted dark:hover:bg-slate-800 transition-colors inline-flex items-center gap-1.5 shadow-subtle"
              aria-label="Switch language"
            >
              <Globe className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
              <span>{language === "en" ? "EN" : "বাংলা"}</span>
            </button>

            <button
              type="button"
              onClick={toggleTheme}
              className="w-9 h-9 sm:w-10 sm:h-10 rounded-full bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-primary dark:text-slate-200 hover:bg-surface-muted dark:hover:bg-slate-800 transition-colors flex items-center justify-center shadow-subtle"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? (
                <Moon className="w-4 h-4 text-blue-400" />
              ) : (
                <Sun className="w-4 h-4 text-amber-500" />
              )}
            </button>

            {/* Notifications Bell */}
            <div ref={notifRef} className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((prev) => !prev)}
                className="relative w-9 h-9 sm:w-10 sm:h-10 rounded-full bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-primary dark:text-slate-200 hover:bg-surface-muted dark:hover:bg-slate-800 transition-colors flex items-center justify-center shadow-subtle"
                aria-label="Notifications"
              >
                <Bell className="w-4 h-4" />
                {dueAlerts.length > 0 && (
                  <span className="absolute top-1.5 right-2 w-2.5 h-2.5 rounded-full bg-status-danger border-2 border-white dark:border-slate-900 animate-pulse" />
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 top-12 z-50 w-80 max-w-[90vw] rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-card-hover p-3 space-y-2">
                  <div className="flex items-center justify-between px-1 pb-1 border-b border-edge-light dark:border-edge-dark">
                    <span className="text-xs font-bold text-ink-primary dark:text-slate-100">
                      {t("topbar.notificationsTitle")}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        setNotifOpen(false);
                        onSelectTab("reminders");
                      }}
                      className="text-[11px] font-semibold text-blue-600 dark:text-blue-400 hover:underline"
                    >
                      Open Reminders
                    </button>
                  </div>

                  {dueAlerts.length === 0 ? (
                    <p className="text-xs text-ink-muted dark:text-slate-400 py-3 px-1">
                      {t("topbar.noNotifications")}
                    </p>
                  ) : (
                    <div className="space-y-2 max-h-64 overflow-y-auto">
                      {dueAlerts.map((alert) => (
                        <div
                          key={alert.id}
                          className="p-2.5 rounded-card-sm bg-blue-50/70 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-900/50 space-y-1.5"
                        >
                          <p className="text-xs font-semibold text-ink-primary dark:text-slate-100">
                            {alert.title}
                          </p>
                          <p className="text-[11px] text-ink-secondary dark:text-slate-400">
                            {formatTimeAmPm(alert.due_time)} ({alert.due_date})
                          </p>
                          <div className="flex items-center gap-2 pt-1">
                            <button
                              type="button"
                              onClick={() => markAlertDone(alert.id)}
                              className="px-2.5 py-1 rounded-element bg-blue-600 text-white text-[11px] font-semibold"
                            >
                              Done
                            </button>
                            <button
                              type="button"
                              onClick={() => dismissAlert(alert.id)}
                              className="px-2 py-1 text-[11px] text-ink-muted hover:text-ink-primary"
                            >
                              Dismiss
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Avatar Pill */}
            <button
              type="button"
              onClick={() => onSelectTab("profile")}
              className="w-9 h-9 sm:w-10 sm:h-10 rounded-full border-2 border-blue-600 bg-gradient-to-br from-blue-100 to-white dark:from-blue-950 dark:to-slate-900 text-blue-700 dark:text-blue-300 text-xs font-extrabold flex items-center justify-center shadow-subtle hover:-translate-y-0.5 transition-transform"
              title={user?.name || "Profile"}
              aria-label="Open profile"
            >
              {getInitials(user?.name)}
            </button>

            <button
              type="button"
              onClick={logout}
              className="md:hidden p-2 text-ink-secondary hover:text-status-danger rounded-full transition-colors"
              aria-label="Logout"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Body: Sidebar + Content */}
      <div className="max-w-[1360px] mx-auto flex items-start">
        <Sidebar currentTab={currentTab} onSelectTab={onSelectTab} />

        <div className="flex-1 min-w-0 pb-24 md:pb-12">
          <main className="px-4 py-6 sm:px-7 sm:py-7 lg:px-8 max-w-6xl w-full mx-auto">
            <AnimatePresence>
              {dueAlerts.length > 0 && (
                <motion.div
                  initial={{ opacity: 0, y: -6 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -6 }}
                  transition={{ duration: 0.18 }}
                  className="mb-6 space-y-2"
                >
                  {dueAlerts.map((alert) => (
                    <div
                      key={alert.id}
                      role="alert"
                      className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 px-4 py-3 rounded-card bg-amber-50/90 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/50 shadow-subtle"
                    >
                      <div className="flex items-start sm:items-center gap-3 min-w-0">
                        <div className="w-8 h-8 rounded-element bg-amber-600 text-white flex items-center justify-center shrink-0">
                          <BellRing className="w-4 h-4" />
                        </div>
                        <div className="min-w-0">
                          <p className="text-xs sm:text-sm font-semibold text-ink-primary dark:text-slate-100 truncate">
                            Reminder due: {alert.title}
                          </p>
                          <p className="text-[11px] text-ink-secondary dark:text-slate-400">
                            Scheduled for {formatTimeAmPm(alert.due_time)} ({alert.due_date}, Asia/Dhaka)
                          </p>
                        </div>
                      </div>

                      <div className="flex items-center gap-2 shrink-0">
                        {permission === "default" && (
                          <button
                            type="button"
                            onClick={requestPermission}
                            className="px-2.5 py-1.5 text-[11px] font-medium text-amber-700 dark:text-amber-300 hover:underline"
                          >
                            Enable desktop alerts
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => markAlertDone(alert.id)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-element bg-blue-600 hover:bg-blue-700 text-white transition-colors"
                        >
                          <Check className="w-3.5 h-3.5" />
                          <span>Done</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => dismissAlert(alert.id)}
                          className="p-1.5 text-ink-muted hover:text-ink-primary dark:hover:text-slate-200 rounded-element transition-colors"
                          aria-label="Dismiss reminder alert"
                        >
                          <X className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  ))}
                </motion.div>
              )}
            </AnimatePresence>

            {children}
          </main>
        </div>
      </div>

      {/* Mobile Bottom Navigation */}
      <MobileNav currentTab={currentTab} onSelectTab={onSelectTab} />
    </div>
  );
}
