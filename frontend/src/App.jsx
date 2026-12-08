import React, { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { I18nProvider } from "./context/I18nContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./components/common/Toast";
import { NotificationProvider } from "./context/NotificationContext";
import { AppLayout } from "./components/layout/AppLayout";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ShoppingPage } from "./pages/ShoppingPage";
import { RemindersPage } from "./pages/RemindersPage";
import { StudyPage } from "./pages/StudyPage";
import { StoragePage } from "./pages/StoragePage";
import { MapPage } from "./pages/MapPage";
import { AIAssistantPage } from "./pages/AIAssistantPage";
import { ProfilePage } from "./pages/ProfilePage";
import { AuditLogPage } from "./pages/AuditLogPage";
import { SettingsPage } from "./pages/SettingsPage";

function MainContent() {
  const { isAuthenticated, loading } = useAuth();
  const [authView, setAuthView] = useState("login"); // "login" | "register"
  const [currentTab, setCurrentTab] = useState("dashboard");

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-page-light dark:bg-page-dark text-ink-secondary text-xs">
        Loading workspace...
      </div>
    );
  }

  if (!isAuthenticated) {
    return authView === "login" ? (
      <LoginPage onNavigateRegister={() => setAuthView("register")} />
    ) : (
      <RegisterPage onNavigateLogin={() => setAuthView("login")} />
    );
  }

  return (
    <AppLayout currentTab={currentTab} onSelectTab={setCurrentTab}>
      <AnimatePresence mode="wait">
        <motion.div
          key={currentTab}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -4 }}
          transition={{ duration: 0.16, ease: "easeOut" }}
        >
          {currentTab === "dashboard" && (
            <DashboardPage onNavigateTab={(tab) => setCurrentTab(tab)} />
          )}
          {currentTab === "shopping" && <ShoppingPage />}
          {currentTab === "reminders" && <RemindersPage />}
          {currentTab === "study" && <StudyPage />}
          {currentTab === "storage" && <StoragePage />}
          {currentTab === "map" && <MapPage />}
          {currentTab === "ai" && <AIAssistantPage onNavigateTab={(tab) => setCurrentTab(tab)} />}
          {currentTab === "profile" && <ProfilePage onNavigateTab={(tab) => setCurrentTab(tab)} />}
          {currentTab === "audit" && <AuditLogPage />}
          {currentTab === "settings" && <SettingsPage />}
        </motion.div>
      </AnimatePresence>
    </AppLayout>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <I18nProvider>
        <AuthProvider>
          <ToastProvider>
            <NotificationProvider>
              <MainContent />
            </NotificationProvider>
          </ToastProvider>
        </AuthProvider>
      </I18nProvider>
    </ThemeProvider>
  );
}
