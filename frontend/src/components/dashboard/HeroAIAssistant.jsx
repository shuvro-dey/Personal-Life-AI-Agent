import React, { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Send,
  CalendarPlus,
  ShoppingBag,
  BookOpen,
  ArrowRight,
  HelpCircle,
  Compass,
  RotateCcw,
} from "lucide-react";
import { Button } from "../common/Button";

export function HeroAIAssistant({
  onExecuteCommand,
  loading = false,
  feedback = null,
  onNavigateTab,
  inputRef: externalInputRef,
}) {
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState([]);
  const internalInputRef = useRef(null);
  const inputRef = externalInputRef || internalInputRef;
  const messagesEndRef = useRef(null);
  const lastFeedbackRef = useRef(null);

  useEffect(() => {
    if (feedback && feedback !== lastFeedbackRef.current) {
      lastFeedbackRef.current = feedback;
      setMessages((prev) => [
        ...prev,
        {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          feedback,
        },
      ]);
    }
  }, [feedback]);

  useEffect(() => {
    if (messages.length > 0) {
      messagesEndRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [messages, loading]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!query.trim() || loading) return;
    const trimmed = query.trim();
    setMessages((prev) => [
      ...prev,
      {
        id: `user-${Date.now()}`,
        role: "user",
        text: trimmed,
      },
    ]);
    onExecuteCommand(trimmed);
    setQuery("");
  };

  const handleQuickAction = (template) => {
    setQuery(template);
    if (inputRef.current) {
      inputRef.current.focus();
    }
  };

  const quickActions = [
    {
      id: "remind",
      label: "Schedule a reminder",
      icon: CalendarPlus,
      template: "Remind me tomorrow at 9 AM to review notes",
    },
    {
      id: "shopping",
      label: "Extract groceries",
      icon: ShoppingBag,
      template: "Buy 2 kg rice, 1 liter milk, 6 eggs, and salt",
    },
    {
      id: "study",
      label: "Start study session",
      icon: BookOpen,
      template: "Study session for Operating Systems virtual memory",
    },
  ];

  const getIntentMeta = (intent) => {
    switch (intent) {
      case "reminder":
        return {
          pill: "bg-forest-50 dark:bg-forest-900/40 text-forest-800 dark:text-forest-200 border-forest-200 dark:border-forest-800/50",
          icon: CalendarPlus,
          label: "Reminder",
        };
      case "shopping":
        return {
          pill: "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800/40",
          icon: ShoppingBag,
          label: "Shopping",
        };
      case "study":
        return {
          pill: "bg-ochre-50 dark:bg-ochre-700/20 text-ochre-700 dark:text-ochre-200 border-ochre-200 dark:border-ochre-700/40",
          icon: BookOpen,
          label: "Study",
        };
      default:
        return {
          pill: "bg-stone-100 dark:bg-stone-800 text-ink-secondary dark:text-stone-300 border-edge-light dark:border-edge-dark",
          icon: HelpCircle,
          label: intent || "Guidance",
        };
    }
  };

  return (
    <section className="rounded-card-lg bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-card overflow-hidden">
      {/* Calm Companion Header */}
      <div className="px-5 py-4 sm:px-6 border-b border-edge-light dark:border-edge-dark bg-surface-warm dark:bg-stone-900/50 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-element bg-forest-700 text-white flex items-center justify-center shrink-0">
            <Compass className="w-4 h-4 stroke-[2]" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
              AI Life Companion
            </h2>
            <p className="text-[11px] text-ink-secondary dark:text-stone-400">
              Natural language routing for reminders, grocery parsing, and study planning
            </p>
          </div>
        </div>

        {messages.length > 0 && (
          <button
            type="button"
            onClick={() => setMessages([])}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-element text-[11px] font-medium text-ink-secondary hover:text-ink-primary dark:text-stone-400 dark:hover:text-stone-200 hover:bg-stone-200/60 dark:hover:bg-stone-800 transition-colors"
          >
            <RotateCcw className="w-3 h-3" />
            <span>Reset</span>
          </button>
        )}
      </div>

      <div className="p-5 sm:p-6 space-y-5">
        {/* Conversation Area */}
        <AnimatePresence initial={false}>
          {(messages.length > 0 || loading) && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2 }}
              className="rounded-card bg-page-light/70 dark:bg-stone-900/50 border border-edge-light dark:border-edge-dark p-4 max-h-80 overflow-y-auto space-y-3.5"
            >
              {messages.map((msg) => {
                if (msg.role === "user") {
                  return (
                    <motion.div
                      key={msg.id}
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.16 }}
                      className="flex justify-end"
                    >
                      <div className="max-w-[82%] px-4 py-2.5 rounded-2xl rounded-br-sm bg-forest-700 text-white text-xs sm:text-sm leading-relaxed shadow-subtle">
                        {msg.text}
                      </div>
                    </motion.div>
                  );
                }

                const fb = msg.feedback;
                const meta = getIntentMeta(fb.intent);
                const IntentIcon = meta.icon;

                return (
                  <motion.div
                    key={msg.id}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.18 }}
                    className="flex items-start gap-3"
                  >
                    <div className="w-7 h-7 rounded-full bg-forest-50 dark:bg-forest-900/50 border border-forest-200 dark:border-forest-800 text-forest-700 dark:text-forest-300 flex items-center justify-center shrink-0 mt-0.5">
                      <Compass className="w-3.5 h-3.5" />
                    </div>

                    <div className="max-w-[88%] flex-1 sm:flex-initial p-4 rounded-2xl rounded-tl-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-subtle space-y-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span
                          className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${meta.pill}`}
                        >
                          <IntentIcon className="w-3 h-3" />
                          <span>{meta.label}</span>
                        </span>

                        {fb.action_url && onNavigateTab && (
                          <button
                            type="button"
                            onClick={() => {
                              const tab = fb.action_url.replace("/", "");
                              onNavigateTab(tab);
                            }}
                            className="inline-flex items-center gap-1 text-xs font-semibold text-forest-700 dark:text-forest-300 hover:underline"
                          >
                            <span>Open {fb.intent}</span>
                            <ArrowRight className="w-3 h-3" />
                          </button>
                        )}
                      </div>

                      <p className="text-xs sm:text-sm leading-relaxed text-ink-primary dark:text-stone-200">
                        {fb.message}
                      </p>

                      {fb.payload?.items && fb.payload.items.length > 0 && (
                        <div className="pt-2 border-t border-edge-light dark:border-edge-dark space-y-1.5">
                          <p className="text-[10px] font-semibold text-ink-muted uppercase tracking-wider">
                            Parsed Items ({fb.payload.items.length})
                          </p>
                          <div className="flex flex-wrap gap-1.5">
                            {fb.payload.items.map((item, idx) => (
                              <span
                                key={idx}
                                className="px-2.5 py-1 rounded-element bg-surface-warm dark:bg-stone-800 border border-edge-light dark:border-edge-dark text-[11px] font-medium text-ink-primary dark:text-stone-200"
                              >
                                {item.name} · {item.quantity} {item.unit}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </motion.div>
                );
              })}

              {loading && (
                <div className="flex items-start gap-3">
                  <div className="w-7 h-7 rounded-full bg-forest-50 dark:bg-forest-900/50 border border-forest-200 dark:border-forest-800 text-forest-700 dark:text-forest-300 flex items-center justify-center shrink-0">
                    <Compass className="w-3.5 h-3.5 animate-pulse" />
                  </div>
                  <div className="px-4 py-3 rounded-2xl rounded-tl-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark flex items-center gap-2.5">
                    <span className="flex items-center gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-forest-600 animate-bounce [animation-delay:-0.3s]" />
                      <span className="w-1.5 h-1.5 rounded-full bg-forest-600 animate-bounce [animation-delay:-0.15s]" />
                      <span className="w-1.5 h-1.5 rounded-full bg-forest-600 animate-bounce" />
                    </span>
                    <span className="text-xs text-ink-secondary dark:text-stone-400">
                      Coordinating your request...
                    </span>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </motion.div>
          )}
        </AnimatePresence>

        {/* Composer */}
        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div className="flex items-center gap-2 rounded-card bg-surface-warm dark:bg-stone-900/70 border border-edge-light dark:border-edge-dark focus-within:border-forest-600 focus-within:ring-2 focus-within:ring-forest-600/15 transition-all p-1.5">
            <input
              ref={inputRef}
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Write in plain English or Bangla — e.g. 'Remind me tomorrow at 8 AM to prepare slides'..."
              disabled={loading}
              className="w-full h-10 pl-3 pr-2 text-xs sm:text-sm bg-transparent text-ink-primary dark:text-stone-100 placeholder:text-stone-400 dark:placeholder:text-stone-500 focus:outline-none"
            />

            <Button
              type="submit"
              size="md"
              variant="primary"
              loading={loading}
              loadingText="Working"
              disabled={!query.trim() || loading}
              className="shrink-0 px-4"
            >
              <span className="hidden sm:inline">Send</span>
              <Send className="w-3.5 h-3.5" />
            </Button>
          </div>

          {/* Suggested Prompts */}
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-medium text-ink-muted dark:text-stone-400 mr-0.5 hidden sm:inline">
              Try asking:
            </span>
            {quickActions.map((action) => {
              const ActionIcon = action.icon;
              return (
                <button
                  key={action.id}
                  type="button"
                  onClick={() => handleQuickAction(action.template)}
                  className="inline-flex items-center gap-2 px-3.5 py-2 rounded-element bg-surface-warm dark:bg-stone-900/60 hover:bg-forest-50 dark:hover:bg-forest-900/30 border border-edge-light dark:border-edge-dark hover:border-forest-300 dark:hover:border-forest-700 text-xs font-medium text-ink-secondary dark:text-stone-300 hover:text-forest-800 dark:hover:text-forest-200 transition-colors cursor-pointer"
                >
                  <ActionIcon className="w-3.5 h-3.5 text-forest-700 dark:text-forest-300 shrink-0" />
                  <span>{action.label}</span>
                </button>
              );
            })}
          </div>
        </form>
      </div>
    </section>
  );
}
