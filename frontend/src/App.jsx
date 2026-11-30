import React, { lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { WorkspaceProvider, useWorkspace } from './context/WorkspaceContext';

import DashboardLayout from './layouts/DashboardLayout';
import SignIn from './pages/SignIn';
import Register from './pages/Register';
import Dashboard from './pages/DashboardNext';
import Team from './pages/Team';
import FeedbackAnalysis from './pages/FeedbackAnalysis';
import UploadDatasets from './pages/UploadDatasets';
import Settings from './pages/Settings';
import ReportPanel from './components/ReportPanel';
import PublicFeedbackForm from './pages/PublicFeedbackForm';
import StateBlock from './components/StateBlock';

// The 3D landing page is its own chunk: a signed-in person never downloads it (NFR13.6).
const Landing = lazy(() => import('./pages/Landing'));

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  const { workspaces, workspacesLoaded } = useWorkspace();

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950">
        <StateBlock state="loading" loadingLabel="Starting your workspace…" minHeight="min-h-screen" />
      </div>
    );
  }

  if (!user) return <Navigate to="/signin" replace />;

  // A freshly registered account has no workspace yet; the sign-in screen is where the
  // create-workspace step lives, so it is the honest destination rather than a
  // dashboard whose first request would answer 403.
  if (workspacesLoaded && Array.isArray(workspaces) && workspaces.length === 0) {
    return <Navigate to="/signin" replace />;
  }

  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <WorkspaceProvider>
        <BrowserRouter>
          <Suspense fallback={<div className="min-h-screen bg-slate-950" />}>
            <Routes>
              <Route path="/" element={<Landing />} />
              <Route path="/signin" element={<SignIn />} />
              {/* The landing links to /login; an old link must not be a dead end. */}
              <Route path="/login" element={<Navigate to="/signin" replace />} />
              <Route path="/register" element={<Register />} />
              {/* No shell, no session: a visitor is not a member (NFR13.11). */}
              <Route path="/f/:slug" element={<PublicFeedbackForm />} />

              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <DashboardLayout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<Dashboard />} />
                <Route path="upload" element={<UploadDatasets />} />
                <Route path="analysis" element={<FeedbackAnalysis />} />
                <Route path="feedback" element={<FeedbackAnalysis />} />
                <Route path="reports" element={<ReportPanel />} />
                <Route path="team" element={<Team />} />
                <Route path="settings" element={<Settings />} />
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </WorkspaceProvider>
    </AuthProvider>
  );
}
