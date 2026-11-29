import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from "react";
import { reminderService } from "../services/reminderService";
import { useAuth } from "./AuthContext";
import { useToast } from "../components/common/Toast";

const NotificationContext = createContext(null);

function playNotificationChime() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const now = ctx.currentTime;

    const notes = [587.33, 880]; // D5 -> A5 calm chime
    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now + idx * 0.12);
      gain.gain.setValueAtTime(0.001, now + idx * 0.12);
      gain.gain.exponentialRampToValueAtTime(0.08, now + idx * 0.12 + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.12 + 0.28);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + idx * 0.12);
      osc.stop(now + idx * 0.12 + 0.3);
    });

    setTimeout(() => {
      if (ctx.state !== "closed") {
        ctx.close().catch(() => {});
      }
    }, 1000);
  } catch (e) {
    // Ignore audio restriction if user hasn't interacted yet
  }
}

export function NotificationProvider({ children }) {
  const { isAuthenticated } = useAuth();
  const { addToast } = useToast();
  const [permission, setPermission] = useState(() => {
    return typeof window !== "undefined" && "Notification" in window
      ? Notification.permission
      : "denied";
  });
  const [dueAlerts, setDueAlerts] = useState([]);
  const seenKeysRef = useRef(new Set());
  const isMountedRef = useRef(true);

  const requestPermission = useCallback(async () => {
    if (typeof window !== "undefined" && "Notification" in window) {
      try {
        const res = await Notification.requestPermission();
        setPermission(res);
        return res;
      } catch (err) {
        return "denied";
      }
    }
    return "denied";
  }, []);

  const dismissAlert = useCallback((reminderId) => {
    setDueAlerts((prev) => prev.filter((item) => item.id !== reminderId));
  }, []);

  const markAlertDone = useCallback(
    async (reminderId) => {
      try {
        await reminderService.toggleReminder(reminderId);
        setDueAlerts((prev) => prev.filter((item) => item.id !== reminderId));
        addToast("Reminder marked as done", "success");
      } catch (err) {
        addToast("Failed to update reminder.", "danger");
      }
    },
    [addToast]
  );

  const triggerAlerts = useCallback(
    (dueReminders) => {
      if (!dueReminders || dueReminders.length === 0) return;

      const freshReminders = dueReminders.filter((r) => {
        const key = `${r.id}-${r.updated_at || r.due_date + r.due_time}`;
        if (seenKeysRef.current.has(key)) return false;
        seenKeysRef.current.add(key);
        return true;
      });

      if (freshReminders.length === 0) return;

      playNotificationChime();

      setDueAlerts((prev) => {
        const existingIds = new Set(prev.map((p) => p.id));
        const merged = [...prev];
        freshReminders.forEach((r) => {
          if (!existingIds.has(r.id)) {
            merged.unshift(r);
          }
        });
        return merged;
      });

      freshReminders.forEach((r) => {
        addToast(`Reminder due: ${r.title}`, "info", 8000);

        if (
          typeof window !== "undefined" &&
          "Notification" in window &&
          Notification.permission === "granted"
        ) {
          try {
            const n = new Notification(`Reminder: ${r.title}`, {
              body: `Scheduled for ${r.due_time?.substring(0, 5) || r.due_time} (Asia/Dhaka)`,
              tag: `reminder-${r.id}`,
            });
            n.onclick = () => {
              window.focus();
              n.close();
            };
          } catch (e) {
            // Ignore browser notification restriction error
          }
        }
      });
    },
    [addToast]
  );

  useEffect(() => {
    isMountedRef.current = true;
    if (!isAuthenticated) {
      setDueAlerts([]);
      seenKeysRef.current.clear();
      return;
    }

    let cancelled = false;

    const checkDue = async () => {
      if (cancelled || !isMountedRef.current) return;
      try {
        const dueReminders = await reminderService.getDueNotifications();
        if (!cancelled && isMountedRef.current && dueReminders && dueReminders.length > 0) {
          triggerAlerts(dueReminders);
        }
      } catch (err) {
        // Silent catch for background polling
      }
    };

    // Defer initial check slightly so React StrictMode's discarded first mount
    // does not consume /due-notifications before the live mount attaches.
    const initialTimer = setTimeout(checkDue, 350);
    const interval = setInterval(checkDue, 10000);

    const handleRemindersUpdated = () => {
      setTimeout(checkDue, 250);
    };
    const handleVisibilityChange = () => {
      if (document.visibilityState === "visible") {
        checkDue();
      }
    };

    window.addEventListener("reminders-updated", handleRemindersUpdated);
    document.addEventListener("visibilitychange", handleVisibilityChange);

    return () => {
      cancelled = true;
      isMountedRef.current = false;
      clearTimeout(initialTimer);
      clearInterval(interval);
      window.removeEventListener("reminders-updated", handleRemindersUpdated);
      document.removeEventListener("visibilitychange", handleVisibilityChange);
    };
  }, [isAuthenticated, triggerAlerts]);

  return (
    <NotificationContext.Provider
      value={{ permission, requestPermission, dueAlerts, dismissAlert, markAlertDone }}
    >
      {children}
    </NotificationContext.Provider>
  );
}

export function useNotifications() {
  const context = useContext(NotificationContext);
  if (!context) {
    throw new Error("useNotifications must be used within a NotificationProvider");
  }
  return context;
}
