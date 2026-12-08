import React from "react";
import {
  LayoutDashboard,
  ShoppingBag,
  CalendarClock,
  HardDrive,
  Map,
  Sparkles,
} from "lucide-react";
import { useI18n } from "../../context/I18nContext";

export function MobileNav({ currentTab, onSelectTab }) {
  const { t } = useI18n();

  const navItems = [
    { id: "dashboard", label: t("nav.dashboard"), icon: LayoutDashboard },
    { id: "reminders", label: t("nav.reminders"), icon: CalendarClock },
    { id: "shopping", label: t("nav.shopping"), icon: ShoppingBag },
    { id: "storage", label: t("nav.storage"), icon: HardDrive },
    { id: "map", label: t("nav.map"), icon: Map },
    { id: "ai", label: t("nav.ai"), icon: Sparkles },
  ];

  return (
    <nav className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-white/95 dark:bg-[#171E2E]/95 backdrop-blur-md border-t border-edge-light dark:border-edge-dark flex items-center justify-around h-16 px-1 safe-bottom shadow-card">
      {navItems.map((item) => {
        const Icon = item.icon;
        const isActive = currentTab === item.id;
        return (
          <button
            key={item.id}
            type="button"
            onClick={() => onSelectTab(item.id)}
            className={`relative flex flex-col items-center justify-center min-h-[44px] flex-1 min-w-0 px-1 py-1.5 rounded-element transition-colors ${
              isActive
                ? "text-blue-700 dark:text-blue-300 font-semibold bg-blue-50/90 dark:bg-blue-950/50"
                : "text-ink-secondary dark:text-slate-400 hover:text-ink-primary dark:hover:text-slate-200"
            }`}
          >
            {isActive && (
              <span className="absolute top-0.5 w-5 h-[2.5px] rounded-full bg-blue-600 dark:bg-blue-400" />
            )}
            <Icon className="w-4 h-4 stroke-[1.9]" />
            <span className="text-[10px] mt-1 leading-none tracking-tight truncate max-w-full">
              {item.label}
            </span>
          </button>
        );
      })}
    </nav>
  );
}
