import { lazy, Suspense } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "@/context/AuthContext";
import { LoadingScreen, ProtectedRoute } from "@/components/ProtectedRoute";
import { HomePage } from "@/pages/Home";

// Each page loads when it is opened. A worker on a phone does not need the charts of the admin.
const AdminDashboard = lazy(() => import("@/pages/Admin").then((m) => ({ default: m.AdminDashboard })));
const AdminComplaintsPage = lazy(() => import("@/pages/Admin/Complaints").then((m) => ({ default: m.AdminComplaintsPage })));
const AdminUrgentPage = lazy(() => import("@/pages/Admin/Urgent").then((m) => ({ default: m.AdminUrgentPage })));
const AdminUsersPage = lazy(() => import("@/pages/Admin/Users").then((m) => ({ default: m.AdminUsersPage })));
const AdminApprovalsPage = lazy(() => import("@/pages/Admin/Approvals").then((m) => ({ default: m.AdminApprovalsPage })));
const AdminAnalyticsPage = lazy(() => import("@/pages/Admin/Analytics").then((m) => ({ default: m.AdminAnalyticsPage })));
const AdminLayout = lazy(() => import("@/pages/Admin/layout").then((m) => ({ default: m.AdminLayout })));
const VendorLayout = lazy(() => import("@/pages/Vendor/layout").then((m) => ({ default: m.VendorLayout })));
const VendorDashboard = lazy(() => import("@/pages/Vendor").then((m) => ({ default: m.VendorDashboard })));
const VendorComplaintsPage = lazy(() => import("@/pages/Vendor/Complaints").then((m) => ({ default: m.VendorComplaintsPage })));
const VendorCasePreviewPage = lazy(() => import("@/pages/Vendor/CasePreview").then((m) => ({ default: m.VendorCasePreviewPage })));
const SubmitPage = lazy(() => import("@/pages/Submit").then((m) => ({ default: m.SubmitPage })));
const TrackPage = lazy(() => import("@/pages/Track").then((m) => ({ default: m.TrackPage })));
const LoginPage = lazy(() => import("@/pages/Login").then((m) => ({ default: m.LoginPage })));

export default function App() {
  return (
    <AuthProvider>
      <Suspense fallback={<LoadingScreen />}>
      <Routes>
        {/* Public */}
        <Route path="/" element={<HomePage />} />
        <Route path="/submit" element={<SubmitPage />} />
        <Route path="/track/:token" element={<TrackPage />} />
        <Route path="/login" element={<LoginPage />} />

        {/* Admin */}
        <Route
          path="/admin"
          element={
            <ProtectedRoute allowedRoles={["admin", "superadmin"]}>
              <AdminLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<AdminDashboard />} />
          <Route path="complaints" element={<AdminComplaintsPage />} />
          <Route path="complaints/urgent" element={<AdminUrgentPage />} />
          <Route path="users" element={<AdminUsersPage />} />
          <Route path="approvals" element={<AdminApprovalsPage />} />
          <Route path="analytics" element={<AdminAnalyticsPage />} />
        </Route>

        {/* Vendor — case preview (device token, no full auth gate) */}
        <Route path="/vendor/case/:caseId" element={<VendorCasePreviewPage />} />

        {/* Vendor */}
        <Route
          path="/vendor"
          element={
            <ProtectedRoute allowedRoles={["vendor"]}>
              <VendorLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<VendorDashboard />} />
          <Route path="complaints" element={<VendorComplaintsPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      </Suspense>
    </AuthProvider>
  );
}
