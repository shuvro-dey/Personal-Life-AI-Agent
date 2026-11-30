import React from "react";
import { Check, Clock, Calendar, Repeat, Trash2, Edit2 } from "lucide-react";
import { useI18n } from "../../context/I18nContext";
import { formatTimeAmPm } from "../../utils/dateUtils";

export function ReminderCard({
  reminder,
  onToggle,
  onEdit,
  onDelete,
}) {
  const { formatNumber } = useI18n();
  const isCompleted = reminder.status === "done";

  return (
    <div
      className={`group flex items-start justify-between p-4 rounded-card border transition-all duration-150 ${
        isCompleted
          ? "bg-surface-warm/70 dark:bg-surface-dark/40 border-edge-light/70 dark:border-edge-dark/60 text-ink-muted dark:text-stone-500"
          : "bg-surface-light dark:bg-surface-dark border-edge-light dark:border-edge-dark hover:border-edge-strong dark:hover:border-stone-600 text-ink-primary dark:text-stone-100 shadow-subtle"
      }`}
    >
      <div className="flex items-start gap-3.5 min-w-0">
        <button
          type="button"
          onClick={() => onToggle(reminder.id)}
          className={`mt-0.5 w-[18px] h-[18px] rounded-[5px] flex items-center justify-center border transition-colors shrink-0 cursor-pointer ${
            isCompleted
              ? "bg-status-success border-status-success text-white"
              : "border-edge-strong dark:border-stone-600 hover:border-forest-700 bg-surface-light dark:bg-stone-800"
          }`}
          aria-label={isCompleted ? "Mark incomplete" : "Mark complete"}
        >
          {isCompleted && <Check className="w-3 h-3 stroke-[2.5]" />}
        </button>

        <div className="min-w-0">
          <p
            className={`text-sm font-medium ${
              isCompleted ? "line-through text-ink-muted dark:text-stone-500" : ""
            }`}
          >
            {reminder.title}
          </p>

          <div className="flex flex-wrap items-center gap-2.5 mt-2 text-xs text-ink-secondary dark:text-stone-400">
            <span className="inline-flex items-center gap-1.5 font-mono text-[11px] px-2 py-0.5 rounded bg-surface-warm dark:bg-stone-800/80 border border-edge-light dark:border-edge-dark text-ink-secondary dark:text-stone-300">
              <Calendar className="w-3 h-3 text-forest-700 dark:text-forest-300" />
              {formatNumber(reminder.due_date)}
            </span>

            <span className="inline-flex items-center gap-1.5 font-mono text-[11px] px-2 py-0.5 rounded bg-forest-50/70 dark:bg-forest-900/30 text-forest-800 dark:text-forest-200">
              <Clock className="w-3 h-3 text-forest-700 dark:text-forest-300" />
              {formatTimeAmPm(reminder.due_time)}
            </span>

            {reminder.repeat !== "none" && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] bg-ochre-50 dark:bg-ochre-700/20 text-ochre-700 dark:text-ochre-200 font-semibold border border-ochre-200/70 dark:border-ochre-700/40">
                <Repeat className="w-3 h-3" />
                <span className="capitalize">{reminder.repeat}</span>
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="flex items-center gap-1 opacity-80 group-hover:opacity-100 transition-opacity ml-3 shrink-0">
        {onEdit && (
          <button
            type="button"
            onClick={() => onEdit(reminder)}
            className="p-1.5 text-ink-muted hover:text-forest-700 dark:hover:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900/30 rounded-element transition-colors"
            aria-label="Edit reminder"
          >
            <Edit2 className="w-4 h-4" />
          </button>
        )}
        <button
          type="button"
          onClick={() => onDelete(reminder.id, reminder.title)}
          className="p-1.5 text-ink-muted hover:text-status-danger hover:bg-red-50 dark:hover:bg-red-950/30 rounded-element transition-colors"
          aria-label="Delete reminder"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
