import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Typography } from "./components/ui/Typography";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import { AlertsPage } from "./pages/AlertsPage";
import { CamerasPage } from "./pages/CamerasPage";
import { DashboardPage } from "./pages/DashboardPage";
import { DepartmentsPage } from "./pages/DepartmentsPage";
import { DetectionsPage } from "./pages/DetectionsPage";
import { LoginPage } from "./pages/LoginPage";
import { PersonsPage } from "./pages/PersonsPage";
import { RegisterPersonPage } from "./pages/RegisterPersonPage";
import { SecurityPage } from "./pages/SecurityPage";
import { SettingsPage } from "./pages/SettingsPage";
import type { UserRole } from "./types/api";

const ProtectedRoute: React.FC<{
  allowedRoles?: UserRole[];
  children: React.ReactElement;
}> = ({ allowedRoles, children }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <main className="app-content">
        <Typography variant="body" tone="muted">
          Validating session...
        </Typography>
      </main>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
};

export const App: React.FC = () => (
  <AuthProvider>
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/cameras"
          element={
            <ProtectedRoute>
              <CamerasPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/persons"
          element={
            <ProtectedRoute allowedRoles={["SUPER_ADMIN", "DEPARTMENT_ADMIN"]}>
              <PersonsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/persons/register"
          element={
            <ProtectedRoute allowedRoles={["SUPER_ADMIN", "DEPARTMENT_ADMIN"]}>
              <RegisterPersonPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/departments"
          element={
            <ProtectedRoute allowedRoles={["SUPER_ADMIN", "DEPARTMENT_ADMIN"]}>
              <DepartmentsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/detections"
          element={
            <ProtectedRoute>
              <DetectionsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/alerts"
          element={
            <ProtectedRoute>
              <AlertsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/security"
          element={
            <ProtectedRoute allowedRoles={["SUPER_ADMIN", "SECURITY_OFFICER"]}>
              <SecurityPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/settings"
          element={
            <ProtectedRoute>
              <SettingsPage />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </BrowserRouter>
  </AuthProvider>
);

export default App;
