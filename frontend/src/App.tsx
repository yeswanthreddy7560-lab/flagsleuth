import type { ReactNode } from "react";
import {
  Navigate,
  Route,
  Routes,
  useLocation
} from "react-router-dom";
import { useAuth } from "./auth/AuthContext";
import { Layout } from "./components/Layout";
import { LoadingState } from "./components/ui";
import { ApprovalPage } from "./pages/ApprovalPage";
import { FindingsPage } from "./pages/FindingsPage";
import { LoginPage } from "./pages/LoginPage";
import { NewInvestigationPage } from "./pages/NewInvestigationPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { TimelinePage } from "./pages/TimelinePage";
import { WorkspacePage } from "./pages/WorkspacePage";

function SessionLoading() {
  return (
    <div className="flex min-h-screen items-center justify-center">
      <LoadingState label="Checking session" />
    </div>
  );
}

function Protected({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) return <SessionLoading />;
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  return <>{children}</>;
}

function LoginRoute() {
  const { user, loading } = useAuth();
  if (loading) return <SessionLoading />;
  if (user) return <Navigate to="/" replace />;
  return <LoginPage />;
}

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginRoute />} />
      <Route
        path="/"
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<WorkspacePage />} />
        <Route path="investigations/new" element={<NewInvestigationPage />} />
        <Route path="investigations/:investigationId" element={<TimelinePage />} />
        <Route
          path="investigations/:investigationId/findings"
          element={<FindingsPage />}
        />
        <Route
          path="investigations/:investigationId/approval"
          element={<ApprovalPage />}
        />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
