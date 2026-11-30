import React from "react";
import { motion } from "framer-motion";
import {
  BarChart3,
  ArrowRight,
  CalendarClock,
  ShoppingBag,
  BookOpen,
  CheckCircle2,
  Compass,
} from "lucide-react";
import { getDhakaDateString } from "../../utils/dateUtils";
import { useI18n } from "../../context/I18nContext";

function buildLast7Days(allReminders, shoppingLists, studySessions, activities) {
  const days = [];
  const now = new Date();

  for (let i = 6; i >= 0; i--) {
    const d = new Date(now.getTime() - i * 86400000);
    const dateKey = getDhakaDateString(d);
    const shortLabel = new Intl.DateTimeFormat("en-US", {
      timeZone: "Asia/Dhaka",
      weekday: "short",
    }).format(d);

    const reminderDueCount = allReminders.filter((r) => r.due_date === dateKey).length;
    const studyCount = studySessions.filter(
      (s) => s.created_at && getDhakaDateString(new Date(s.created_at)) === dateKey
    ).length;
    const shoppingCount = shoppingLists.filter(
      (l) => l.updated_at && getDhakaDateString(new Date(l.updated_at)) === dateKey
    ).length;
    const auditCount = activities.filter(
      (a) => a.created_at && getDhakaDateString(new Date(a.created_at)) === dateKey
    ).length;

    const total = Math.max(reminderDueCount + studyCount + shoppingCount, auditCount);

    days.push({
      dateKey,
      shortLabel,
      total,
      isToday: i === 0,
    });
  }

  return days;
}

function buildRealRecommendations({
  allReminders,
  shoppingLists,
  studySessions,
  todayKey,
}) {
  const recs = [];

  const overdue = allReminders.filter(
    (r) => r.status !== "done" && r.due_date < todayKey
  );
  if (overdue.length > 0) {
    recs.push({
      id: "overdue-reminders",
      icon: CalendarClock,
      tag: "Needs attention",
      tagStyle: "text-ochre-700 dark:text-ochre-200",
      title: `${overdue.length} overdue deadline${overdue.length > 1 ? "s" : ""}`,
      description: `Earliest pending: "${overdue[0].title}" (${overdue[0].due_date})`,
      actionLabel: "Reschedule or complete",
      tab: "reminders",
    });
  }

  const todayPending = allReminders.filter(
    (r) => r.status !== "done" && r.due_date === todayKey
  );
  if (todayPending.length > 0) {
    recs.push({
      id: "today-focus",
      icon: CheckCircle2,
      tag: "Today's focus",
      tagStyle: "text-forest-700 dark:text-forest-300",
      title: `Start with "${todayPending[0].title}"`,
      description: `${todayPending.length} reminder${todayPending.length > 1 ? "s" : ""} scheduled for today`,
      actionLabel: "View schedule",
      tab: "reminders",
    });
  }

  const pendingStudy = studySessions.find(
    (s) => !s.has_summary || s.question_count === 0
  );
  if (pendingStudy) {
    recs.push({
      id: "study-next",
      icon: BookOpen,
      tag: "Study assistant",
      tagStyle: "text-forest-700 dark:text-forest-300",
      title: `Continue "${pendingStudy.title}"`,
      description: !pendingStudy.has_summary
        ? "Generate a concise summary from your uploaded notes."
        : "Create practice quiz questions to check understanding.",
      actionLabel: "Open session",
      tab: "study",
    });
  }

  const uncheckedList = shoppingLists.find(
    (l) => l.item_count > l.checked_count
  );
  if (uncheckedList) {
    const remaining = uncheckedList.item_count - uncheckedList.checked_count;
    recs.push({
      id: "shopping-next",
      icon: ShoppingBag,
      tag: "Shopping",
      tagStyle: "text-forest-700 dark:text-forest-300",
      title: `${remaining} unchecked item${remaining > 1 ? "s" : ""} in "${uncheckedList.title}"`,
      description: `Estimated total: ${uncheckedList.total_cost} BDT`,
      actionLabel: "Open list",
      tab: "shopping",
    });
  }

  if (recs.length === 0) {
    recs.push({
      id: "all-clear",
      icon: Compass,
      tag: "Daily brief",
      tagStyle: "text-forest-700 dark:text-forest-300",
      title: "Everything is caught up",
      description: "Use the AI Companion to plan tomorrow's priorities, groceries, or study goals.",
      actionLabel: "Plan ahead",
      tab: "reminders",
    });
  }

  return recs.slice(0, 3);
}

