import React from "react";
import { Globe, Palette, UserCheck, Bell, LogOut } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useI18n } from "../context/I18nContext";
import { useTheme } from "../context/ThemeContext";
import { useNotifications } from "../context/NotificationContext";
import { Button } from "../components/common/Button";

export function SettingsPage() {
  const { user, logout } = useAuth();
  const { t, language, setLanguage } = useI18n();
  const { theme, setTheme } = useTheme();
  const { permission, requestPermission } = useNotifications();

  return (
    <div className="space-y-6 max-w-3xl">
      <div className="pb-5 border-b border-edge-light dark:border-edge-dark">
        <span className="text-[11px] font-semibold uppercase tracking-[0.12em] text-forest-700 dark:text-forest-300">
          Preferences
        </span>
        <h2 className="font-display text-2xl sm:text-3xl font-medium tracking-tight text-ink-primary dark:text-stone-100 mt-1">
          {t("settings.title")}
        </h2>
        <p className="text-xs sm:text-sm text-ink-secondary dark:text-stone-400 mt-1">
          {t("settings.subtitle")}
        </p>
      </div>

      {/* Language & Theme Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="p-5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card space-y-3.5 shadow-subtle">
          <div className="flex items-center gap-2.5">
            <Globe className="w-4 h-4 text-forest-700 dark:text-forest-300" />
            <h3 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
              {t("settings.language")}
            </h3>
          </div>
          <div className="flex gap-2">
            <Button
              variant={language === "en" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setLanguage("en")}
            >
              English
            </Button>
            <Button
              variant={language === "bn" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setLanguage("bn")}
            >
              বাংলা (Bangla)
            </Button>
          </div>
        </div>

        <div className="p-5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card space-y-3.5 shadow-subtle">
          <div className="flex items-center gap-2.5">
            <Palette className="w-4 h-4 text-ochre-600 dark:text-ochre-200" />
            <h3 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
              {t("settings.theme")}
            </h3>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              variant={theme === "light" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setTheme("light")}
            >
              {t("settings.themeLight")}
            </Button>
            <Button
              variant={theme === "dark" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setTheme("dark")}
            >
              {t("settings.themeDark")}
            </Button>
            <Button
              variant={theme === "system" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setTheme("system")}
            >
              {t("settings.themeSystem")}
            </Button>
          </div>
        </div>
      </div>

      {/* Desktop Notifications */}
      <div className="p-5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-subtle">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-element bg-forest-50 dark:bg-forest-900/40 text-forest-700 dark:text-forest-300 flex items-center justify-center shrink-0">
            <Bell className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
              Reminder Notifications
            </h3>
            <p className="text-xs text-ink-secondary dark:text-stone-400">
              Browser permission:{" "}
              <span className="font-semibold capitalize text-ink-primary dark:text-stone-200">
                {permission}
              </span>
            </p>
          </div>
        </div>
        {permission !== "granted" && (
          <Button variant="secondary" size="sm" onClick={requestPermission}>
            Enable browser alerts
          </Button>
        )}
      </div>

      {/* Account Details */}
      <div className="p-5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card space-y-4 shadow-subtle">
        <div className="flex items-center gap-2.5 pb-3 border-b border-edge-light dark:border-edge-dark">
          <UserCheck className="w-4 h-4 text-forest-700 dark:text-forest-300" />
          <h3 className="text-sm font-semibold text-ink-primary dark:text-stone-100">
            {t("settings.account")}
          </h3>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div className="p-3 rounded-element bg-surface-warm dark:bg-stone-900/50 border border-edge-light dark:border-edge-dark">
            <p className="text-[10px] uppercase tracking-wider font-semibold text-ink-muted">Name</p>
            <p className="text-ink-primary dark:text-stone-100 font-semibold mt-0.5 truncate">{user?.name}</p>
          </div>
          <div className="p-3 rounded-element bg-surface-warm dark:bg-stone-900/50 border border-edge-light dark:border-edge-dark">
            <p className="text-[10px] uppercase tracking-wider font-semibold text-ink-muted">Email</p>
            <p className="text-ink-primary dark:text-stone-100 font-semibold mt-0.5 truncate">{user?.email}</p>
          </div>
          <div className="p-3 rounded-element bg-surface-warm dark:bg-stone-900/50 border border-edge-light dark:border-edge-dark">
            <p className="text-[10px] uppercase tracking-wider font-semibold text-ink-muted">Timezone</p>
            <p className="text-ink-primary dark:text-stone-100 font-semibold mt-0.5">{user?.timezone || "Asia/Dhaka"}</p>
          </div>
        </div>

        <div className="pt-2">
          <Button variant="danger" size="sm" onClick={logout}>
            <LogOut className="w-3.5 h-3.5" />
            <span>{t("nav.logout")}</span>
          </Button>
        </div>
      </div>
    </div>
  );
}
