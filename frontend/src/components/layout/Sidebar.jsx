import React, { useState } from "react";
import {
  LayoutDashboard,
  ShoppingBag,
  CalendarClock,
  BookOpen,
  HardDrive,
  Map,
  Sparkles,
  User,
  Settings,
  ClipboardList,
  LogOut,
  Sun,
  Moon,
  Globe,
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
    { id: "ai", label: t("nav.ai"), icon: Sparkles },
    { id: "profile", label: t("nav.profile"), icon: User },
    { id: "audit", label: t("nav.audit"), icon: ClipboardList },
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
      className={`hidden md:flex flex-col shrink-0 bg-surface-sidebar/95 dark:bg-surface-dark-sidebar/95 backdrop-blur-md border-r border-edge-light dark:border-edge-dark h-[calc(100vh-64px)] sticky top-16 select-none transition-all duration-200 ease-out ${
        collapsed ? "w-[76px]" : "w-[252px]"
      }`}
    >
      {/* Collapse / Expand Header */}
      <div className="px-3.5 pt-3 pb-1 flex items-center justify-between">
        {!collapsed && (
          <span className="px-2 text-[10.5px] font-bold text-ink-muted dark:text-slate-500 uppercase tracking-[0.12em]">
            Workspace
          </span>
        )}
        <button
          type="button"
          onClick={() => setCollapsed((prev) => !prev)}
          className={`p-1.5 text-ink-muted hover:text-blue-600 dark:hover:text-blue-400 hover:bg-blue-50 dark:hover:bg-slate-800 rounded-element transition-colors ${
            collapsed ? "mx-auto" : ""
          }`}
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <PanelLeftOpen className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
        </button>
      </div>

      {/* Main Navigation */}
      <nav className="flex-1 px-2.5 py-2 space-y-1 overflow-y-auto">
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
                collapsed ? "justify-center px-2" : "justify-start px-2.5"
              } gap-3 py-2 text-left rounded-card-sm transition-all duration-150 ${
                isActive
                  ? "bg-blue-100/90 dark:bg-blue-950/70 text-blue-700 dark:text-blue-300 font-bold shadow-subtle"
                  : "text-ink-primary/85 dark:text-slate-300 hover:bg-surface-muted dark:hover:bg-slate-800/70 hover:translate-x-0.5"
              }`}
            >
              {isActive && !collapsed && (
                <span className="absolute left-0 top-2 bottom-2 w-[3.5px] rounded-full bg-gradient-to-b from-blue-400 to-blue-700" />
              )}
              <span
                className={`w-[30px] h-[30px] rounded-[9px] flex items-center justify-center shrink-0 transition-colors ${
                  isActive
                    ? "bg-white dark:bg-slate-900 text-blue-600 dark:text-blue-300 shadow-subtle"
                    : "bg-surface-muted dark:bg-slate-800 text-ink-secondary dark:text-slate-400 group-hover:text-blue-600 dark:group-hover:text-blue-300"
                }`}
              >
                <Icon className="w-4 h-4 stroke-[1.9]" />
              </span>
              {!collapsed && (
                <span className="text-[13.5px] truncate">{item.label}</span>
              )}
            </button>
          );
        })}

        {/* Reference AI Assistant Sidebar Promo Card */}
        {!collapsed && (
          <div className="pt-3">
            <div className="card-ai-border rounded-card p-3.5 space-y-2.5">
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-gradient-to-r from-blue-400 to-blue-700 shrink-0" />
                <p className="text-xs font-extrabold text-ink-primary dark:text-slate-100 tracking-tight">
                  {language === "bn" ? "আপনার AI সহকারী" : "Your AI Assistant"}
                </p>
              </div>
              <p className="text-[11.5px] text-ink-secondary dark:text-slate-400 leading-relaxed">
                {language === "bn"
                  ? "বাংলা বা ইংরেজিতে জিজ্ঞেস করুন — রিমাইন্ডার, বাজার, পড়াশোনা ও মানচিত্র।"
                  : "Ask in Bengali or English across reminders, shopping, study, and maps."}
              </p>
              <button
                type="button"
                onClick={() => onSelectTab("ai")}
                className="w-full py-2 px-3 rounded-element text-xs font-semibold text-white bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 shadow-accent transition-all"
              >
                {language === "bn" ? "AI-কে জিজ্ঞেস করুন" : "Ask the AI"}
              </button>
            </div>
          </div>
        )}
      </nav>

      {/* Compact Controls + User Footer */}
      <div className="p-2.5 border-t border-edge-light dark:border-edge-dark space-y-2 bg-surface-warm/70 dark:bg-slate-900/40">
        {!collapsed && (
          <div className="grid grid-cols-2 gap-1.5">
            <button
              type="button"
              onClick={toggleLanguage}
              className="flex items-center justify-center gap-1.5 py-1.5 px-2 text-[11px] font-semibold rounded-element bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-secondary dark:text-slate-300 hover:border-blue-400 transition-colors"
            >
              <Globe className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
              <span>{language === "en" ? "EN" : "বাংলা"}</span>
            </button>
            <button
              type="button"
              onClick={cycleTheme}
              className="flex items-center justify-center gap-1.5 py-1.5 px-2 text-[11px] font-semibold rounded-element bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-secondary dark:text-slate-300 hover:border-blue-400 transition-colors"
            >
              {theme === "dark" ? (
                <Moon className="w-3.5 h-3.5 text-blue-400" />
              ) : (
                <Sun className="w-3.5 h-3.5 text-amber-500" />
              )}
              <span className="capitalize">{theme}</span>
            </button>
          </div>
        )}

        <div
          className={`flex items-center ${
            collapsed ? "justify-center" : "justify-between"
          } gap-2 px-2 py-1.5 rounded-card-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark`}
        >
          <button
            type="button"
            onClick={() => onSelectTab("profile")}
            className="flex items-center gap-2 min-w-0 text-left"
          >
            <div className="w-7 h-7 rounded-full bg-gradient-to-br from-blue-400 to-blue-700 text-white text-[11px] font-bold flex items-center justify-center shrink-0">
              {getInitials(user?.name)}
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <p className="text-xs font-semibold text-ink-primary dark:text-slate-100 truncate">
                  {user?.name || "User"}
                </p>
                <p className="text-[10px] text-ink-muted dark:text-slate-400 truncate">
                  {user?.email || ""}
                </p>
              </div>
            )}
          </button>

          {!collapsed && (
            <button
              type="button"
              onClick={logout}
              className="p-1.5 text-ink-muted hover:text-status-danger hover:bg-red-50 dark:hover:bg-red-950/30 rounded-element transition-colors shrink-0"
              title={t("nav.logout")}
              aria-label={t("nav.logout")}
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>
    </aside>
  );
}
