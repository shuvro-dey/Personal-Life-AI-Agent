import React, { useState } from "react";
import {
  CalendarClock,
  Check,
  ArrowRight,
  Plus,
  Repeat,
} from "lucide-react";
import { useI18n } from "../../context/I18nContext";
import { formatTimeAmPm, getDhakaDateString } from "../../utils/dateUtils";

export function UpcomingRemindersCard({
  reminders = [],
  allReminders = [],
  onToggleReminder,
  onNavigateTab,
  onOpenNewReminder,
}) {
  const { formatNumber } = useI18n();
  const [filterMode, setFilterMode] = useState("today"); // "today" | "upcoming" | "overdue"
  const todayKey = getDhakaDateString();

  const upcomingDeadlines = allReminders
    .filter((r) => r.status !== "done" && r.due_date > todayKey)
    .slice(0, 6);

  const overdueItems = allReminders
    .filter((r) => r.status !== "done" && r.due_date < todayKey)
    .slice(0, 6);

  const displayedList =
    filterMode === "today"
      ? reminders
      : filterMode === "upcoming"
      ? upcomingDeadlines
      : overdueItems;

  return (
    <section className="space-y-4">
      {/* Section Header — Directly on canvas with hairline underline */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-edge-light dark:border-edge-dark">
        <div>
          <h3 className="text-base font-semibold text-ink-primary dark:text-stone-100">
            Daily Schedule & Deadlines
          </h3>
          <p className="text-[11px] text-ink-muted dark:text-stone-400">
            Chronological timeline in Asia/Dhaka time
          </p>
        </div>

        <div className="flex items-center gap-1 bg-surface-sidebar dark:bg-surface-dark-sidebar p-1 rounded-element border border-edge-light dark:border-edge-dark">
          <button
            type="button"
            onClick={() => setFilterMode("today")}
            className={`px-2.5 py-1 rounded text-[11px] font-semibold transition-colors ${
              filterMode === "today"
                ? "bg-surface-light dark:bg-surface-dark text-forest-700 dark:text-forest-300 shadow-subtle"
                : "text-ink-secondary hover:text-ink-primary dark:text-stone-400"
            }`}
          >
            Today ({formatNumber(reminders.length)})
          </button>
          <button
            type="button"
            onClick={() => setFilterMode("upcoming")}
            className={`px-2.5 py-1 rounded text-[11px] font-semibold transition-colors ${
              filterMode === "upcoming"
                ? "bg-surface-light dark:bg-surface-dark text-forest-700 dark:text-forest-300 shadow-subtle"
                : "text-ink-secondary hover:text-ink-primary dark:text-stone-400"
            }`}
          >
            Upcoming ({formatNumber(upcomingDeadlines.length)})
          </button>
          {overdueItems.length > 0 && (
            <button
              type="button"
              onClick={() => setFilterMode("overdue")}
              className={`px-2.5 py-1 rounded text-[11px] font-semibold transition-colors ${
                filterMode === "overdue"
                  ? "bg-surface-light dark:bg-surface-dark text-ochre-700 dark:text-ochre-200 shadow-subtle"
                  : "text-ochre-600 dark:text-ochre-300"
              }`}
            >
              Overdue ({formatNumber(overdueItems.length)})
            </button>
          )}
        </div>
      </div>

      {/* Timeline Content */}
      {displayedList.length === 0 ? (
        <div className="py-10 px-6 text-center rounded-card border border-dashed border-edge-strong dark:border-edge-dark bg-surface-warm/60 dark:bg-surface-dark/40 space-y-3">
          <div className="w-10 h-10 rounded-full bg-forest-50 dark:bg-forest-900/40 flex items-center justify-center mx-auto text-forest-700 dark:text-forest-300">
            <CalendarClock className="w-5 h-5 stroke-[1.7]" />
          </div>
          <div>
            <p className="text-sm font-medium text-ink-primary dark:text-stone-200">
              {filterMode === "today"
                ? "Nothing scheduled for today"
                : filterMode === "upcoming"
                ? "No upcoming deadlines"
                : "No overdue items"}
            </p>
            <p className="text-xs text-ink-muted dark:text-stone-400 mt-0.5">
              Add a task or reminder to build out your day.
            </p>
          </div>
          <button
            type="button"
            onClick={() =>
              onOpenNewReminder ? onOpenNewReminder() : onNavigateTab("reminders")
            }
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-element bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-xs font-medium text-forest-700 dark:text-forest-300 hover:border-forest-300 transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add reminder</span>
          </button>
        </div>
      ) : (
        <div className="relative space-y-1">
          {displayedList.map((rem, idx) => {
            const isDone = rem.status === "done";
            const isOverdue = !isDone && rem.due_date < todayKey;
            const formattedTime = formatTimeAmPm(rem.due_time);
            const isLast = idx === displayedList.length - 1;

            return (
              <div
                key={rem.id}
                className="group relative flex items-stretch gap-3 sm:gap-4"
              >
                {/* Time Column */}
                <div className="w-20 sm:w-24 pt-3 text-right shrink-0">
                  <span className="text-xs font-mono font-medium text-ink-secondary dark:text-stone-300">
                    {formattedTime}
                  </span>
                  {filterMode !== "today" && (
                    <p className="text-[10px] font-mono text-ink-muted dark:text-stone-500 mt-0.5">
                      {rem.due_date}
                    </p>
                  )}
                </div>

                {/* Vertical Timeline Rail & Node */}
                <div className="relative flex flex-col items-center pt-4 shrink-0">
                  <span
                    className={`w-2.5 h-2.5 rounded-full border-2 z-10 transition-colors ${
                      isDone
                        ? "bg-status-success border-status-success"
                        : isOverdue
                        ? "bg-ochre-600 border-ochre-600"
                        : "bg-surface-light dark:bg-surface-dark border-forest-700 dark:border-forest-400"
                    }`}
                  />
                  {!isLast && (
                    <span className="w-px flex-1 bg-edge-light dark:bg-edge-dark mt-1" />
                  )}
                </div>

                {/* Schedule Item Row */}
                <div
                  className={`flex-1 mb-2.5 p-3.5 rounded-card-sm border transition-all flex items-center justify-between gap-3 ${
                    isDone
                      ? "bg-surface-warm/60 dark:bg-surface-dark/40 border-edge-light/70 dark:border-edge-dark/60 opacity-65"
                      : "bg-surface-light dark:bg-surface-dark border-edge-light dark:border-edge-dark hover:border-edge-strong dark:hover:border-stone-600 shadow-subtle"
                  }`}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <button
                      type="button"
                      onClick={() => onToggleReminder(rem.id)}
                      className={`w-4.5 h-4.5 w-[18px] h-[18px] rounded-[5px] border flex items-center justify-center shrink-0 transition-colors cursor-pointer ${
                        isDone
                          ? "bg-status-success border-status-success text-white"
                          : "border-edge-strong dark:border-stone-600 hover:border-forest-700 bg-surface-light dark:bg-stone-800"
                      }`}
                      aria-label={isDone ? "Mark pending" : "Mark done"}
                    >
                      {isDone && <Check className="w-3 h-3 stroke-[2.5]" />}
                    </button>

                    <div className="min-w-0">
                      <p
                        className={`text-xs sm:text-sm font-medium text-ink-primary dark:text-stone-100 truncate ${
                          isDone ? "line-through text-ink-muted dark:text-stone-500" : ""
                        }`}
                      >
                        {rem.title}
                      </p>
                      <div className="flex items-center gap-2 mt-0.5">
                        <span
                          className={`text-[10px] font-semibold ${
                            isDone
                              ? "text-status-success"
                              : isOverdue
                              ? "text-ochre-600 dark:text-ochre-200"
                              : "text-forest-700 dark:text-forest-300"
                          }`}
                        >
                          {isDone ? "Completed" : isOverdue ? "Overdue" : "Scheduled"}
                        </span>
                        {rem.repeat && rem.repeat !== "none" && (
                          <span className="inline-flex items-center gap-1 text-[10px] text-ink-muted capitalize">
                            <Repeat className="w-2.5 h-2.5" />
                            <span>{rem.repeat}</span>
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Subtle Footer */}
      <div className="pt-2 flex items-center justify-end">
        <button
          type="button"
          onClick={() => onNavigateTab("reminders")}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-forest-700 dark:text-forest-300 hover:underline"
        >
          <span>Open full schedule</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </section>
  );
}
