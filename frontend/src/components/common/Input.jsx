import React, { forwardRef } from "react";

export const Input = forwardRef(function Input(
  {
    label,
    error,
    helperText,
    type = "text",
    className = "",
    id,
    ...props
  },
  ref
) {
  const inputId = id || (label ? label.toLowerCase().replace(/\s+/g, "-") : undefined);

  return (
    <div className="w-full">
      {label && (
        <label
          htmlFor={inputId}
          className="block text-xs font-medium text-ink-secondary dark:text-stone-300 mb-1.5"
        >
          {label}
        </label>
      )}
      <input
        ref={ref}
        id={inputId}
        type={type}
        className={`w-full h-10 px-3.5 text-sm bg-surface-light dark:bg-stone-900/70 border rounded-element transition-colors placeholder:text-stone-400 dark:placeholder:text-stone-500 text-ink-primary dark:text-stone-100 focus:outline-none focus:ring-2 focus:ring-forest-600/20 focus:border-forest-600 disabled:opacity-50 disabled:bg-stone-100 dark:disabled:bg-stone-800 ${
          error
            ? "border-status-danger focus:ring-red-600/20 focus:border-status-danger"
            : "border-edge-light dark:border-edge-dark hover:border-edge-strong dark:hover:border-stone-600"
        } ${className}`}
        {...props}
      />
      {error && (
        <p className="mt-1.5 text-xs text-status-danger font-medium">{error}</p>
      )}
      {!error && helperText && (
        <p className="mt-1.5 text-xs text-ink-muted dark:text-stone-400">{helperText}</p>
      )}
    </div>
  );
});
