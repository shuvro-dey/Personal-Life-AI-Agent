import React from "react";
import {
  ShoppingBag,
  BookOpen,
  ArrowRight,
  Plus,
  FileText,
} from "lucide-react";
import { useI18n } from "../../context/I18nContext";

export function ActiveModulesGrid({
  shoppingLists = [],
  studySessions = [],
  onNavigateTab,
}) {
  const { t, formatNumber } = useI18n();

  return (
    <section className="pt-6 border-t border-edge-light dark:border-edge-dark grid grid-cols-1 md:grid-cols-2 gap-8 md:gap-10">
      {/* 1. Shopping Lists Ledger */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <ShoppingBag className="w-4 h-4 text-forest-700 dark:text-forest-300 stroke-[1.9]" />
            <div>
              <h3 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
                Active Shopping Lists
              </h3>
              <p className="text-[11px] text-ink-muted dark:text-stone-400">
                Groceries & supply budgets
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onNavigateTab("shopping")}
            className="text-xs font-semibold text-forest-700 dark:text-forest-300 hover:underline inline-flex items-center gap-1"
          >
            <span>Open</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {shoppingLists.length === 0 ? (
          <div className="py-6 px-4 text-center rounded-card border border-dashed border-edge-strong dark:border-edge-dark bg-surface-warm/50 dark:bg-surface-dark/40 space-y-2">
            <p className="text-xs text-ink-secondary dark:text-stone-400">
              No active shopping lists yet.
            </p>
            <button
              type="button"
              onClick={() => onNavigateTab("shopping")}
              className="inline-flex items-center gap-1 text-xs font-semibold text-forest-700 dark:text-forest-300 hover:underline"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Create a list</span>
            </button>
          </div>
        ) : (
          <div className="space-y-2">
            {shoppingLists.slice(0, 3).map((list) => {
              const progress =
                list.item_count > 0
                  ? Math.round((list.checked_count / list.item_count) * 100)
                  : 0;
              return (
                <div
                  key={list.id}
                  onClick={() => onNavigateTab("shopping")}
                  className="p-3.5 rounded-card-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark hover:border-edge-strong dark:hover:border-stone-600 cursor-pointer transition-colors space-y-2 shadow-subtle"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-xs sm:text-sm font-medium text-ink-primary dark:text-stone-100 truncate">
                        {list.title}
                      </p>
                      <p className="text-[11px] text-ink-muted dark:text-stone-400">
                        {formatNumber(list.checked_count)}/{formatNumber(list.item_count)} checked
                      </p>
                    </div>

                    <span className="text-xs font-semibold text-ink-primary dark:text-stone-100 font-mono shrink-0">
                      {formatNumber(list.total_cost)} {t("common.bdt")}
                    </span>
                  </div>

                  <div className="h-1 rounded-full bg-page-light dark:bg-stone-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-forest-700 dark:bg-forest-500 transition-all duration-300"
                      style={{ width: `${progress}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* 2. Study Sessions Ledger */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <BookOpen className="w-4 h-4 text-ochre-600 dark:text-ochre-200 stroke-[1.9]" />
            <div>
              <h3 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
                Recent Study Sessions
              </h3>
              <p className="text-[11px] text-ink-muted dark:text-stone-400">
                Documents, summaries & quizzes
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onNavigateTab("study")}
            className="text-xs font-semibold text-forest-700 dark:text-forest-300 hover:underline inline-flex items-center gap-1"
          >
            <span>Open</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {studySessions.length === 0 ? (
          <div className="py-6 px-4 text-center rounded-card border border-dashed border-edge-strong dark:border-edge-dark bg-surface-warm/50 dark:bg-surface-dark/40 space-y-2">
            <p className="text-xs text-ink-secondary dark:text-stone-400">
              No study sessions recorded yet.
            </p>
            <button
              type="button"
              onClick={() => onNavigateTab("study")}
              className="inline-flex items-center gap-1 text-xs font-semibold text-forest-700 dark:text-forest-300 hover:underline"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Start a session</span>
            </button>
          </div>
        ) : (
          <div className="space-y-2">
            {studySessions.slice(0, 3).map((sess) => (
              <div
                key={sess.id}
                onClick={() => onNavigateTab("study")}
                className="p-3.5 rounded-card-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark hover:border-edge-strong dark:hover:border-stone-600 flex items-center justify-between gap-3 cursor-pointer transition-colors shadow-subtle"
              >
                <div className="min-w-0">
                  <p className="text-xs sm:text-sm font-medium text-ink-primary dark:text-stone-100 truncate">
                    {sess.title}
                  </p>
                  <div className="flex flex-wrap items-center gap-2 mt-1 text-[11px] text-ink-muted dark:text-stone-400">
                    <span className="inline-flex items-center gap-1 capitalize">
                      <FileText className="w-3 h-3 text-ochre-600 dark:text-ochre-200" />
                      <span>{sess.document_type}</span>
                    </span>
                    {sess.has_summary && (
                      <span className="px-1.5 py-0.5 rounded bg-forest-50 dark:bg-forest-900/40 text-forest-800 dark:text-forest-200 text-[10px] font-medium">
                        Summary
                      </span>
                    )}
                    {sess.question_count > 0 && (
                      <span className="px-1.5 py-0.5 rounded bg-ochre-50 dark:bg-ochre-700/20 text-ochre-700 dark:text-ochre-200 text-[10px] font-medium">
                        {formatNumber(sess.question_count)} Qs
                      </span>
                    )}
                  </div>
                </div>

                <span className="text-[10px] font-mono px-2 py-0.5 rounded-element uppercase font-semibold bg-surface-warm dark:bg-stone-800 border border-edge-light dark:border-edge-dark text-ink-secondary dark:text-stone-300 shrink-0">
                  {sess.language}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
