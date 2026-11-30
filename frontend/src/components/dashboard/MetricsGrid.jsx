import React from "react";
import {
  CalendarClock,
  CheckCircle2,
  Clock,
  AlertCircle,
  ArrowUpRight,
} from "lucide-react";
import { useI18n } from "../../context/I18nContext";
import { getDhakaDateString } from "../../utils/dateUtils";

export function MetricsGrid({
  overview,
  allReminders = [],
  onNavigateTab,
}) {
  const { formatNumber } = useI18n();
  const todayKey = getDhakaDateString();

  const todayPrioritiesCount = overview?.today_reminders_count || 0;
  const upcomingCount = allReminders.filter(
    (r) => r.status !== "done" && r.due_date > todayKey
  ).length;
  const pendingCount = allReminders.filter((r) => r.status !== "done").length;
  const completedCount = allReminders.filter((r) => r.status === "done").length;
  const overdueDeadlinesCount = allReminders.filter(
    (r) => r.status !== "done" && r.due_date < todayKey
  ).length;

  const stats = [
    {
      id: "today",
      label: "Today's Priorities",
      value: todayPrioritiesCount,
      detail: todayPrioritiesCount > 0 ? "Scheduled for today" : "All clear today",
      icon: CalendarClock,
      accent: "text-forest-700 dark:text-forest-300",
    },
    {
      id: "upcoming",
      label: "Upcoming Tasks",
      value: upcomingCount,
      detail: `${formatNumber(pendingCount)} total pending`,
      icon: Clock,
      accent: "text-ink-secondary dark:text-stone-300",
    },
    {
      id: "completed",
      label: "Completed Tasks",
      value: completedCount,
      detail:
        allReminders.length > 0
          ? `${Math.round((completedCount / allReminders.length) * 100)}% completion rate`
          : "No tasks logged yet",
      icon: CheckCircle2,
      accent: "text-status-success dark:text-emerald-400",
    },
    {
      id: "deadlines",
      label: "Important Deadlines",
      value: overdueDeadlinesCount > 0 ? overdueDeadlinesCount : todayPrioritiesCount + upcomingCount,
      detail:
        overdueDeadlinesCount > 0
          ? "Overdue items needing review"
          : "Active upcoming commitments",
      icon: AlertCircle,
      accent:
        overdueDeadlinesCount > 0
          ? "text-ochre-600 dark:text-ochre-200"
          : "text-forest-700 dark:text-forest-300",
    },
  ];

  return (
    <section
      aria-label="Daily overview metrics"
      className="rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-subtle grid grid-cols-2 lg:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-edge-light dark:divide-edge-dark overflow-hidden"
    >
      {stats.map((item) => {
        const Icon = item.icon;
        return (
          <button
            key={item.id}
            type="button"
            onClick={() => onNavigateTab("reminders")}
            className="group p-4 sm:p-5 text-left hover:bg-surface-warm dark:hover:bg-stone-800/40 transition-colors flex flex-col justify-between gap-3"
          >
            <div className="flex items-center justify-between w-full">
              <span className="text-[11px] font-semibold uppercase tracking-[0.08em] text-ink-secondary dark:text-stone-400">
                {item.label}
              </span>
              <Icon className={`w-4 h-4 stroke-[1.9] ${item.accent}`} />
            </div>

            <div className="flex items-baseline justify-between gap-2">
              <span className="text-2xl sm:text-3xl font-bold tracking-tight text-ink-primary dark:text-stone-100 tabular-nums">
                {formatNumber(item.value)}
              </span>
              <ArrowUpRight className="w-3.5 h-3.5 text-ink-muted opacity-0 group-hover:opacity-100 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-all" />
            </div>

            <p className="text-[11px] text-ink-muted dark:text-stone-400 truncate">
              {item.detail}
            </p>
          </button>
        );
      })}
    </section>
  );
}
