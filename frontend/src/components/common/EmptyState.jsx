import React from "react";
import { Button } from "./Button";

export function EmptyState({
  icon: Icon,
  title,
  description,
  actionLabel,
  onAction,
}) {
  return (
    <div className="flex flex-col items-center justify-center py-10 px-6 text-center rounded-card border border-dashed border-edge-strong dark:border-edge-dark bg-surface-warm/70 dark:bg-surface-dark/40 my-2">
      {Icon && (
        <div className="w-11 h-11 rounded-full bg-forest-50 dark:bg-forest-900/40 border border-forest-100 dark:border-forest-800/40 flex items-center justify-center text-forest-700 dark:text-forest-200 mb-3">
          <Icon className="w-5 h-5 stroke-[1.7]" />
        </div>
      )}
      <h4 className="text-sm font-semibold text-ink-primary dark:text-stone-200">
        {title}
      </h4>
      {description && (
        <p className="mt-1 text-xs text-ink-secondary dark:text-stone-400 max-w-sm leading-relaxed">
          {description}
        </p>
      )}
      {actionLabel && onAction && (
        <div className="mt-4">
          <Button variant="secondary" size="sm" onClick={onAction}>
            {actionLabel}
          </Button>
        </div>
      )}
    </div>
  );
}
