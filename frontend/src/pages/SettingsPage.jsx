import React, { useState } from "react";
import { Globe, Palette, UserCheck, Bell, LogOut, Download, ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useI18n } from "../context/I18nContext";
import { useTheme } from "../context/ThemeContext";
import { useNotifications } from "../context/NotificationContext";
import { dashboardService } from "../services/dashboardService";
import { useToast } from "../components/common/Toast";
import { Button } from "../components/common/Button";

export function SettingsPage() {
  const { user, logout } = useAuth();
  const { t, language, setLanguage } = useI18n();
  const { theme, setTheme } = useTheme();
  const { permission, requestPermission } = useNotifications();
  const { addToast } = useToast();
  const [exporting, setExporting] = useState(false);

  const initials = (user?.name || "U")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);

  const handleExportJson = async () => {
    setExporting(true);
    try {
      const payload = await dashboardService.exportUserData();
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `personal-life-ai-agent-export-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      addToast("Workspace data exported as JSON.", "success");
    } catch {
      addToast("Failed to export workspace data.", "danger");
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      {/* Reference Identity Hero Banner */}
      <div className="rounded-card-lg p-5 bg-gradient-to-r from-blue-50/90 via-surface-light to-surface-warm dark:from-blue-950/40 dark:via-surface-dark dark:to-surface-dark border border-edge-light dark:border-edge-dark shadow-card flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4 min-w-0">
          <div className="w-16 h-16 rounded-full bg-gradient-to-br from-blue-400 to-blue-700 text-white text-xl font-extrabold flex items-center justify-center ring-4 ring-white dark:ring-slate-800 shadow-accent shrink-0">
            {initials}
          </div>
          <div className="min-w-0">
            <span className="text-[11px] font-bold uppercase tracking-[0.12em] text-blue-600 dark:text-blue-400">
              {t("settings.title")}
            </span>
            <h2 className="text-xl font-extrabold text-ink-primary dark:text-white truncate">
              {user?.name}
            </h2>
            <p className="text-xs text-ink-secondary dark:text-slate-400 truncate">
              {user?.email} • {t("settings.subtitle")}
            </p>
          </div>
        </div>
      </div>

      {/* Language & Theme Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="p-5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card-lg space-y-3.5 shadow-card">
          <div className="flex items-center gap-2.5">
            <Globe className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <h3 className="text-sm font-bold text-ink-primary dark:text-slate-100">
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

        <div className="p-5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card-lg space-y-3.5 shadow-card">
          <div className="flex items-center gap-2.5">
            <Palette className="w-4 h-4 text-amber-600 dark:text-amber-300" />
            <h3 className="text-sm font-bold text-ink-primary dark:text-slate-100">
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
      <div className="p-5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card-lg flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-card">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-element bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-300 flex items-center justify-center shrink-0">
            <Bell className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-ink-primary dark:text-slate-100">
              Reminder Notifications
            </h3>
            <p className="text-xs text-ink-secondary dark:text-slate-400">
              Browser permission:{" "}
              <span className="font-semibold capitalize text-ink-primary dark:text-slate-200">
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

      {/* Data Export (JSON) */}
      <div className="p-5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card-lg flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-card">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-element bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 flex items-center justify-center shrink-0">
            <ShieldCheck className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-ink-primary dark:text-slate-100">
              Download Your Data (JSON)
            </h3>
            <p className="text-xs text-ink-secondary dark:text-slate-400">
              Export your real reminders, shopping lists, study sessions, storage metadata, and audit logs.
            </p>
          </div>
        </div>
        <Button variant="secondary" size="sm" onClick={handleExportJson} loading={exporting}>
          <Download className="w-3.5 h-3.5" />
          <span>Export JSON</span>
        </Button>
      </div>

      {/* Account Details */}
      <div className="p-5 bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card-lg space-y-4 shadow-card">
        <div className="flex items-center gap-2.5 pb-3 border-b border-edge-light dark:border-edge-dark">
          <UserCheck className="w-4 h-4 text-blue-600 dark:text-blue-400" />
          <h3 className="text-sm font-bold text-ink-primary dark:text-slate-100">
            {t("settings.account")}
          </h3>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div className="p-3 rounded-element bg-surface-warm dark:bg-slate-900/50 border border-edge-light dark:border-edge-dark">
            <p className="text-[10px] uppercase tracking-wider font-semibold text-ink-muted">Name</p>
            <p className="text-ink-primary dark:text-slate-100 font-semibold mt-0.5 truncate">{user?.name}</p>
          </div>
          <div className="p-3 rounded-element bg-surface-warm dark:bg-slate-900/50 border border-edge-light dark:border-edge-dark">
            <p className="text-[10px] uppercase tracking-wider font-semibold text-ink-muted">Email</p>
            <p className="text-ink-primary dark:text-slate-100 font-semibold mt-0.5 truncate">{user?.email}</p>
          </div>
          <div className="p-3 rounded-element bg-surface-warm dark:bg-slate-900/50 border border-edge-light dark:border-edge-dark">
            <p className="text-[10px] uppercase tracking-wider font-semibold text-ink-muted">Timezone</p>
            <p className="text-ink-primary dark:text-slate-100 font-semibold mt-0.5">{user?.timezone || "Asia/Dhaka"}</p>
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
