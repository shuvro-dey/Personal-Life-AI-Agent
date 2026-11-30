import React, { useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X } from "lucide-react";

export function Modal({
  isOpen,
  onClose,
  title,
  description,
  children,
  maxWidth = "max-w-lg",
}) {
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === "Escape" && isOpen) {
        onClose();
      }
    };
    if (isOpen) {
      document.body.style.overflow = "hidden";
      window.addEventListener("keydown", handleKeyDown);
    }
    return () => {
      document.body.style.overflow = "unset";
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen, onClose]);

  return (
    <AnimatePresence>
      {isOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.16, ease: "easeOut" }}
            onClick={onClose}
            className="fixed inset-0 bg-stone-950/35 dark:bg-black/65 backdrop-blur-[2px]"
          />

          <motion.div
            initial={{ opacity: 0, scale: 0.98, y: 6 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.98, y: 6 }}
            transition={{ duration: 0.18, ease: [0.22, 1, 0.36, 1] }}
            className={`relative w-full ${maxWidth} bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card-lg shadow-card-hover z-10 overflow-hidden`}
          >
            <div className="flex items-start justify-between px-5 py-4 border-b border-edge-light dark:border-edge-dark bg-surface-warm dark:bg-stone-900/50">
              <div>
                {title && (
                  <h3 className="text-base font-semibold text-ink-primary dark:text-stone-100 tracking-tight">
                    {title}
                  </h3>
                )}
                {description && (
                  <p className="mt-0.5 text-xs text-ink-secondary dark:text-stone-400">
                    {description}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={onClose}
                className="text-ink-muted hover:text-ink-primary dark:hover:text-stone-200 hover:bg-stone-200/60 dark:hover:bg-stone-800 p-1.5 rounded-element transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-forest-600"
                aria-label="Close"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-5">{children}</div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
