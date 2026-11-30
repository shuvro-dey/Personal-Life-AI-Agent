import React from "react";
import { RefreshCw, Compass } from "lucide-react";
import { Button } from "../common/Button";
import { useI18n } from "../../context/I18nContext";

export function ExplanationView({ explanation, onGenerate, loading = false }) {
  const { t } = useI18n();

  if (!explanation) {
    return (
      <div className="p-8 text-center bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card shadow-subtle">
        <div className="w-10 h-10 rounded-full bg-forest-50 dark:bg-forest-900/40 text-forest-700 dark:text-forest-300 flex items-center justify-center mx-auto mb-3">
          <Compass className="w-5 h-5" />
        </div>
        <h4 className="text-sm font-semibold text-ink-primary dark:text-stone-200">
          No simple explanation generated yet
        </h4>
        <p className="text-xs text-ink-secondary dark:text-stone-400 mt-1 max-w-sm mx-auto">
          Get a plain-language explanation of difficult concepts with grounded analogies.
        </p>
        <div className="mt-4">
          <Button
            variant="primary"
            size="sm"
            onClick={onGenerate}
            loading={loading}
            loadingText={t("common.working")}
          >
            {t("study.generateExplanation")}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card p-5 sm:p-6 space-y-4 shadow-subtle">
      <div className="flex items-center justify-between pb-3 border-b border-edge-light dark:border-edge-dark">
        <h4 className="text-xs font-semibold text-forest-700 dark:text-forest-300 uppercase tracking-wider">
          {t("study.tabExplanation")}
        </h4>
        <button
          type="button"
          onClick={onGenerate}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-ink-secondary dark:text-stone-300 hover:text-ink-primary rounded-element border border-edge-light dark:border-edge-dark hover:bg-surface-warm dark:hover:bg-stone-800 transition-colors disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          <span>Regenerate</span>
        </button>
      </div>

      <div className="text-xs sm:text-sm text-ink-primary dark:text-stone-200 leading-relaxed whitespace-pre-line space-y-2">
        {explanation}
      </div>
    </div>
  );
}
