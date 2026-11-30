import React, { useState } from "react";
import { Upload, FileText, AlignLeft, BookOpen } from "lucide-react";
import { Button } from "../common/Button";
import { Input } from "../common/Input";
import { useI18n } from "../../context/I18nContext";
import { useToast } from "../common/Toast";

export function DocumentUploader({ onStartSession, loading = false }) {
  const { t } = useI18n();
  const { addToast } = useToast();

  const [mode, setMode] = useState("paste");
  const [title, setTitle] = useState("");
  const [pastedText, setPastedText] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [language, setLanguage] = useState("en");

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (file.size > 10 * 1024 * 1024) {
        addToast("File size exceeds 10 MB limit.", "danger");
        return;
      }
      setSelectedFile(file);
      if (!title.trim()) {
        const cleanName = file.name.replace(/\.[^/.]+$/, "");
        setTitle(cleanName);
      }
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!title.trim()) {
      addToast("Please provide a session title.", "danger");
      return;
    }

    if (mode === "paste" && !pastedText.trim()) {
      addToast("Please paste study text.", "danger");
      return;
    }

    if (mode === "upload" && !selectedFile) {
      addToast("Please select a document file.", "danger");
      return;
    }

    const formData = new FormData();
    formData.append("title", title.trim());
    formData.append("language", language);
    if (mode === "paste") {
      formData.append("pasted_text", pastedText.trim());
    } else if (mode === "upload" && selectedFile) {
      formData.append("file", selectedFile);
    }

    onStartSession(formData);
  };

  return (
    <div className="bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card-lg p-6 max-w-2xl mx-auto shadow-card">
      <div className="border-b border-edge-light dark:border-edge-dark pb-4 mb-5 flex items-center gap-3">
        <div className="w-9 h-9 rounded-element bg-forest-700 text-white flex items-center justify-center">
          <BookOpen className="w-4 h-4" />
        </div>
        <div>
          <h3 className="text-base font-semibold text-ink-primary dark:text-stone-100">
            {t("study.newSession")}
          </h3>
          <p className="text-xs text-ink-secondary dark:text-stone-400 mt-0.5">
            Provide study materials for summary, explanation, and quiz generation.
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          label="Session Title"
          placeholder={t("study.sessionTitlePlaceholder")}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          required
          autoFocus
        />

        <div>
          <label className="block text-xs font-medium text-ink-secondary dark:text-stone-300 mb-1.5">
            Material Source
          </label>
          <div className="grid grid-cols-2 gap-2.5">
            <button
              type="button"
              onClick={() => setMode("paste")}
              className={`flex items-center justify-center gap-2 py-2.5 px-3 text-xs font-semibold rounded-element border transition-colors ${
                mode === "paste"
                  ? "bg-forest-50 dark:bg-forest-900/30 border-forest-600 text-forest-800 dark:text-forest-200"
                  : "border-edge-light dark:border-edge-dark text-ink-secondary dark:text-stone-400 hover:bg-surface-warm dark:hover:bg-stone-800"
              }`}
            >
              <AlignLeft className="w-3.5 h-3.5" />
              <span>{t("study.pasteText")}</span>
            </button>

            <button
              type="button"
              onClick={() => setMode("upload")}
              className={`flex items-center justify-center gap-2 py-2.5 px-3 text-xs font-semibold rounded-element border transition-colors ${
                mode === "upload"
                  ? "bg-forest-50 dark:bg-forest-900/30 border-forest-600 text-forest-800 dark:text-forest-200"
                  : "border-edge-light dark:border-edge-dark text-ink-secondary dark:text-stone-400 hover:bg-surface-warm dark:hover:bg-stone-800"
              }`}
            >
              <Upload className="w-3.5 h-3.5" />
              <span>{t("study.uploadDoc")}</span>
            </button>
          </div>
        </div>

        {mode === "paste" ? (
          <div>
            <textarea
              rows={6}
              value={pastedText}
              onChange={(e) => setPastedText(e.target.value)}
              placeholder="Paste lecture notes, book chapters, or revision materials..."
              className="w-full p-3.5 text-xs font-mono bg-surface-light dark:bg-stone-900/70 border border-edge-light dark:border-edge-dark rounded-element text-ink-primary dark:text-stone-100 placeholder:text-stone-400 dark:placeholder:text-stone-500 focus:outline-none focus:ring-2 focus:ring-forest-600/20 focus:border-forest-600 transition-colors"
            />
            <p className="mt-1 text-[11px] text-ink-muted text-right">
              {pastedText.length} characters
            </p>
          </div>
        ) : (
          <div>
            <label className="flex flex-col items-center justify-center p-7 border-2 border-dashed border-edge-strong dark:border-edge-dark rounded-card bg-surface-warm/70 dark:bg-stone-800/30 hover:bg-forest-50/40 dark:hover:bg-stone-800/50 cursor-pointer transition-colors">
              <FileText className="w-8 h-8 text-forest-700 dark:text-forest-300 mb-2.5 stroke-[1.6]" />
              <span className="text-xs sm:text-sm font-medium text-ink-primary dark:text-stone-200">
                {selectedFile ? selectedFile.name : "Select PDF or plain text file"}
              </span>
              <span className="text-[11px] text-ink-muted dark:text-stone-400 mt-1">
                {t("study.uploadHelp")}
              </span>
              <input
                type="file"
                accept=".pdf,.txt,.md"
                onChange={handleFileChange}
                className="hidden"
              />
            </label>
          </div>
        )}

        <div>
          <label className="block text-xs font-medium text-ink-secondary dark:text-stone-300 mb-1.5">
            {t("study.languageSelect")}
          </label>
          <div className="flex gap-2.5">
            <button
              type="button"
              onClick={() => setLanguage("en")}
              className={`flex-1 py-2 px-3 text-xs font-semibold rounded-element border transition-colors ${
                language === "en"
                  ? "bg-forest-50 dark:bg-forest-900/30 border-forest-600 text-forest-800 dark:text-forest-200"
                  : "border-edge-light dark:border-edge-dark text-ink-secondary dark:text-stone-400 hover:bg-surface-warm dark:hover:bg-stone-800"
              }`}
            >
              {t("study.langEn")}
            </button>
            <button
              type="button"
              onClick={() => setLanguage("bn")}
              className={`flex-1 py-2 px-3 text-xs font-semibold rounded-element border transition-colors ${
                language === "bn"
                  ? "bg-forest-50 dark:bg-forest-900/30 border-forest-600 text-forest-800 dark:text-forest-200"
                  : "border-edge-light dark:border-edge-dark text-ink-secondary dark:text-stone-400 hover:bg-surface-warm dark:hover:bg-stone-800"
              }`}
            >
              {t("study.langBn")}
            </button>
          </div>
        </div>

        <Button
          type="submit"
          size="lg"
          className="w-full mt-2"
          loading={loading}
          loadingText={t("common.working")}
        >
          {t("study.startSession")}
        </Button>
      </form>
    </div>
  );
}
