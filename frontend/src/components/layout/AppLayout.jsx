import React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sidebar } from "./Sidebar";
import { MobileNav } from "./MobileNav";
import { Globe, Sun, Moon, LogOut, BellRing, Check, X, Compass } from "lucide-react";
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
    <div className="flex min-h-screen bg-page-light dark:bg-page-dark editorial-canvas text-ink-primary dark:text-stone-100 font-sans">
      {/* Desktop Collapsible Sidebar */}
      <Sidebar currentTab={currentTab} onSelectTab={onSelectTab} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 pb-20 md:pb-10">
        {/* Mobile Top Header */}
        <header className="md:hidden flex items-center justify-between px-4 h-14 bg-surface-warm/95 dark:bg-surface-dark-sidebar/95 backdrop-blur-md border-b border-edge-light dark:border-edge-dark sticky top-0 z-30">
          <button
            type="button"
            onClick={() => onSelectTab("dashboard")}
            className="flex items-center gap-2.5 text-left"
          >
            <div className="w-7 h-7 rounded-element bg-forest-700 text-white flex items-center justify-center">
              <Compass className="w-3.5 h-3.5" />
            </div>
            <span className="text-sm font-bold text-ink-primary dark:text-stone-100 tracking-tight">
              {t("app.name")}
            </span>
          </button>

          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={toggleLanguage}
              className="p-2 text-ink-secondary hover:text-forest-700 dark:hover:text-forest-300 rounded-element transition-colors"
              aria-label="Toggle language"
            >
              <Globe className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 text-ink-secondary hover:text-forest-700 dark:hover:text-forest-300 rounded-element transition-colors"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
            </button>
            <button
              type="button"
              onClick={logout}
              className="p-2 text-ink-secondary hover:text-status-danger rounded-element transition-colors"
              aria-label="Logout"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 px-4 py-6 sm:px-8 sm:py-8 lg:px-10 max-w-6xl w-full mx-auto">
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
                    className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 px-4 py-3 rounded-card bg-ochre-50 dark:bg-ochre-700/20 border border-ochre-200 dark:border-ochre-700/40 shadow-subtle"
                  >
                    <div className="flex items-start sm:items-center gap-3 min-w-0">
                      <div className="w-8 h-8 rounded-element bg-ochre-600 text-white flex items-center justify-center shrink-0">
                        <BellRing className="w-4 h-4" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-xs sm:text-sm font-semibold text-ink-primary dark:text-stone-100 truncate">
                          Reminder due: {alert.title}
                        </p>
                        <p className="text-[11px] text-ink-secondary dark:text-stone-400">
                          Scheduled for {formatTimeAmPm(alert.due_time)} ({alert.due_date}, Asia/Dhaka)
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      {permission === "default" && (
                        <button
                          type="button"
                          onClick={requestPermission}
                          className="px-2.5 py-1.5 text-[11px] font-medium text-ochre-700 dark:text-ochre-200 hover:underline"
                        >
                          Enable desktop alerts
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => markAlertDone(alert.id)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-element bg-forest-700 hover:bg-forest-800 text-white transition-colors"
                      >
                        <Check className="w-3.5 h-3.5" />
                        <span>Done</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => dismissAlert(alert.id)}
                        className="p-1.5 text-ink-muted hover:text-ink-primary dark:hover:text-stone-200 rounded-element transition-colors"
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

      {/* Mobile Bottom Navigation */}
      <MobileNav currentTab={currentTab} onSelectTab={onSelectTab} />
    </div>
  );
}
