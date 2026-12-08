import React, { useEffect, useRef, useState } from "react";
import {
  Sparkles,
  Lightbulb,
  Mic,
  MicOff,
  Paperclip,
  Send,
  Copy,
  ThumbsUp,
  ThumbsDown,
  X,
  FileText,
  ArrowRight,
  Loader2,
  Trash2,
} from "lucide-react";
import { dashboardService } from "../services/dashboardService";
import { useI18n } from "../context/I18nContext";
import { useToast } from "../components/common/Toast";
import { formatRelativeTime } from "../utils/dateUtils";

const TRY_KEYS = ["try1", "try2", "try3", "try4"];
const STORAGE_DISMISSED_KEY = "ai_dismissed_tries";
const STORAGE_FEEDBACK_KEY = "ai_message_feedback";

export function AIAssistantPage({ onNavigateTab }) {
  const { t, language } = useI18n();
  const { addToast } = useToast();

  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [attachedFile, setAttachedFile] = useState(null);
  const [listening, setListening] = useState(false);
  const [recentAudits, setRecentAudits] = useState([]);

  const [dismissedTries, setDismissedTries] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_DISMISSED_KEY) || "[]");
      return Array.isArray(saved) ? saved : [];
    } catch {
      return [];
    }
  });

  const [feedbackMap, setFeedbackMap] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_FEEDBACK_KEY) || "{}");
    } catch {
      return {};
    }
  });

  const fileInputRef = useRef(null);
  const logEndRef = useRef(null);
  const recognitionRef = useRef(null);

  const loadHistory = async () => {
    try {
      const logs = await dashboardService.getAuditLogs(15);
      setRecentAudits(
        (logs || []).filter((l) => String(l.action || "").startsWith("ai_") || String(l.action || "").includes("reminder") || String(l.action || "").includes("study")).slice(0, 6)
      );
    } catch {
      setRecentAudits([]);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, sending]);

  const dismissChip = (key) => {
    const next = dismissedTries.includes(key) ? dismissedTries : [...dismissedTries, key];
    setDismissedTries(next);
    try {
      localStorage.setItem(STORAGE_DISMISSED_KEY, JSON.stringify(next));
    } catch {
      // Ignore storage failure
    }
  };

  const restoreChips = () => {
    setDismissedTries([]);
    try {
      localStorage.removeItem(STORAGE_DISMISSED_KEY);
    } catch {
      // Ignore
    }
  };

  const sendMessage = async (textOverride = null) => {
    const query = (textOverride !== null ? textOverride : input).trim();
    if (!query || sending) return;

    const currentFile = attachedFile;
    setMessages((prev) => [
      ...prev,
      {
        id: `u-${Date.now()}`,
        role: "user",
        text: query,
        attachment: currentFile?.name || null,
      },
    ]);
    if (textOverride === null) setInput("");
    setAttachedFile(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
    setSending(true);

    try {
      const res = await dashboardService.askAIAssistant(query, language, currentFile);
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "ai",
          text: res.message,
          intent: res.intent,
          actionUrl: res.action_url,
          payload: res.payload,
        },
      ]);
      if (res.intent === "reminder") {
        window.dispatchEvent(new Event("reminders-updated"));
      }
      loadHistory();
    } catch (err) {
      const msg = err.response?.data?.detail || "Could not reach AI Assistant service.";
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "ai",
          text: msg,
          isError: true,
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  const toggleMic = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      addToast("Voice input is not supported in this browser.", "info");
      return;
    }
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    try {
      const rec = new SpeechRec();
      rec.lang = language === "bn" ? "bn-BD" : "en-US";
      rec.interimResults = false;
      rec.onresult = (event) => {
        const transcript = event.results?.[0]?.[0]?.transcript || "";
        if (transcript) {
          setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
        }
      };
      rec.onerror = () => {
        setListening(false);
      };
      rec.onend = () => setListening(false);
      recognitionRef.current = rec;
      rec.start();
      setListening(true);
    } catch {
      setListening(false);
    }
  };

  const copyText = async (text) => {
    try {
      await navigator.clipboard.writeText(text);
      addToast("Copied to clipboard.", "success");
    } catch {
      addToast("Could not copy text.", "danger");
    }
  };

  const setMessageFeedback = (msgId, val) => {
    const next = { ...feedbackMap, [msgId]: feedbackMap[msgId] === val ? null : val };
    setFeedbackMap(next);
    try {
      localStorage.setItem(STORAGE_FEEDBACK_KEY, JSON.stringify(next));
    } catch {
      // Ignore
    }
  };

  const visibleTries = TRY_KEYS.filter((k) => !dismissedTries.includes(k));

  return (
    <div className="space-y-5 rounded-3xl bg-gradient-to-b from-blue-50/70 via-transparent to-transparent dark:from-blue-950/20 p-1 sm:p-2">
      {/* Reference AI Hero Banner (blue-to-purple wash + inline robot SVG) */}
      <section className="relative overflow-hidden rounded-[24px] px-6 py-5 border border-white/70 dark:border-blue-900/50 shadow-card-hover bg-gradient-to-r from-[#F2F8FF] via-[#9CC8FB] to-[#4F46E5] dark:from-[#172554] dark:via-[#1E40AF] dark:to-[#4338CA] flex items-center gap-5 min-h-[132px]">
        <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-blue-400 via-blue-600 to-blue-800 text-white flex items-center justify-center shrink-0 shadow-lg ring-2 ring-white/40">
          <Sparkles className="w-7 h-7" />
        </div>

        <div className="min-w-0 flex-1">
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#0A1F5C] dark:text-white">
            {t("aiPage.title")}
          </h1>
          <div className="mt-2 w-12 h-[4px] rounded-full bg-gradient-to-r from-blue-600 to-sky-400" />
          <p className="mt-2 text-xs sm:text-sm font-medium text-[#1E3A5F] dark:text-blue-100 max-w-2xl">
            {t("aiPage.subtitle")}
          </p>
        </div>

        {/* Clean inline Robot SVG */}
        <svg
          aria-hidden="true"
          viewBox="0 0 140 120"
          className="hidden sm:block w-32 h-28 shrink-0 drop-shadow-md"
        >
          <rect x="40" y="30" width="60" height="48" rx="18" fill="#ffffff" stroke="#DBEAFE" strokeWidth="3" />
          <line x1="70" y1="14" x2="70" y2="30" stroke="#ffffff" strokeWidth="4" strokeLinecap="round" />
          <circle cx="70" cy="12" r="6" fill="#60A5FA" stroke="#ffffff" strokeWidth="2" />
          <rect x="50" y="43" width="40" height="22" rx="10" fill="#1E3A8A" />
          <circle cx="61" cy="54" r="4" fill="#60A5FA" />
          <circle cx="79" cy="54" r="4" fill="#60A5FA" />
          <rect x="48" y="82" width="44" height="24" rx="12" fill="#ffffff" stroke="#DBEAFE" strokeWidth="3" />
          <circle cx="70" cy="94" r="5" fill="#2563EB" />
        </svg>
      </section>

      {/* Try Asking 2x2 Dismissible Chips */}
      <section className="space-y-2.5">
        <div className="flex items-center gap-2 text-xs font-extrabold uppercase tracking-wider text-[#0A1F5C] dark:text-blue-200">
          <Lightbulb className="w-4 h-4 text-blue-600 dark:text-blue-400" />
          <span>{t("aiPage.tryAsking")}</span>
        </div>

        {visibleTries.length === 0 ? (
          <button
            type="button"
            onClick={restoreChips}
            className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline"
          >
            {t("aiPage.restoreSuggestions")}
          </button>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {visibleTries.map((key) => {
              const label = t(`aiPage.${key}`);
              return (
                <div key={key} className="relative group">
                  <button
                    type="button"
                    onClick={() => sendMessage(label)}
                    className="w-full flex items-center gap-3 px-4 py-3 pr-8 rounded-full bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-subtle hover:border-blue-600 hover:bg-blue-50/70 dark:hover:bg-blue-950/30 hover:-translate-y-0.5 transition-all text-left"
                  >
                    <span className="w-7 h-7 rounded-full bg-blue-50 dark:bg-blue-950/70 text-blue-600 dark:text-blue-300 flex items-center justify-center shrink-0">
                      <Sparkles className="w-3.5 h-3.5" />
                    </span>
                    <span className="text-xs sm:text-sm font-semibold text-ink-primary dark:text-slate-100 leading-snug flex-1">
                      {label}
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => dismissChip(key)}
                    aria-label="Dismiss suggestion"
                    className="absolute -top-1.5 -right-1.5 w-6 h-6 rounded-full bg-white dark:bg-slate-800 border border-edge-light dark:border-slate-700 text-ink-muted hover:text-status-danger hover:bg-red-50 flex items-center justify-center shadow-subtle transition-colors"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Conversation Log */}
      <section className="rounded-card-lg bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark shadow-card p-4 sm:p-5 min-h-[260px] max-h-[460px] overflow-y-auto space-y-4">
        {messages.length === 0 && !sending ? (
          <div className="py-12 text-center space-y-3">
            <div className="w-12 h-12 rounded-2xl bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-300 mx-auto flex items-center justify-center">
              <Sparkles className="w-6 h-6" />
            </div>
            <p className="text-sm font-semibold text-ink-secondary dark:text-slate-300">
              {t("aiPage.placeholder")}
            </p>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex items-start gap-3 ${
                msg.role === "user" ? "justify-end" : "justify-start"
              }`}
            >
              {msg.role === "ai" && (
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-400 to-blue-700 text-white flex items-center justify-center shrink-0 shadow-subtle">
                  <Sparkles className="w-4 h-4" />
                </div>
              )}

              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-xs sm:text-sm leading-relaxed ${
                  msg.role === "user"
                    ? "bg-blue-600 text-white shadow-accent"
                    : msg.isError
                    ? "bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-status-danger"
                    : "bg-surface-warm dark:bg-slate-800/80 border border-edge-light dark:border-edge-dark text-ink-primary dark:text-slate-100"
                }`}
              >
                {msg.attachment && (
                  <p className="text-[11px] opacity-85 mb-1 inline-flex items-center gap-1 font-medium">
                    <FileText className="w-3 h-3" />
                    <span>{msg.attachment}</span>
                  </p>
                )}

                <p className="whitespace-pre-line">{msg.text}</p>

                {msg.role === "ai" && !msg.isError && (
                  <div className="mt-2.5 pt-2 border-t border-edge-light/70 dark:border-slate-700/60 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => copyText(msg.text)}
                        className="p-1.5 rounded-element text-ink-muted hover:text-blue-600 hover:bg-blue-50 dark:hover:bg-slate-700 transition-colors"
                        title="Copy"
                      >
                        <Copy className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => setMessageFeedback(msg.id, "like")}
                        className={`p-1.5 rounded-element transition-colors ${
                          feedbackMap[msg.id] === "like"
                            ? "text-blue-600 bg-blue-50 dark:bg-blue-950/60"
                            : "text-ink-muted hover:text-blue-600 hover:bg-blue-50 dark:hover:bg-slate-700"
                        }`}
                        title="Helpful"
                      >
                        <ThumbsUp className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => setMessageFeedback(msg.id, "dislike")}
                        className={`p-1.5 rounded-element transition-colors ${
                          feedbackMap[msg.id] === "dislike"
                            ? "text-status-danger bg-red-50 dark:bg-red-950/60"
                            : "text-ink-muted hover:text-status-danger hover:bg-red-50 dark:hover:bg-slate-700"
                        }`}
                        title="Needs improvement"
                      >
                        <ThumbsDown className="w-3.5 h-3.5" />
                      </button>
                    </div>

                    {msg.actionUrl && onNavigateTab && (
                      <button
                        type="button"
                        onClick={() => onNavigateTab(msg.actionUrl.replace("/", ""))}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline"
                      >
                        <span>Open {msg.intent}</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))
        )}

        {sending && (
          <div className="flex items-center gap-2 text-xs text-blue-600 dark:text-blue-400">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span>{t("common.working")}...</span>
          </div>
        )}
        <div ref={logEndRef} />
      </section>

      {/* Sticky Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage();
        }}
        className="sticky bottom-16 md:bottom-4 z-20 rounded-2xl bg-surface-light/95 dark:bg-surface-dark/95 backdrop-blur-md border border-edge-light dark:border-edge-dark shadow-card-hover p-2.5 space-y-2"
      >
        {attachedFile && (
          <div className="flex items-center justify-between px-3 py-1.5 rounded-element bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-900 text-xs text-blue-800 dark:text-blue-200">
            <span className="inline-flex items-center gap-1.5 truncate">
              <FileText className="w-3.5 h-3.5 shrink-0" />
              <span className="truncate">{attachedFile.name}</span>
            </span>
            <button
              type="button"
              onClick={() => setAttachedFile(null)}
              className="p-0.5 hover:text-status-danger"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={toggleMic}
            title="Voice input"
            className={`w-10 h-10 rounded-xl flex items-center justify-center border transition-colors shrink-0 ${
              listening
                ? "bg-red-50 border-red-300 text-status-danger animate-pulse"
                : "bg-surface-warm dark:bg-slate-800 border-edge-light dark:border-edge-dark text-ink-secondary dark:text-slate-300 hover:border-blue-500"
            }`}
          >
            {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>

          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,.md"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) setAttachedFile(f);
            }}
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            title={t("aiPage.attachHint")}
            className="w-10 h-10 rounded-xl bg-surface-warm dark:bg-slate-800 border border-edge-light dark:border-edge-dark text-ink-secondary dark:text-slate-300 hover:border-blue-500 flex items-center justify-center transition-colors shrink-0"
          >
            <Paperclip className="w-4 h-4" />
          </button>

          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t("aiPage.placeholder")}
            className="flex-1 h-10 px-3.5 text-xs sm:text-sm rounded-xl bg-surface-warm dark:bg-slate-900 border border-edge-light dark:border-edge-dark text-ink-primary dark:text-slate-100 placeholder:text-ink-muted focus:outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-600/20"
          />

          {messages.length > 0 && (
            <button
              type="button"
              onClick={() => setMessages([])}
              title="Clear chat"
              className="w-10 h-10 rounded-xl border border-edge-light dark:border-edge-dark text-ink-muted hover:text-status-danger flex items-center justify-center transition-colors shrink-0"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          )}

          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="h-10 px-4 rounded-xl bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 text-white text-xs sm:text-sm font-semibold inline-flex items-center gap-1.5 shadow-accent disabled:opacity-50 transition-all shrink-0"
          >
            <span>{t("aiPage.send")}</span>
            <Send className="w-3.5 h-3.5" />
          </button>
        </div>
      </form>

      {/* Real Recent AI & Workspace Activity */}
      {recentAudits.length > 0 && (
        <section className="rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark p-4 space-y-2.5 shadow-subtle">
          <h2 className="text-xs font-bold uppercase tracking-wider text-ink-muted dark:text-slate-400">
            {t("aiPage.recentActivity")}
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {recentAudits.map((row) => (
              <div
                key={row.id}
                className="px-3 py-2 rounded-card-sm bg-surface-warm dark:bg-slate-800/50 border border-edge-light dark:border-edge-dark flex items-center justify-between gap-2 text-xs"
              >
                <span className="font-medium text-ink-primary dark:text-slate-200 truncate">
                  {row.action.replaceAll("_", " ")}
                </span>
                <span className="text-[11px] text-ink-muted shrink-0">
                  {formatRelativeTime(row.created_at)}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