export function WeeklyActivityCard({
  allReminders = [],
  shoppingLists = [],
  studySessions = [],
  activities = [],
  onNavigateTab,
}) {
  const { formatNumber } = useI18n();
  const todayKey = getDhakaDateString();

  const days = buildLast7Days(allReminders, shoppingLists, studySessions, activities);
  const maxTotal = Math.max(...days.map((d) => d.total), 1);

  const totalItemsInLists = shoppingLists.reduce((acc, l) => acc + (l.item_count || 0), 0);
  const totalCheckedInLists = shoppingLists.reduce((acc, l) => acc + (l.checked_count || 0), 0);
  const shoppingRate =
    totalItemsInLists > 0 ? Math.round((totalCheckedInLists / totalItemsInLists) * 100) : 0;

  const doneReminders = allReminders.filter((r) => r.status === "done").length;
  const taskRate =
    allReminders.length > 0 ? Math.round((doneReminders / allReminders.length) * 100) : 0;

  const readyStudy = studySessions.filter((s) => s.has_summary || s.question_count > 0).length;
  const studyRate =
    studySessions.length > 0 ? Math.round((readyStudy / studySessions.length) * 100) : 0;

  const recommendations = buildRealRecommendations({
    allReminders,
    shoppingLists,
    studySessions,
    todayKey,
  });

  return (
    <div className="space-y-6">
      {/* 1. AI Recommendations — Editorial Briefing Strip (Not an Alert Box) */}
      <section className="rounded-r-card rounded-l-sm bg-forest-50/65 dark:bg-forest-900/20 border border-forest-100 dark:border-forest-800/40 border-l-[3px] border-l-forest-700 p-5 space-y-3.5">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
              Assistant Briefing
            </h3>
            <p className="text-[11px] text-ink-secondary dark:text-stone-400">
              Actionable recommendations from your live workspace
            </p>
          </div>
          <span className="text-[10px] font-semibold uppercase tracking-[0.12em] text-forest-700 dark:text-forest-300">
            Insights
          </span>
        </div>

        <div className="divide-y divide-forest-200/60 dark:divide-forest-800/40">
          {recommendations.map((rec) => {
            const RecIcon = rec.icon;
            return (
              <div
                key={rec.id}
                onClick={() => onNavigateTab(rec.tab)}
                className="group py-3 first:pt-1 last:pb-0 flex items-start gap-3 cursor-pointer"
              >
                <div className="mt-0.5 text-forest-700 dark:text-forest-300 shrink-0">
                  <RecIcon className="w-4 h-4 stroke-[1.9]" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className={`text-[10px] font-semibold uppercase tracking-wider ${rec.tagStyle}`}>
                      {rec.tag}
                    </span>
                    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-forest-700 dark:text-forest-300 opacity-80 group-hover:opacity-100 group-hover:translate-x-0.5 transition-all">
                      <span>{rec.actionLabel}</span>
                      <ArrowRight className="w-3 h-3" />
                    </span>
                  </div>
                  <p className="text-xs sm:text-sm font-semibold text-ink-primary dark:text-stone-100 mt-0.5 truncate">
                    {rec.title}
                  </p>
                  <p className="text-[11px] text-ink-secondary dark:text-stone-400 mt-0.5 line-clamp-2">
                    {rec.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* 2. Productivity Analytics & Weekly Activity Chart */}
      <section className="rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark p-5 shadow-subtle space-y-5">
        <div className="flex items-center justify-between pb-3 border-b border-edge-light dark:border-edge-dark">
          <div className="flex items-center gap-2.5">
            <BarChart3 className="w-4 h-4 text-forest-700 dark:text-forest-300 stroke-[1.9]" />
            <div>
              <h3 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
                Productivity Analytics
              </h3>
              <p className="text-[11px] text-ink-muted dark:text-stone-400">
                7-day activity cadence (Asia/Dhaka)
              </p>
            </div>
          </div>

          <span className="text-[11px] font-mono text-ink-secondary dark:text-stone-300">
            {formatNumber(days.reduce((acc, d) => acc + d.total, 0))} events
          </span>
        </div>

        {/* Animated 7-Day Chart */}
        <div className="grid grid-cols-7 gap-2 items-end h-32 pt-2">
          {days.map((day, idx) => {
            const heightPct =
              day.total > 0 ? Math.max(18, Math.round((day.total / maxTotal) * 100)) : 8;
            return (
              <div
                key={day.dateKey}
                className="flex flex-col items-center gap-1.5 h-full justify-end group"
              >
                <span className="text-[10px] font-mono text-ink-muted dark:text-stone-400 tabular-nums">
                  {formatNumber(day.total)}
                </span>
                <div className="w-full max-w-[28px] h-20 bg-page-light dark:bg-stone-800/80 rounded-md flex items-end overflow-hidden p-0.5">
                  <motion.div
                    initial={{ height: 0 }}
                    animate={{ height: `${heightPct}%` }}
                    transition={{
                      duration: 0.45,
                      delay: idx * 0.04,
                      ease: [0.22, 1, 0.36, 1],
                    }}
                    className={`w-full rounded-[4px] ${
                      day.total === 0
                        ? "bg-edge-strong/60 dark:bg-stone-700"
                        : day.isToday
                        ? "bg-forest-700 dark:bg-forest-500"
                        : "bg-forest-400/80 dark:bg-forest-700/80 group-hover:bg-forest-700 transition-colors"
                    }`}
                    title={`${day.dateKey}: ${day.total} activity item(s)`}
                  />
                </div>
                <span
                  className={`text-[11px] ${
                    day.isToday
                      ? "font-bold text-forest-700 dark:text-forest-300"
                      : "font-medium text-ink-muted dark:text-stone-400"
                  }`}
                >
                  {day.shortLabel}
                </span>
              </div>
            );
          })}
        </div>

        {/* Completion Overview Progress Rows */}
        <div className="space-y-3 pt-3 border-t border-edge-light dark:border-edge-dark">
          <div className="space-y-1">
            <div className="flex items-center justify-between text-[11px]">
              <span className="font-medium text-ink-secondary dark:text-stone-300">
                Task completion
              </span>
              <span className="font-mono font-semibold text-ink-primary dark:text-stone-100">
                {formatNumber(taskRate)}%
              </span>
            </div>
            <div className="h-1.5 rounded-full bg-page-light dark:bg-stone-800 overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${taskRate}%` }}
                transition={{ duration: 0.5, ease: "easeOut" }}
                className="h-full rounded-full bg-forest-700 dark:bg-forest-500"
              />
            </div>
          </div>

          <div className="space-y-1">
            <div className="flex items-center justify-between text-[11px]">
              <span className="font-medium text-ink-secondary dark:text-stone-300">
                Shopping checklist
              </span>
              <span className="font-mono font-semibold text-ink-primary dark:text-stone-100">
                {formatNumber(shoppingRate)}%
              </span>
            </div>
            <div className="h-1.5 rounded-full bg-page-light dark:bg-stone-800 overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${shoppingRate}%` }}
                transition={{ duration: 0.5, delay: 0.08, ease: "easeOut" }}
                className="h-full rounded-full bg-forest-500"
              />
            </div>
          </div>

          <div className="space-y-1">
            <div className="flex items-center justify-between text-[11px]">
              <span className="font-medium text-ink-secondary dark:text-stone-300">
                Study preparation
              </span>
              <span className="font-mono font-semibold text-ink-primary dark:text-stone-100">
                {formatNumber(studyRate)}%
              </span>
            </div>
            <div className="h-1.5 rounded-full bg-page-light dark:bg-stone-800 overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${studyRate}%` }}
                transition={{ duration: 0.5, delay: 0.16, ease: "easeOut" }}
                className="h-full rounded-full bg-ochre-500"
              />
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
