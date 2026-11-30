import React from "react";
import {
  Activity,
  CalendarPlus,
  CalendarX,
  ShoppingBag,
  BookOpen,
  LogIn,
  Trash2,
  Sparkles,
} from "lucide-react";
import { formatRelativeTime } from "../../utils/dateUtils";

export function RecentActivityCard({ activities = [] }) {
  const getActivityMeta = (action) => {
    switch (action) {
      case "reminder_created":
        return {
          icon: CalendarPlus,
          dot: "text-forest-700 dark:text-forest-300",
          title: "Reminder created",
        };
      case "reminder_deleted":
        return {
          icon: CalendarX,
          dot: "text-status-danger",
          title: "Reminder removed",
        };
      case "shopping_list_created":
        return {
          icon: ShoppingBag,
          dot: "text-forest-700 dark:text-forest-300",
          title: "Shopping list created",
        };
      case "shopping_list_deleted":
        return {
          icon: Trash2,
          dot: "text-status-danger",
          title: "Shopping list removed",
        };
      case "study_session_created":
        return {
          icon: BookOpen,
          dot: "text-ochre-600 dark:text-ochre-200",
          title: "Study session created",
        };
      case "study_session_deleted":
        return {
          icon: Trash2,
          dot: "text-status-danger",
          title: "Study session deleted",
        };
      case "user_login":
        return {
          icon: LogIn,
          dot: "text-ink-secondary dark:text-stone-400",
          title: "Account sign in",
        };
      default:
        return {
          icon: Sparkles,
          dot: "text-ink-secondary dark:text-stone-400",
          title: action.replace(/_/g, " "),
        };
    }
  };

  const getActivityDetail = (item) => {
    if (!item.details) return "";
    if (item.details.title) return item.details.title;
    if (item.details.email) return item.details.email;
    return "";
  };

  return (
    <section className="space-y-3.5 pt-2">
      {/* Header */}
      <div className="flex items-center justify-between pb-2.5 border-b border-edge-light dark:border-edge-dark">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-ink-secondary dark:text-stone-400 stroke-[1.8]" />
          <h3 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
            Activity Summary
          </h3>
        </div>
        <span className="text-[10px] font-semibold uppercase tracking-[0.1em] text-ink-muted dark:text-stone-500">
          Audit Log
        </span>
      </div>

      {/* Activity Feed — Flat Chronological List */}
      {activities.length === 0 ? (
        <div className="py-6 text-center space-y-1.5">
          <p className="text-xs font-medium text-ink-secondary dark:text-stone-300">
            No recent activity recorded
          </p>
          <p className="text-[11px] text-ink-muted dark:text-stone-500">
            Actions across Reminders, Shopping, and Study appear here.
          </p>
        </div>
      ) : (
        <div className="divide-y divide-edge-light/70 dark:divide-edge-dark">
          {activities.slice(0, 6).map((act) => {
            const meta = getActivityMeta(act.action);
            const ActIcon = meta.icon;
            const detailText = getActivityDetail(act);
            const timeFormatted = formatRelativeTime(act.created_at);

            return (
              <div key={act.id} className="py-2.5 flex items-start gap-3">
                <ActIcon className={`w-3.5 h-3.5 mt-0.5 shrink-0 ${meta.dot}`} />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-medium text-ink-primary dark:text-stone-200 truncate">
                      {meta.title}
                    </p>
                    <span className="text-[10px] font-mono text-ink-muted dark:text-stone-500 shrink-0">
                      {timeFormatted}
                    </span>
                  </div>
                  {detailText && (
                    <p className="text-[11px] text-ink-muted dark:text-stone-400 truncate mt-0.5">
                      {detailText}
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
