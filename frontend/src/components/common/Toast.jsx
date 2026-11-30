import React, { createContext, useContext, useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Check, AlertCircle, Info, X } from "lucide-react";

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const addToast = useCallback((message, type = "success", duration = 3500) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, duration);
  }, []);

  const removeToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  return (
    <ToastContext.Provider value={{ addToast }}>
      {children}
      <div className="fixed bottom-20 md:bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm pointer-events-none">
        <AnimatePresence>
          {toasts.map((toast) => (
            <motion.div
              key={toast.id}
              initial={{ opacity: 0, y: 10, scale: 0.97 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 6, scale: 0.97 }}
              transition={{ duration: 0.16, ease: "easeOut" }}
              className="pointer-events-auto flex items-center gap-3 px-4 py-3 rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-card text-xs font-medium text-ink-primary dark:text-stone-100"
            >
              {toast.type === "success" && (
                <span className="w-6 h-6 rounded-full bg-forest-50 dark:bg-forest-900/50 text-forest-700 dark:text-forest-200 flex items-center justify-center shrink-0">
                  <Check className="w-3.5 h-3.5 stroke-[2.4]" />
                </span>
              )}
              {toast.type === "danger" && (
                <span className="w-6 h-6 rounded-full bg-red-50 dark:bg-red-950/60 text-status-danger flex items-center justify-center shrink-0">
                  <AlertCircle className="w-3.5 h-3.5 stroke-[2.2]" />
                </span>
              )}
              {toast.type === "info" && (
                <span className="w-6 h-6 rounded-full bg-ochre-50 dark:bg-ochre-700/30 text-ochre-600 dark:text-ochre-200 flex items-center justify-center shrink-0">
                  <Info className="w-3.5 h-3.5 stroke-[2.2]" />
                </span>
              )}
              <span className="flex-1 leading-snug">{toast.message}</span>
              <button
                onClick={() => removeToast(toast.id)}
                className="text-ink-muted hover:text-ink-primary dark:hover:text-stone-200 p-1 rounded-element hover:bg-stone-100 dark:hover:bg-stone-800 transition-colors"
                aria-label="Dismiss"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error("useToast must be used within a ToastProvider");
  }
  return context;
}
