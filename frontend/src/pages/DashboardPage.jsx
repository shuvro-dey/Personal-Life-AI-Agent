import React, { useState, useEffect, useCallback, useRef } from "react";
import {
  RefreshCw,
  AlertTriangle,
  Plus,
  BellPlus,
  CalendarRange,
  MessageSquare,
} from "lucide-react";
import { dashboardService } from "../services/dashboardService";
import { reminderService } from "../services/reminderService";
import { shoppingService } from "../services/shoppingService";
import { studyService } from "../services/studyService";
import { DashboardHeader } from "../components/dashboard/DashboardHeader";
import { HeroAIAssistant } from "../components/dashboard/HeroAIAssistant";
import { MetricsGrid } from "../components/dashboard/MetricsGrid";
import { WeeklyActivityCard } from "../components/dashboard/WeeklyActivityCard";
import { UpcomingRemindersCard } from "../components/dashboard/UpcomingRemindersCard";
import { RecentActivityCard } from "../components/dashboard/RecentActivityCard";
import { ActiveModulesGrid } from "../components/dashboard/ActiveModulesGrid";
import { DashboardSkeleton } from "../components/dashboard/DashboardSkeleton";
import { ReminderFormModal } from "../components/reminders/ReminderFormModal";
import { SmartReminderModal } from "../components/reminders/SmartReminderModal";
import { useToast } from "../components/common/Toast";
import { Button } from "../components/common/Button";

