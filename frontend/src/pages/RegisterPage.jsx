import React, { useState } from "react";
import { Eye, EyeOff, Globe, Compass, ShieldCheck, ArrowRight } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useI18n } from "../context/I18nContext";
import { Button } from "../components/common/Button";
import { Input } from "../components/common/Input";

export function RegisterPage({ onNavigateLogin }) {
  const { register } = useAuth();
  const { t, language, setLanguage } = useI18n();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMessage("");
    if (!name.trim() || !email.trim() || !password) return;
    if (password.length < 6) {
      setErrorMessage("Password must be at least 6 characters.");
      return;
    }

    setLoading(true);
    try {
      await register(email.trim(), password, name.trim(), language);
    } catch (err) {
      if (err.response && err.response.data && err.response.data.detail) {
        setErrorMessage(err.response.data.detail);
      } else if (!err.response) {
        setErrorMessage("Cannot connect to the backend server. Please verify the backend is running on port 8000.");
      } else {
        setErrorMessage(t("auth.registerFailed"));
      }
    } finally {
      setLoading(false);
    }
  };

  const toggleLanguage = () => {
    setLanguage(language === "en" ? "bn" : "en");
  };

  return (
    <div className="min-h-screen bg-page-light dark:bg-page-dark editorial-canvas flex flex-col justify-center py-12 px-4 sm:px-6 lg:px-8 relative">
      {/* Top Language Toggle */}
      <div className="absolute top-5 right-5 z-10">
        <button
          type="button"
          onClick={toggleLanguage}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-element bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark text-xs font-medium text-ink-secondary dark:text-stone-300 hover:border-edge-strong transition-colors shadow-subtle"
        >
          <Globe className="w-3.5 h-3.5 text-forest-700 dark:text-forest-300" />
          <span className="uppercase">{language}</span>
        </button>
      </div>

      <div className="sm:mx-auto sm:w-full sm:max-w-md relative z-10">
        <div className="text-center">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-to-br from-blue-400 via-blue-600 to-blue-800 text-white font-extrabold text-xl mb-4 shadow-accent">
            S
          </div>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-ink-primary dark:text-white tracking-tight">
            {t("app.name")}
          </h2>
          <p className="mt-1.5 text-xs sm:text-sm text-ink-secondary dark:text-stone-400">
            {t("auth.registerTitle")}
          </p>
        </div>

        <div className="mt-7 bg-surface-light dark:bg-surface-dark py-8 px-6 border border-edge-light dark:border-edge-dark rounded-card-lg sm:px-8 shadow-card">
          {errorMessage && (
            <div className="mb-5 p-3.5 rounded-element bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900/50 text-xs text-status-danger font-medium">
              {errorMessage}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              label={t("auth.nameLabel")}
              placeholder={t("auth.namePlaceholder")}
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              autoFocus
            />

            <Input
              label={t("auth.emailLabel")}
              type="email"
              placeholder={t("auth.emailPlaceholder")}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />

            <div className="relative">
              <Input
                label={t("auth.passwordLabel")}
                type={showPassword ? "text" : "password"}
                placeholder={t("auth.passwordPlaceholder")}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-2.5 top-[30px] text-ink-muted hover:text-forest-700 dark:hover:text-forest-300 p-1 rounded"
                aria-label={showPassword ? t("auth.hidePassword") : t("auth.showPassword")}
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>

            <Button
              type="submit"
              size="lg"
              className="w-full mt-2"
              loading={loading}
              loadingText={t("common.working")}
            >
              <span>{t("auth.submitRegister")}</span>
              <ArrowRight className="w-4 h-4" />
            </Button>
          </form>

          <div className="mt-6 text-center text-xs text-ink-secondary dark:text-stone-400 border-t border-edge-light dark:border-edge-dark pt-5">
            <span>{t("auth.haveAccount")} </span>
            <button
              type="button"
              onClick={onNavigateLogin}
              className="text-forest-700 dark:text-forest-300 font-semibold hover:underline"
            >
              {t("auth.signInLink")}
            </button>
          </div>
        </div>

        <div className="mt-5 flex items-center justify-center gap-1.5 text-[11px] text-ink-muted dark:text-stone-500">
          <ShieldCheck className="w-3.5 h-3.5 text-forest-700 dark:text-forest-300" />
          <span>Protected workspace with JWT & user-isolated data</span>
        </div>
      </div>
    </div>
  );
}
