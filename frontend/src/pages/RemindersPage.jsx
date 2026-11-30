import React, { useState, useEffect, useCallback } from "react";
import {
  CalendarClock,
  Plus,
  Bell,
  Sparkles,
} from "lucide-react";
import { reminderService } from "../services/reminderService";
import { ReminderCard } from "../components/reminders/ReminderCard";
import { ReminderFormModal } from "../components/reminders/ReminderFormModal";
import { SmartReminderModal } from "../components/reminders/SmartReminderModal";
import { ConfirmDialog } from "../components/common/ConfirmDialog";
import { EmptyState } from "../components/common/EmptyState";
import { Button } from "../components/common/Button";
import { useToast } from "../components/common/Toast";
import { useNotifications } from "../context/NotificationContext";
import { useI18n } from "../context/I18nContext";

export function RemindersPage() {
  const { t, formatNumber } = useI18n();
  const { addToast } = useToast();
  const { permission, requestPermission } = useNotifications();

  const [view, setView] = useState("today"); // "today" | "upcoming" | "completed"
  const [reminders, setReminders] = useState([]);
  const [loading, setLoading] = useState(true);

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [isSmartOpen, setIsSmartOpen] = useState(false);
  const [editTarget, setEditTarget] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [savingForm, setSavingForm] = useState(false);

  const loadReminders = useCallback(async () => {
    setLoading(true);
    try {
      const data = await reminderService.getReminders(view);
      setReminders(data);
    } catch (err) {
      addToast("Failed to load reminders.", "danger");
    } finally {
      setLoading(false);
    }
  }, [view, addToast]);

  useEffect(() => {
    loadReminders();
    const handleUpdated = () => loadReminders();
    window.addEventListener("reminders-updated", handleUpdated);
    return () => window.removeEventListener("reminders-updated", handleUpdated);
  }, [loadReminders]);

  const handleToggle = async (reminderId) => {
    try {
      setReminders((prev) =>
        prev.map((r) =>
          r.id === reminderId
            ? { ...r, status: r.status === "done" ? "pending" : "done" }
            : r
        )
      );

      await reminderService.toggleReminder(reminderId);
      setTimeout(() => {
        loadReminders();
      }, 250);
    } catch (err) {
      addToast("Failed to update reminder status.", "danger");
      loadReminders();
    }
  };

  const handleSaveForm = async (formData) => {
    setSavingForm(true);
    try {
      if (editTarget) {
        await reminderService.updateReminder(editTarget.id, formData);
        addToast("Reminder updated", "success");
      } else {
        await reminderService.createReminder(formData);
        addToast(t("reminders.reminderSaved"), "success");
      }
      setIsFormOpen(false);
      setEditTarget(null);
      loadReminders();
    } catch (err) {
      addToast("Failed to save reminder.", "danger");
    } finally {
      setSavingForm(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await reminderService.deleteReminder(deleteTarget.id);
      addToast(t("reminders.reminderDeleted"), "success");
      setDeleteTarget(null);
      loadReminders();
    } catch (err) {
      addToast("Failed to delete reminder.", "danger");
    }
  };

  const tabs = [
    { id: "today", label: t("reminders.tabToday") },
    { id: "upcoming", label: t("reminders.tabUpcoming") },
    { id: "completed", label: t("reminders.tabCompleted") },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 pb-5 border-b border-edge-light dark:border-edge-dark">
        <div>
          <span className="text-[11px] font-semibold uppercase tracking-[0.12em] text-forest-700 dark:text-forest-300">
            Schedule & Tasks
          </span>
          <h2 className="font-display text-2xl sm:text-3xl font-medium tracking-tight text-ink-primary dark:text-stone-100 mt-1">
            {t("reminders.title")}
          </h2>
          <p className="text-xs sm:text-sm text-ink-secondary dark:text-stone-400 mt-1">
            {t("reminders.subtitle")}
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Button
            variant="secondary"
            size="md"
            onClick={() => {
              setEditTarget(null);
              setIsFormOpen(true);
            }}
          >
            <Plus className="w-4 h-4" />
            <span>{t("reminders.newReminder")}</span>
          </Button>

          <Button
            variant="primary"
            size="md"
            onClick={() => setIsSmartOpen(true)}
          >
            <Sparkles className="w-4 h-4" />
            <span>{t("reminders.smartAdd")}</span>
          </Button>
        </div>
      </div>

      {/* Browser Notification Permission Banner */}
      {permission === "default" && (
        <div className="p-4 bg-forest-50/75 dark:bg-forest-900/20 border border-forest-100 dark:border-forest-800/40 border-l-[3px] border-l-forest-700 rounded-r-card rounded-l-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2.5 text-forest-900 dark:text-forest-100 font-medium">
            <Bell className="w-4 h-4 shrink-0 text-forest-700 dark:text-forest-300" />
            <span>Enable browser alerts for timely due reminder notifications.</span>
          </div>
          <Button variant="primary" size="sm" onClick={requestPermission}>
            Enable alerts
          </Button>
        </div>
      )}

      {permission === "denied" && (
        <div className="p-3.5 bg-surface-warm dark:bg-stone-900/40 border border-edge-light dark:border-edge-dark rounded-card flex items-center gap-2.5 text-xs text-ink-secondary dark:text-stone-300">
          <Bell className="w-4 h-4 shrink-0 text-ink-muted" />
          <span>
            Browser popup notifications are blocked in site settings. In-app alert banners and audio chimes remain active.
          </span>
        </div>
      )}

      {/* Segmented View Switcher */}
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="inline-flex items-center p-1 rounded-element bg-surface-sidebar dark:bg-surface-dark-sidebar border border-edge-light dark:border-edge-dark gap-1">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setView(tab.id)}
              className={`px-3.5 py-1.5 text-xs font-semibold rounded-md transition-colors ${
                view === tab.id
                  ? "bg-surface-light dark:bg-surface-dark text-forest-700 dark:text-forest-300 shadow-subtle"
                  : "text-ink-secondary dark:text-stone-400 hover:text-ink-primary dark:hover:text-stone-200"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <span className="text-xs font-medium text-ink-muted dark:text-stone-400">
          {formatNumber(reminders.length)} {reminders.length === 1 ? "item" : "items"}
        </span>
      </div>

      {/* Reminders List */}
      {loading ? (
        <div className="space-y-2.5 py-2">
          <div className="h-16 bg-stone-200/70 dark:bg-stone-800 rounded-card animate-pulse" />
          <div className="h-16 bg-stone-200/70 dark:bg-stone-800 rounded-card animate-pulse" />
          <div className="h-16 bg-stone-200/70 dark:bg-stone-800 rounded-card animate-pulse" />
        </div>
      ) : reminders.length === 0 ? (
        <EmptyState
          icon={CalendarClock}
          title={
            view === "today"
              ? t("reminders.emptyToday")
              : view === "upcoming"
              ? t("reminders.emptyUpcoming")
              : t("reminders.emptyCompleted")
          }
          description="Schedule reminders using natural text or the standard picker."
          actionLabel={t("reminders.newReminder")}
          onAction={() => {
            setEditTarget(null);
            setIsFormOpen(true);
          }}
        />
      ) : (
        <div className="space-y-2.5">
          {reminders.map((reminder) => (
            <ReminderCard
              key={reminder.id}
              reminder={reminder}
              onToggle={handleToggle}
              onEdit={(r) => {
                setEditTarget(r);
                setIsFormOpen(true);
              }}
              onDelete={(id, title) => setDeleteTarget({ id, title })}
            />
          ))}
        </div>
      )}

      <ReminderFormModal
        isOpen={isFormOpen}
        onClose={() => {
          setIsFormOpen(false);
          setEditTarget(null);
        }}
        onSave={handleSaveForm}
        initialData={editTarget}
        loading={savingForm}
      />

      <SmartReminderModal
        isOpen={isSmartOpen}
        onClose={() => setIsSmartOpen(false)}
        onSuccess={loadReminders}
      />

      <ConfirmDialog
        isOpen={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete}
        title="Delete Reminder"
        itemName={deleteTarget?.title || ""}
      />
    </div>
  );
}
