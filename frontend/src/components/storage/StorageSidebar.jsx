import React from "react";
import {
  Folder,
  Users,
  Clock,
  Star,
  Trash2,
  LayoutGrid,
  HardDrive,
} from "lucide-react";
import { useI18n } from "../../context/I18nContext";
import { formatBytes } from "./storageUtils";

const SECTION_ITEMS = [
  { id: "my_drive", icon: Folder, color: "text-ochre-600 dark:text-ochre-200" },
  { id: "shared", icon: Users, color: "text-forest-700 dark:text-forest-300" },
  { id: "recent", icon: Clock, color: "text-ink-secondary dark:text-stone-300" },
  { id: "starred", icon: Star, color: "text-ochre-500 dark:text-ochre-200" },
  { id: "trash", icon: Trash2, color: "text-status-danger dark:text-red-400" },
  { id: "all", icon: LayoutGrid, color: "text-ink-secondary dark:text-stone-300" },
];

export function StorageSidebar({ activeSection, onSelectSection, usage }) {
  const { t, formatNumber } = useI18n();

  const quotaBytes = usage?.quota_bytes || 5 * 1024 * 1024 * 1024;
  const usedBytes = usage?.used_bytes || 0;
  const availableBytes = usage?.available_bytes ?? quotaBytes;
  const usedPercent = usage?.used_percentage ?? 0;
  const progressWidth = Math.min(100, Math.max(usedBytes > 0 ? 2 : 0, usedPercent));

  return (
    <aside className="space-y-4">
      {/* Section Rail */}
      <div className="bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card p-2 shadow-subtle space-y-1">
        {SECTION_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activeSection === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectSection(item.id)}
              className={`relative w-full flex items-center justify-between gap-2.5 px-3 py-2.5 rounded-card-sm text-left text-xs sm:text-[13px] transition-all duration-150 ${
                isActive
                  ? "bg-forest-50 dark:bg-forest-900/30 text-forest-800 dark:text-forest-100 font-semibold shadow-subtle"
                  : "text-ink-secondary dark:text-stone-400 hover:bg-surface-warm dark:hover:bg-stone-800/60 hover:text-ink-primary dark:hover:text-stone-100"
              }`}
            >
              {isActive && (
                <span className="absolute left-0 top-2 bottom-2 w-[3px] rounded-r-full bg-forest-700 dark:bg-forest-400" />
              )}
              <span className="flex items-center gap-2.5 min-w-0">
                <Icon
                  className={`w-4 h-4 shrink-0 stroke-[1.85] ${
                    isActive ? "text-forest-700 dark:text-forest-300" : item.color
                  }`}
                />
                <span className="truncate">{t(`storage.sections.${item.id}`)}</span>
              </span>

              {item.id === "trash" && (usage?.trashed_items || 0) > 0 && (
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-full bg-stone-200/80 dark:bg-stone-800 text-ink-secondary dark:text-stone-300">
                  {formatNumber(usage.trashed_items)}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Dynamic Storage Usage Card */}
      <div className="bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card p-4 shadow-subtle space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <HardDrive className="w-4 h-4 text-forest-700 dark:text-forest-300 shrink-0" />
            <span className="text-xs font-semibold text-ink-primary dark:text-stone-100 truncate">
              {t("storage.usage.used")}: {formatBytes(usedBytes)}
            </span>
          </div>
          <span className="text-xs font-semibold font-mono text-forest-700 dark:text-forest-300 shrink-0">
            {formatNumber(Math.round(usedPercent))}%
          </span>
        </div>

        <div className="h-2 rounded-full bg-page-light dark:bg-stone-800 overflow-hidden border border-edge-light/60 dark:border-edge-dark">
          <div
            className={`h-full rounded-full transition-all duration-300 ${
              usedPercent > 90
                ? "bg-status-danger"
                : usedPercent > 75
                ? "bg-ochre-500"
                : "bg-forest-700 dark:bg-forest-500"
            }`}
            style={{ width: `${progressWidth}%` }}
          />
        </div>

        <div className="space-y-1.5 pt-1 text-[11px] text-ink-secondary dark:text-stone-400">
          <div className="flex items-center justify-between">
            <span>{t("storage.usage.total")}</span>
            <span className="font-mono font-medium text-ink-primary dark:text-stone-200">
              {formatBytes(quotaBytes, 0)}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span>{t("storage.usage.available")}</span>
            <span className="font-mono font-medium text-ink-primary dark:text-stone-200">
              {formatBytes(availableBytes)}
            </span>
          </div>
        </div>
      </div>
    </aside>
  );
}
