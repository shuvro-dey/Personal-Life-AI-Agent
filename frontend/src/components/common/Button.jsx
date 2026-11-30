import React from "react";
import { Loader2 } from "lucide-react";

export function Button({
  children,
  variant = "primary",
  size = "md",
  loading = false,
  loadingText,
  disabled = false,
  className = "",
  type = "button",
  onClick,
  ...props
}) {
  const baseStyles =
    "inline-flex items-center justify-center font-medium transition-all duration-150 rounded-element focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-forest-600/40 disabled:opacity-50 disabled:cursor-not-allowed select-none active:scale-[0.985]";

  const sizeStyles = {
    sm: "text-xs px-3 py-1.5 h-8 gap-1.5",
    md: "text-xs sm:text-sm px-3.5 py-2 h-9 gap-2",
    lg: "text-sm px-5 py-2.5 h-11 gap-2",
  };

  const variantStyles = {
    primary:
      "bg-forest-700 hover:bg-forest-800 active:bg-forest-900 text-white shadow-subtle border border-transparent",
    secondary:
      "bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-primary dark:text-stone-200 hover:bg-surface-warm dark:hover:bg-stone-800 hover:border-edge-strong dark:hover:border-stone-600 shadow-subtle",
    ghost:
      "bg-transparent hover:bg-stone-200/60 dark:hover:bg-stone-800/70 text-ink-secondary dark:text-stone-300 hover:text-ink-primary dark:hover:text-stone-100",
    danger:
      "bg-status-danger hover:bg-red-800 active:bg-red-900 text-white border border-transparent shadow-subtle",
  };

  return (
    <button
      type={type}
      disabled={disabled || loading}
      onClick={onClick}
      className={`${baseStyles} ${sizeStyles[size]} ${variantStyles[variant]} ${className}`}
      {...props}
    >
      {loading ? (
        <>
          <Loader2 className="w-3.5 h-3.5 animate-spin shrink-0" />
          <span>{loadingText || "Working on it"}</span>
        </>
      ) : (
        children
      )}
    </button>
  );
}
