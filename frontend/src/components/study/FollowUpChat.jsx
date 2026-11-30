import React, { useState, useRef, useEffect } from "react";
import { motion } from "framer-motion";
import { Send, Compass, User } from "lucide-react";
import { Button } from "../common/Button";
import { studyService } from "../../services/studyService";
import { useI18n } from "../../context/I18nContext";

export function FollowUpChat({ sessionId }) {
  const { t } = useI18n();

  const [messages, setMessages] = useState([
    {
      id: "initial",
      role: "assistant",
      text: "You can ask any questions about this study material. I will explain concepts and answer based strictly on the content.",
    },
  ]);
  const [inputText, setInputText] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!inputText.trim() || isStreaming) return;

    const userMessageText = inputText.trim();
    const userMsgId = Date.now().toString();
    const assistantMsgId = (Date.now() + 1).toString();

    setMessages((prev) => [
      ...prev,
      { id: userMsgId, role: "user", text: userMessageText },
      { id: assistantMsgId, role: "assistant", text: "" },
    ]);
    setInputText("");
    setIsStreaming(true);

    studyService.chatStream(
      sessionId,
      userMessageText,
      (chunk) => {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId ? { ...m, text: m.text + chunk } : m
          )
        );
      },
      () => {
        setIsStreaming(false);
      },
      (err) => {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  text: m.text || "Could not complete answer. Please verify AI service configuration.",
                }
              : m
          )
        );
        setIsStreaming(false);
      }
    );
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend(e);
    }
  };

  const quickPrompts = [
    "Summarize the key concepts simply",
    "Give me 3 potential exam questions",
    "Explain the hardest topic with an example",
  ];

  return (
    <div className="bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card-lg flex flex-col h-[540px] shadow-card overflow-hidden">
      {/* Chat Header */}
      <div className="px-4 py-3 border-b border-edge-light dark:border-edge-dark bg-surface-warm dark:bg-stone-900/50 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-element bg-forest-700 text-white flex items-center justify-center">
            <Compass className="w-3.5 h-3.5" />
          </div>
          <div>
            <p className="text-xs font-semibold text-ink-primary dark:text-stone-100">
              AI Study Tutor
            </p>
            <p className="text-[10px] text-ink-muted dark:text-stone-400">
              Answers grounded strictly in your document
            </p>
          </div>
        </div>
        <span className="text-[10px] font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300">
          Live Stream
        </span>
      </div>

      {/* Chat Messages Body */}
      <div className="flex-1 p-4 sm:p-5 overflow-y-auto space-y-4 bg-page-light/40 dark:bg-stone-900/20">
        {messages.map((msg) => (
          <motion.div
            key={msg.id}
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.15 }}
            className={`flex items-start gap-2.5 ${
              msg.role === "user" ? "justify-end" : "justify-start"
            }`}
          >
            {msg.role === "assistant" && (
              <div className="w-7 h-7 rounded-full bg-forest-50 dark:bg-forest-900/40 border border-forest-200 dark:border-forest-800 text-forest-700 dark:text-forest-300 flex items-center justify-center shrink-0 mt-0.5">
                <Compass className="w-3.5 h-3.5" />
              </div>
            )}

            <div
              className={`max-w-[82%] px-4 py-3 text-xs sm:text-sm leading-relaxed shadow-subtle ${
                msg.role === "user"
                  ? "rounded-2xl rounded-br-sm bg-forest-700 text-white"
                  : "rounded-2xl rounded-tl-sm bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-ink-primary dark:text-stone-200"
              }`}
            >
              {msg.text ? (
                <div className="whitespace-pre-wrap">{msg.text}</div>
              ) : (
                <div className="flex items-center gap-1.5 py-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-forest-600 animate-bounce [animation-delay:-0.3s]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-forest-600 animate-bounce [animation-delay:-0.15s]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-forest-600 animate-bounce" />
                </div>
              )}
            </div>

            {msg.role === "user" && (
              <div className="w-7 h-7 rounded-full bg-surface-sidebar dark:bg-stone-800 border border-edge-light dark:border-edge-dark text-ink-secondary dark:text-stone-300 flex items-center justify-center shrink-0 mt-0.5">
                <User className="w-3.5 h-3.5" />
              </div>
            )}
          </motion.div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Suggested Prompts */}
      {messages.length <= 1 && (
        <div className="px-4 py-2 flex flex-wrap gap-1.5 border-t border-edge-light/60 dark:border-edge-dark bg-surface-warm/60 dark:bg-stone-900/30">
          {quickPrompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => setInputText(prompt)}
              className="px-3 py-1.5 rounded-element bg-surface-light dark:bg-surface-dark hover:bg-forest-50 dark:hover:bg-forest-900/30 border border-edge-light dark:border-edge-dark hover:border-forest-300 text-[11px] font-medium text-ink-secondary dark:text-stone-300 hover:text-forest-800 transition-colors"
            >
              {prompt}
            </button>
          ))}
        </div>
      )}

      {/* Input Bar */}
      <form
        onSubmit={handleSend}
        className="p-3.5 border-t border-edge-light dark:border-edge-dark flex items-center gap-2.5 bg-surface-light dark:bg-surface-dark"
      >
        <textarea
          rows={1}
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={t("study.chatPlaceholder")}
          className="flex-1 px-3.5 py-2.5 text-xs sm:text-sm bg-surface-warm dark:bg-stone-900/70 border border-edge-light dark:border-edge-dark rounded-element text-ink-primary dark:text-stone-100 placeholder:text-stone-400 focus:outline-none focus:ring-2 focus:ring-forest-600/20 focus:border-forest-600 resize-none transition-colors"
        />
        <Button
          type="submit"
          size="md"
          disabled={!inputText.trim() || isStreaming}
          loading={isStreaming}
          loadingText="..."
        >
          <Send className="w-3.5 h-3.5" />
          <span>{t("study.send")}</span>
        </Button>
      </form>
    </div>
  );
}
