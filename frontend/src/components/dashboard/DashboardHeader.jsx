import React, { useState } from "react";
import {
  Bell,
  Globe,
  Sun,
  Moon,
  LogOut,
  Clock,
  ChevronDown,
  Settings,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useI18n } from "../../context/I18nContext";
import { useTheme } from "../../context/ThemeContext";
import { useNotifications } from "../../context/NotificationContext";
import { getGreeting } from "../../utils/dateUtils";

export function DashboardHeader({
  currentTime,
  dueCount = 0,
  shoppingCount = 0,
  studyCount = 0,
  onNavigateTab,
}) {
  const { user, logout } = useAuth();
  const { t, language, setLanguage, formatNumber } = useI18n();
  const { theme, setTheme } = useTheme();
  const { permission, requestPermission } = useNotifications();
  const [showProfileMenu, setShowProfileMenu] = useState(false);

  const greeting = getGreeting(user?.name, language);

  const formattedDay = new Intl.DateTimeFormat(
    language === "bn" ? "bn-BD" : "en-US",
    {
      timeZone: "Asia/Dhaka",
      weekday: "long",
      month: "long",
      day: "numeric",
    }
  ).format(new Date());

  const toggleLanguage = () => {
    setLanguage(language === "en" ? "bn" : "en");
  };

  const cycleTheme = () => {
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

  return (
    <header className="rounded-card-lg bg-gradient-to-br from-blue-50/80 via-surface-light to-surface-warm dark:from-blue-950/30 dark:via-surface-dark dark:to-surface-dark border border-edge-light dark:border-edge-dark p-5 sm:p-6 shadow-subtle flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
      {/* Left: Reference Hero Welcome & Daily Context */}
      <div className="space-y-1.5">
        <div className="inline-flex flex-wrap items-center gap-2 px-3 py-1 rounded-full bg-surface-light dark:bg-slate-900 border border-edge-light dark:border-edge-dark shadow-subtle text-xs">
          <span className="w-2 h-2 rounded-full bg-gradient-to-r from-blue-400 to-blue-700 shrink-0" />
          <span className="font-bold text-ink-primary dark:text-slate-100">
            {formattedDay}
          </span>
          {currentTime && (
            <>
              <span className="text-edge-strong dark:text-slate-700">•</span>
              <span className="inline-flex items-center gap-1 font-mono text-[11px] text-blue-600 dark:text-blue-400 font-semibold">
                <Clock className="w-3 h-3" />
                <span>{currentTime} Dhaka</span>
              </span>
            </>
          )}
        </div>

        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-ink-primary dark:text-white leading-[1.15] pt-1">
          {greeting}
        </h1>
        <div className="w-16 h-[4px] rounded-full bg-gradient-to-r from-blue-400 via-blue-600 to-blue-800" />

        <p className="text-xs sm:text-sm text-ink-secondary dark:text-slate-400 flex flex-wrap items-center gap-x-2 gap-y-1 pt-1">
          <span>
            {dueCount > 0
              ? `${formatNumber(dueCount)} ${dueCount === 1 ? "priority" : "priorities"} scheduled today`
              : "Your schedule is clear for today"}
          </span>
          <span className="text-edge-strong dark:text-slate-700">•</span>
          <span>
            {formatNumber(shoppingCount)} shopping {shoppingCount === 1 ? "list" : "lists"}
          </span>
          <span className="text-edge-strong dark:text-slate-700">•</span>
          <span>
            {formatNumber(studyCount)} study {studyCount === 1 ? "session" : "sessions"}
          </span>
        </p>
      </div>

      {/* Right: Quiet Utility Controls */}
      <div className="flex items-center gap-2 self-start lg:self-end">
        {/* Notification Bell */}
        <button
          type="button"
          onClick={() => {
            if (permission !== "granted") requestPermission();
            else if (onNavigateTab) onNavigateTab("reminders");
          }}
          className="relative p-2 rounded-element border border-edge-light dark:border-edge-dark bg-surface-light dark:bg-surface-dark text-ink-secondary dark:text-stone-300 hover:border-edge-strong hover:text-ink-primary dark:hover:text-stone-100 transition-colors shadow-subtle"
          title={
            permission === "granted"
              ? "Notifications enabled — open reminders"
              : "Click to enable browser notifications"
          }
          aria-label="Notification center"
        >
          <Bell className="w-4 h-4 stroke-[1.8]" />
          {dueCount > 0 && (
            <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-ochre-600 text-white text-[9px] font-bold flex items-center justify-center">
              {dueCount > 9 ? "9+" : dueCount}
            </span>
          )}
        </button>

        {/* Language Switcher */}
        <button
          type="button"
          onClick={toggleLanguage}
          className="hidden sm:flex items-center gap-1.5 px-2.5 py-2 rounded-element border border-edge-light dark:border-edge-dark bg-surface-light dark:bg-surface-dark text-xs font-semibold text-ink-secondary dark:text-stone-300 hover:border-edge-strong hover:text-ink-primary dark:hover:text-stone-100 transition-colors uppercase tracking-wider shadow-subtle"
          title="Switch Language"
        >
          <Globe className="w-3.5 h-3.5 text-forest-700 dark:text-forest-300" />
          <span>{language}</span>
        </button>

        {/* Theme Toggle */}
        <button
          type="button"
          onClick={cycleTheme}
          className="hidden sm:flex p-2 rounded-element border border-edge-light dark:border-edge-dark bg-surface-light dark:bg-surface-dark text-ink-secondary dark:text-stone-300 hover:border-edge-strong hover:text-ink-primary dark:hover:text-stone-100 transition-colors shadow-subtle"
          title={`Theme: ${theme}`}
          aria-label="Toggle theme"
        >
          {theme === "dark" ? (
            <Moon className="w-4 h-4 stroke-[1.8] text-ochre-500" />
          ) : (
            <Sun className="w-4 h-4 stroke-[1.8] text-ochre-600" />
          )}
        </button>

        {/* Profile Menu */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setShowProfileMenu(!showProfileMenu)}
            className="flex items-center gap-2 pl-1.5 pr-2.5 py-1.5 rounded-element border border-edge-light dark:border-edge-dark bg-surface-light dark:bg-surface-dark hover:border-edge-strong transition-colors text-left shadow-subtle"
            aria-label="User menu"
          >
            <div className="w-6 h-6 rounded-full bg-forest-700 text-white font-semibold text-[10px] flex items-center justify-center shrink-0">
              {getInitials(user?.name)}
            </div>
            <span className="text-xs font-medium text-ink-primary dark:text-stone-200 hidden sm:inline max-w-[110px] truncate">
              {user?.name || "User"}
            </span>
            <ChevronDown className="w-3.5 h-3.5 text-ink-muted hidden sm:inline" />
          </button>

          {showProfileMenu && (
            <div
              className="absolute right-0 mt-2 w-56 rounded-card border border-edge-light dark:border-edge-dark bg-surface-light dark:bg-surface-dark shadow-card-hover p-2 z-50 text-xs space-y-1"
              onMouseLeave={() => setShowProfileMenu(false)}
            >
              <div className="px-2.5 py-2 border-b border-edge-light dark:border-edge-dark">
                <p className="font-semibold text-ink-primary dark:text-stone-100 truncate">
                  {user?.name}
                </p>
                <p className="text-[11px] text-ink-muted dark:text-stone-400 truncate">
                  {user?.email}
                </p>
              </div>

              {onNavigateTab && (
                <button
                  type="button"
                  onClick={() => {
                    setShowProfileMenu(false);
                    onNavigateTab("settings");
                  }}
                  className="w-full flex items-center gap-2 px-2.5 py-2 rounded-element text-ink-secondary dark:text-stone-300 hover:bg-stone-100 dark:hover:bg-stone-800 transition-colors text-left font-medium"
                >
                  <Settings className="w-3.5 h-3.5" />
                  <span>{t("nav.settings")}</span>
                </button>
              )}

              <button
                type="button"
                onClick={() => {
                  setShowProfileMenu(false);
                  logout();
                }}
                className="w-full flex items-center gap-2 px-2.5 py-2 rounded-element text-status-danger hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors text-left font-medium"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>{t("nav.logout")}</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
