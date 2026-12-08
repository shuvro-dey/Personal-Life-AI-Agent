import React, { useEffect, useState } from "react";
import {
  User,
  CalendarClock,
  ShoppingBag,
  BookOpen,
  HardDrive,
  Save,
  Clock,
  Mail,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useI18n } from "../context/I18nContext";
import { useToast } from "../components/common/Toast";
import { dashboardService } from "../services/dashboardService";
import { storageService } from "../services/storageService";
import { Button } from "../components/common/Button";
import { Input } from "../components/common/Input";

export function ProfilePage({ onNavigateTab }) {
  const { user, updateProfile } = useAuth();
  const { t, language, formatNumber } = useI18n();
  const { addToast } = useToast();

  const [name, setName] = useState(user?.name || "");
  const [saving, setSaving] = useState(false);
  const [stats, setStats] = useState({ reminders: 0, lists: 0, study: 0, files: 0 });

  useEffect(() => {
    setName(user?.name || "");
  }, [user]);

  useEffect(() => {
    Promise.allSettled([dashboardService.getOverview(), storageService.getUsage()]).then(([ov, st]) => {
      setStats({
        reminders: ov.status === "fulfilled" ? ov.value.today_reminders_count || 0 : 0,
        lists: ov.status === "fulfilled" ? ov.value.shopping_lists_count || 0 : 0,
        study: ov.status === "fulfilled" ? ov.value.study_sessions_count || 0 : 0,
        files: st.status === "fulfilled" ? st.value.total_files || 0 : 0,
      });
    });
  }, []);

  const initials = (user?.name || "U")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);

  const handleSave = async (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    setSaving(true);
    try {
      await updateProfile({ name: name.trim(), preferred_language: language });
      addToast(t("profilePage.nameUpdated"), "success");
    } catch {
      addToast("Could not update profile.", "danger");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      {/* Identity Hero Card */}
      <section className="rounded-[24px] p-6 bg-gradient-to-br from-blue-50 via-white to-sky-50/70 dark:from-blue-950/40 dark:via-surface-dark dark:to-slate-900 border border-edge-light dark:border-edge-dark shadow-card flex flex-col sm:flex-row sm:items-center gap-5">
        <div className="w-18 h-18 w-[72px] h-[72px] rounded-full bg-gradient-to-br from-blue-400 to-blue-700 text-white text-2xl font-extrabold flex items-center justify-center ring-4 ring-white dark:ring-slate-800 shadow-accent shrink-0">
          {initials}
        </div>
        <div className="min-w-0 flex-1">
          <h1 className="text-2xl font-extrabold text-ink-primary dark:text-white truncate">
            {user?.name}
          </h1>
          <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-ink-secondary dark:text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <Mail className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
              <span>{user?.email}</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
              <span>{user?.timezone || "Asia/Dhaka"}</span>
            </span>
          </div>
        </div>
      </section>

      {/* Workspace Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
        {[
          { label: t("nav.reminders"), count: stats.reminders, icon: CalendarClock, tab: "reminders" },
          { label: t("nav.shopping"), count: stats.lists, icon: ShoppingBag, tab: "shopping" },
          { label: t("nav.study"), count: stats.study, icon: BookOpen, tab: "study" },
          { label: t("nav.storage"), count: stats.files, icon: HardDrive, tab: "storage" },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.tab}
              type="button"
              onClick={() => onNavigateTab && onNavigateTab(item.tab)}
              className="rounded-card bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark p-4 text-left shadow-subtle hover:shadow-card-hover hover:border-blue-400 transition-all"
            >
              <div className="w-8 h-8 rounded-element bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-300 flex items-center justify-center mb-2">
                <Icon className="w-4 h-4" />
              </div>
              <p className="text-xl font-extrabold text-ink-primary dark:text-white font-mono">
                {formatNumber(item.count)}
              </p>
              <p className="text-xs text-ink-secondary dark:text-slate-400 mt-0.5">{item.label}</p>
            </button>
          );
        })}
      </div>

      {/* Edit Profile Form */}
      <section className="rounded-card-lg bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark p-6 shadow-subtle space-y-4">
        <div className="flex items-center gap-2.5 pb-3 border-b border-edge-light dark:border-edge-dark">
          <User className="w-4 h-4 text-blue-600 dark:text-blue-400" />
          <h2 className="text-sm font-bold text-ink-primary dark:text-white">
            {t("profilePage.editProfile")}
          </h2>
        </div>

        <form onSubmit={handleSave} className="space-y-4 max-w-md">
          <Input
            label={t("auth.nameLabel")}
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <Button type="submit" loading={saving}>
            <Save className="w-4 h-4" />
            <span>{t("common.save")}</span>
          </Button>
        </form>
      </section>
    </div>
  );
}
