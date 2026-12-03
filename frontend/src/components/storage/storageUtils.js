import {
  FileText,
  Image as ImageIcon,
  Music,
  Video,
  Archive,
  File,
} from "lucide-react";

export function formatBytes(bytes, decimals = 1) {
  if (bytes === null || bytes === undefined || bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.min(Math.floor(Math.log(bytes) / Math.log(k)), sizes.length - 1);
  const value = bytes / Math.pow(k, i);
  return `${i === 0 ? Math.round(value) : value.toFixed(decimals)} ${sizes[i]}`;
}

export function formatStorageDate(dateStr, language = "en") {
  if (!dateStr) return "";
  const date = new Date(dateStr);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(language === "bn" ? "bn-BD" : "en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(date);
}

const CATEGORY_VISUALS = {
  document: {
    icon: FileText,
    tintBg: "bg-gradient-to-br from-forest-50 via-surface-warm to-ochre-50/70 dark:from-forest-900/30 dark:via-surface-dark dark:to-stone-900",
    iconColor: "text-forest-700 dark:text-forest-300",
    badgeClass: "bg-forest-50 text-forest-800 border-forest-200 dark:bg-forest-900/40 dark:text-forest-200 dark:border-forest-800/50",
  },
  image: {
    icon: ImageIcon,
    tintBg: "bg-gradient-to-br from-emerald-50 via-surface-warm to-teal-50 dark:from-emerald-950/30 dark:via-surface-dark dark:to-stone-900",
    iconColor: "text-emerald-700 dark:text-emerald-300",
    badgeClass: "bg-emerald-50 text-emerald-800 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-200 dark:border-emerald-800/50",
  },
  audio: {
    icon: Music,
    tintBg: "bg-gradient-to-br from-ochre-50 via-surface-warm to-amber-50 dark:from-ochre-700/20 dark:via-surface-dark dark:to-stone-900",
    iconColor: "text-ochre-600 dark:text-ochre-200",
    badgeClass: "bg-ochre-50 text-ochre-700 border-ochre-200 dark:bg-ochre-700/25 dark:text-ochre-200 dark:border-ochre-700/40",
  },
  video: {
    icon: Video,
    tintBg: "bg-gradient-to-br from-stone-100 via-surface-warm to-forest-50/60 dark:from-stone-800 dark:via-surface-dark dark:to-forest-900/30",
    iconColor: "text-forest-800 dark:text-forest-200",
    badgeClass: "bg-stone-100 text-ink-primary border-edge-strong dark:bg-stone-800 dark:text-stone-200 dark:border-stone-700",
  },
  archive: {
    icon: Archive,
    tintBg: "bg-gradient-to-br from-amber-50/70 via-surface-warm to-stone-100 dark:from-stone-800 dark:via-surface-dark dark:to-stone-900",
    iconColor: "text-ochre-700 dark:text-ochre-200",
    badgeClass: "bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/40 dark:text-amber-200 dark:border-amber-800/40",
  },
  other: {
    icon: File,
    tintBg: "bg-gradient-to-br from-stone-100 to-surface-warm dark:from-stone-800 dark:to-surface-dark",
    iconColor: "text-ink-secondary dark:text-stone-300",
    badgeClass: "bg-stone-100 text-ink-secondary border-edge-light dark:bg-stone-800 dark:text-stone-300 dark:border-edge-dark",
  },
};

export function getCategoryVisual(category) {
  return CATEGORY_VISUALS[category] || CATEGORY_VISUALS.other;
}