export function DashboardPage({ onNavigateTab }) {
  const { addToast } = useToast();
  const aiInputRef = useRef(null);

  const [overview, setOverview] = useState(null);
  const [allReminders, setAllReminders] = useState([]);
  const [allShoppingLists, setAllShoppingLists] = useState([]);
  const [allStudySessions, setAllStudySessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // AI Command Center state
  const [commandLoading, setCommandLoading] = useState(false);
  const [commandFeedback, setCommandFeedback] = useState(null);

  // Real Quick Action Modals
  const [isTaskModalOpen, setIsTaskModalOpen] = useState(false);
  const [isSmartReminderOpen, setIsSmartReminderOpen] = useState(false);
  const [savingTask, setSavingTask] = useState(false);

  const loadOverview = useCallback(async (isRefresh = false) => {
    if (!isRefresh) setLoading(true);
    setError(null);

    try {
      const [overviewRes, remindersRes, shoppingRes, studyRes] = await Promise.allSettled([
        dashboardService.getOverview(),
        reminderService.getReminders(),
        shoppingService.getLists(),
        studyService.getSessions(),
      ]);

      if (overviewRes.status === "fulfilled") {
        setOverview(overviewRes.value);
      } else {
        throw overviewRes.reason;
      }

      if (remindersRes.status === "fulfilled") {
        setAllReminders(remindersRes.value || []);
      }
      if (shoppingRes.status === "fulfilled") {
        setAllShoppingLists(shoppingRes.value || []);
      }
      if (studyRes.status === "fulfilled") {
        setAllStudySessions(studyRes.value || []);
      }
    } catch (err) {
      setError("Failed to load dashboard data. Please check your connection.");
      addToast("Failed to load dashboard data.", "danger");
    } finally {
      setLoading(false);
    }
  }, [addToast]);

  useEffect(() => {
    loadOverview();
    const handleRemindersUpdated = () => loadOverview(true);
    window.addEventListener("reminders-updated", handleRemindersUpdated);
    return () => window.removeEventListener("reminders-updated", handleRemindersUpdated);
  }, [loadOverview]);

  const handleExecuteCommand = async (queryText) => {
    if (!queryText || commandLoading) return;

    setCommandLoading(true);
    setCommandFeedback(null);
    try {
      const res = await dashboardService.executeCommand(queryText);
      setCommandFeedback(res);
      addToast(`Action routed: ${res.intent}`, "success");
      await loadOverview(true);
    } catch (err) {
      const errMsg =
        err.response?.data?.detail ||
        "Failed to execute command. Please try again.";
      addToast(errMsg, "danger");
    } finally {
      setCommandLoading(false);
    }
  };

  const handleToggleReminder = async (reminderId) => {
    try {
      await reminderService.toggleReminder(reminderId);
      setOverview((prev) => {
        if (!prev) return prev;
        const updatedList = prev.today_reminders.map((r) =>
          r.id === reminderId
            ? { ...r, status: r.status === "done" ? "pending" : "done" }
            : r
        );
        const newPendingCount = updatedList.filter((r) => r.status !== "done").length;
        return {
          ...prev,
          today_reminders: updatedList,
          today_reminders_count: newPendingCount,
        };
      });
      setAllReminders((prev) =>
        prev.map((r) =>
          r.id === reminderId
            ? { ...r, status: r.status === "done" ? "pending" : "done" }
            : r
        )
      );
      addToast("Reminder updated", "success");
    } catch (err) {
      addToast("Failed to update reminder status.", "danger");
      await loadOverview(true);
    }
  };

  const handleCreateQuickTask = async (formData) => {
    setSavingTask(true);
    try {
      await reminderService.createReminder(formData);
      addToast("Task scheduled", "success");
      setIsTaskModalOpen(false);
      await loadOverview(true);
    } catch (err) {
      addToast("Failed to create task.", "danger");
    } finally {
      setSavingTask(false);
    }
  };

  const focusAssistant = () => {
    if (aiInputRef.current) {
      aiInputRef.current.scrollIntoView({ behavior: "smooth", block: "center" });
      setTimeout(() => aiInputRef.current?.focus(), 150);
    }
  };

  if (loading) {
    return <DashboardSkeleton />;
  }

  if (error && !overview) {
    return (
      <div className="p-8 text-center bg-surface-light dark:bg-surface-dark border border-edge-light dark:border-edge-dark rounded-card-lg max-w-md mx-auto my-12 space-y-4 shadow-card">
        <div className="w-11 h-11 rounded-full bg-red-50 dark:bg-red-950/40 text-status-danger border border-red-200 dark:border-red-800/40 flex items-center justify-center mx-auto">
          <AlertTriangle className="w-5 h-5 stroke-[1.8]" />
        </div>
        <div>
          <h3 className="text-base font-semibold text-ink-primary dark:text-stone-100">
            Dashboard Unavailable
          </h3>
          <p className="text-xs text-ink-secondary dark:text-stone-400 mt-1">
            {error}
          </p>
        </div>
        <Button
          variant="primary"
          size="sm"
          onClick={() => loadOverview()}
          className="mx-auto"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Retry Connection</span>
        </Button>
      </div>
    );
  }

  const dueRemindersCount =
    overview?.today_reminders?.filter((r) => r.status === "pending").length || 0;

  return (
    <div className="space-y-7">
      {/* 1. Editorial Top Header */}
      <DashboardHeader
        currentTime={overview?.current_time_dhaka}
        dueCount={dueRemindersCount}
        shoppingCount={overview?.shopping_lists_count || 0}
        studyCount={overview?.study_sessions_count || 0}
        onNavigateTab={onNavigateTab}
      />

      {/* 2. Quick Actions Strip + Unified Overview Band */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-muted dark:text-stone-400 mr-1">
            Quick actions
          </span>

          <Button
            variant="primary"
            size="sm"
            onClick={() => setIsTaskModalOpen(true)}
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add task</span>
          </Button>

          <Button
            variant="secondary"
            size="sm"
            onClick={() => setIsSmartReminderOpen(true)}
          >
            <BellPlus className="w-3.5 h-3.5 text-forest-700 dark:text-forest-300" />
            <span>Create reminder</span>
          </Button>

          <Button
            variant="secondary"
            size="sm"
            onClick={() => onNavigateTab("reminders")}
          >
            <CalendarRange className="w-3.5 h-3.5 text-ochre-600 dark:text-ochre-200" />
            <span>Plan my day</span>
          </Button>

          <Button
            variant="ghost"
            size="sm"
            onClick={focusAssistant}
          >
            <MessageSquare className="w-3.5 h-3.5 text-forest-700 dark:text-forest-300" />
            <span>Ask AI Assistant</span>
          </Button>
        </div>

        <MetricsGrid
          overview={overview}
          allReminders={allReminders}
          onNavigateTab={onNavigateTab}
        />
      </div>

      {/* 3. Asymmetric Two-Column Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left Primary Column: AI Companion + Daily Schedule Timeline */}
        <div className="lg:col-span-7 space-y-8">
          <HeroAIAssistant
            onExecuteCommand={handleExecuteCommand}
            loading={commandLoading}
            feedback={commandFeedback}
            onNavigateTab={onNavigateTab}
            inputRef={aiInputRef}
          />

          <UpcomingRemindersCard
            reminders={overview?.today_reminders || []}
            allReminders={allReminders}
            onToggleReminder={handleToggleReminder}
            onNavigateTab={onNavigateTab}
            onOpenNewReminder={() => setIsTaskModalOpen(true)}
          />
        </div>

        {/* Right Rail: Assistant Briefing + Productivity Analytics + Activity Feed */}
        <div className="lg:col-span-5 space-y-7">
          <WeeklyActivityCard
            allReminders={allReminders}
            shoppingLists={allShoppingLists.length > 0 ? allShoppingLists : overview?.active_shopping_lists || []}
            studySessions={allStudySessions.length > 0 ? allStudySessions : overview?.recent_study_sessions || []}
            activities={overview?.recent_activities || []}
            onNavigateTab={onNavigateTab}
          />

          <RecentActivityCard
            activities={overview?.recent_activities || []}
          />
        </div>
      </div>

      {/* 4. Bottom Split Ledger (Shopping & Study) */}
      <ActiveModulesGrid
        shoppingLists={overview?.active_shopping_lists || []}
        studySessions={overview?.recent_study_sessions || []}
        onNavigateTab={onNavigateTab}
      />

      {/* Quick Task Modal */}
      <ReminderFormModal
        isOpen={isTaskModalOpen}
        onClose={() => setIsTaskModalOpen(false)}
        onSave={handleCreateQuickTask}
        loading={savingTask}
      />

      {/* Smart Reminder Modal */}
      <SmartReminderModal
        isOpen={isSmartReminderOpen}
        onClose={() => setIsSmartReminderOpen(false)}
        onSuccess={() => loadOverview(true)}
      />
    </div>
  );
}
