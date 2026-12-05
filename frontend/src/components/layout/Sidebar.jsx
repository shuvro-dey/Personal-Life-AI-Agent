import React, { useState } from "react";
import {
  LayoutDashboard,
  ShoppingBag,
  CalendarClock,
  BookOpen,
  HardDrive,
  Map,
  Settings,
  LogOut,
  Sun,
  Moon,
  Globe,
  Compass,
  PanelLeftClose,
  PanelLeftOpen,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useI18n } from "../../context/I18nContext";
import { useTheme } from "../../context/ThemeContext";

export function Sidebar({ currentTab, onSelectTab }) {
  const { user, logout } = useAuth();
  const { t, language, setLanguage } = useI18n();
  const { theme, setTheme } = useTheme();
  const [collapsed, setCollapsed] = useState(false);

  const navItems = [
    { id: "dashboard", label: t("nav.dashboard"), icon: LayoutDashboard },
    { id: "reminders", label: t("nav.reminders"), icon: CalendarClock },
    { id: "shopping", label: t("nav.shopping"), icon: ShoppingBag },
    { id: "study", label: t("nav.study"), icon: BookOpen },
    { id: "storage", label: t("nav.storage"), icon: HardDrive },
    { id: "map", label: t("nav.map"), icon: Map },
    { id: "settings", label: t("nav.settings"), icon: Settings },
  ];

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
    <aside
      className={`hidden md:flex flex-col shrink-0 bg-surface-sidebar dark:bg-surface-dark-sidebar border-r border-edge-light dark:border-edge-dark h-screen sticky top-0 select-none transition-all duration-200 ease-out ${
        collapsed ? "w-[74px]" : "w-64"
      }`}
    >
      {/* Product Identity & Collapse Control */}
      <div className="px-4 py-4 border-b border-edge-light dark:border-edge-dark flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => onSelectTab("dashboard")}
          className={`flex items-center gap-2.5 text-left min-w-0 group ${
            collapsed ? "mx-auto" : ""
          }`}
          title={t("app.name")}
        >
          <div className="w-8 h-8 rounded-element bg-forest-700 text-white flex items-center justify-center shrink-0 shadow-subtle group-hover:bg-forest-800 transition-colors">
            <Compass className="w-4 h-4 stroke-[2]" />
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <h1 className="text-[13px] font-bold tracking-tight text-ink-primary dark:text-stone-100 leading-tight truncate">
                {t("app.name")}
              </h1>
              <p className="text-[10px] font-medium text-ink-muted dark:text-stone-400 mt-0.5 truncate">
                Daily Coordinator
              </p>
            </div>
          )}
        </button>

        {!collapsed && (
          <button
            type="button"
            onClick={() => setCollapsed(true)}
            className="p-1.5 text-ink-muted hover:text-ink-primary dark:hover:text-stone-200 hover:bg-stone-200/60 dark:hover:bg-stone-800 rounded-element transition-colors shrink-0"
            title="Collapse sidebar"
            aria-label="Collapse sidebar"
          >
            <PanelLeftClose className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Expand button when collapsed */}
      {collapsed && (
        <div className="px-3 pt-3 flex justify-center">
          <button
            type="button"
            onClick={() => setCollapsed(false)}
            className="p-2 text-ink-muted hover:text-ink-primary dark:hover:text-stone-200 hover:bg-stone-200/60 dark:hover:bg-stone-800 rounded-element transition-colors"
            title="Expand sidebar"
            aria-label="Expand sidebar"
          >
            <PanelLeftOpen className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Main Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {!collapsed && (
          <div className="px-2.5 pb-2 text-[10px] font-semibold text-ink-muted dark:text-stone-500 uppercase tracking-[0.12em]">
            Workspace
          </div>
        )}

        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectTab(item.id)}
              title={collapsed ? item.label : undefined}
              className={`relative group w-full flex items-center ${
                collapsed ? "justify-center px-2" : "justify-start px-3"
              } gap-3 py-2.5 text-left rounded-element transition-all duration-150 ${
                isActive
                  ? "bg-surface-light dark:bg-surface-dark text-forest-800 dark:text-forest-200 font-semibold shadow-subtle border border-edge-light dark:border-edge-dark"
                  : "text-ink-secondary dark:text-stone-400 border border-transparent hover:bg-stone-200/50 dark:hover:bg-stone-800/50 hover:text-ink-primary dark:hover:text-stone-100"
              }`}
            >
              {isActive && !collapsed && (
                <span className="absolute left-0 top-2 bottom-2 w-[3px] rounded-r-full bg-forest-700 dark:bg-forest-400" />
              )}
              <Icon
                className={`w-4 h-4 shrink-0 stroke-[1.85] transition-colors ${
                  isActive
                    ? "text-forest-700 dark:text-forest-300"
                    : "text-ink-muted dark:text-stone-400 group-hover:text-ink-primary dark:group-hover:text-stone-200"
                }`}
              />
              {!collapsed && (
                <span className="text-[13px] truncate">{item.label}</span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Bottom Preferences & Account */}
      <div className="p-3 border-t border-edge-light dark:border-edge-dark space-y-2.5">
        {!collapsed ? (
          <div className="grid grid-cols-2 gap-1.5">
            <button
              type="button"
              onClick={toggleLanguage}
              className="flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-element bg-surface-light/80 dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-[11px] font-semibold text-ink-secondary dark:text-stone-300 hover:border-edge-strong hover:text-ink-primary dark:hover:text-stone-100 transition-colors"
              title="Switch Language"
            >
              <Globe className="w-3.5 h-3.5 text-forest-700 dark:text-forest-300" />
              <span className="uppercase tracking-wider">{language}</span>
            </button>

            <button
              type="button"
              onClick={cycleTheme}
              className="flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-element bg-surface-light/80 dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-[11px] font-semibold text-ink-secondary dark:text-stone-300 hover:border-edge-strong hover:text-ink-primary dark:hover:text-stone-100 transition-colors capitalize"
              title={`Current theme: ${theme}`}
            >
              {theme === "dark" ? (
                <Moon className="w-3.5 h-3.5 text-ochre-500" />
              ) : (
                <Sun className="w-3.5 h-3.5 text-ochre-600" />
              )}
              <span>{theme}</span>
            </button>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-1.5">
            <button
              type="button"
              onClick={cycleTheme}
              className="p-2 rounded-element text-ink-secondary dark:text-stone-300 hover:bg-stone-200/60 dark:hover:bg-stone-800 transition-colors"
              title={`Theme: ${theme}`}
            >
              {theme === "dark" ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
            </button>
          </div>
        )}

        {/* User Card & Logout */}
        <div
          className={`flex items-center ${
            collapsed ? "justify-center p-1.5" : "justify-between px-2.5 py-2"
          } rounded-element bg-surface-light/85 dark:bg-surface-dark border border-edge-light dark:border-edge-dark`}
        >
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-7 h-7 rounded-full bg-forest-700 text-white font-semibold text-[11px] flex items-center justify-center shrink-0">
              {getInitials(user?.name)}
            </div>
            {!collapsed && (
              <div className="min-w-0 pr-1">
                <p className="text-xs font-semibold text-ink-primary dark:text-stone-100 truncate">
                  {user?.name || "User"}
                </p>
                <p className="text-[10px] text-ink-muted dark:text-stone-400 truncate">
                  {user?.email}
                </p>
              </div>
            )}
          </div>
          {!collapsed && (
            <button
              type="button"
              onClick={logout}
              className="p-1.5 text-ink-muted hover:text-status-danger hover:bg-red-50 dark:hover:bg-red-950/30 rounded-element transition-colors shrink-0"
              title={t("nav.logout")}
              aria-label="Sign out"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>
    </aside>
  );
}
