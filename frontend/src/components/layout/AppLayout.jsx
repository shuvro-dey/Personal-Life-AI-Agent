import React from "react";
import { Sidebar } from "./Sidebar";
import { MobileNav } from "./MobileNav";
import { Globe, Sun, Moon, LogOut, BellRing, Check, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useI18n } from "../../context/I18nContext";
import { useTheme } from "../../context/ThemeContext";
import { useNotifications } from "../../context/NotificationContext";
import { formatTimeAmPm } from "../../utils/dateUtils";

export function AppLayout({ currentTab, onSelectTab, children }) {
  const { logout } = useAuth();
  const { t, language, setLanguage } = useI18n();
  const { theme, setTheme } = useTheme();
  const { dueAlerts, dismissAlert, markAlertDone, permission, requestPermission } = useNotifications();

  const toggleLanguage = () => {
    setLanguage(language === "en" ? "bn" : "en");
  };

  const toggleTheme = () => {
    if (theme === "light") setTheme("dark");
    else if (theme === "dark") setTheme("system");
    else setTheme("light");
  };

  return (
    <div className="flex min-h-screen bg-page-light dark:bg-page-dark text-slate-900 dark:text-slate-100 font-sans">
      {/* Desktop Sidebar */}
      <Sidebar currentTab={currentTab} onSelectTab={onSelectTab} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 pb-16 md:pb-6">
        {/* Mobile Top Header */}
        <header className="md:hidden flex items-center justify-between px-4 h-14 bg-surface-light/95 dark:bg-surface-dark/95 backdrop-blur-md border-b border-edge-light dark:border-edge-dark sticky top-0 z-30">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-indigo-500"></span>
            <span className="text-sm font-bold text-navy-900 dark:text-slate-100">
              {t("app.name")}
            </span>
          </div>

          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={toggleLanguage}
              className="p-2 text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
              aria-label="Toggle language"
            >
              <Globe className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
            </button>
            <button
              type="button"
              onClick={logout}
              className="p-2 text-slate-500 hover:text-status-danger"
              aria-label="Logout"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 p-4 md:p-8 max-w-6xl w-full mx-auto">
          {dueAlerts.length > 0 && (
            <div className="mb-5 space-y-2">
              {dueAlerts.map((alert) => (
                <div
                  key={alert.id}
                  role="alert"
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 px-4 py-3 rounded-card bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800/60 shadow-subtle"
                >
                  <div className="flex items-start sm:items-center gap-3 min-w-0">
                    <div className="w-8 h-8 rounded-element bg-indigo-500 text-white flex items-center justify-center shrink-0">
                      <BellRing className="w-4 h-4" />
                    </div>
                    <div className="min-w-0">
                      <p className="text-xs font-semibold text-navy-900 dark:text-slate-100 truncate">
                        Reminder due: {alert.title}
                      </p>
                      <p className="text-[11px] text-slate-600 dark:text-slate-400">
                        Scheduled for {formatTimeAmPm(alert.due_time)} ({alert.due_date}, Asia/Dhaka)
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    {permission === "default" && (
                      <button
                        type="button"
                        onClick={requestPermission}
                        className="px-2.5 py-1.5 text-[11px] font-medium text-indigo-700 dark:text-indigo-300 hover:underline"
                      >
                        Enable desktop alerts
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => markAlertDone(alert.id)}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-semibold rounded-element bg-indigo-500 hover:bg-indigo-600 text-white transition-colors"
                    >
                      <Check className="w-3.5 h-3.5" />
                      <span>Done</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => dismissAlert(alert.id)}
                      className="p-1.5 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 rounded-element transition-colors"
                      aria-label="Dismiss reminder alert"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
          {children}
        </main>
      </div>

      {/* Mobile Bottom Navigation */}
      <MobileNav currentTab={currentTab} onSelectTab={onSelectTab} />
    </div>
  );
}
