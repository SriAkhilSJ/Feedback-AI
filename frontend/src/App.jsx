import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { WorkspaceProvider } from './context/WorkspaceContext';

import DashboardLayout from './layouts/DashboardLayout';
import Landing from './pages/Landing';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import UploadDatasets from './pages/UploadDatasets';
import Integrations from './pages/Integrations';
import FeedbackCollection from './pages/FeedbackCollection';
import FeedbackAnalysis from './pages/FeedbackAnalysis';
import IssueDetection from './pages/IssueDetection';
import TrendAnalysis from './pages/TrendAnalysis';
import Recommendations from './pages/Recommendations';
import Chatbot from './pages/Chatbot';
import Reports from './pages/Reports';
import DatasetHistory from './pages/DatasetHistory';
import Settings from './pages/Settings';

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center text-slate-400 text-xs">
        <div className="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mb-3"></div>
        <span>Initializing Workspace Environment...</span>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <WorkspaceProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Marketing Landing & Auth */}
            <Route path="/" element={<Landing />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />

            {/* Authenticated & Protected Workspace Dashboard */}
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<Dashboard />} />
              <Route path="collect" element={<FeedbackCollection />} />
              <Route path="upload" element={<UploadDatasets />} />
              <Route path="integrations" element={<Integrations />} />
              <Route path="analysis" element={<FeedbackAnalysis />} />
              <Route path="issues" element={<IssueDetection />} />
              <Route path="trends" element={<TrendAnalysis />} />
              <Route path="recommendations" element={<Recommendations />} />
              <Route path="chatbot" element={<Chatbot />} />
              <Route path="reports" element={<Reports />} />
              <Route path="datasets" element={<DatasetHistory />} />
              <Route path="settings" element={<Settings />} />
            </Route>

            {/* Fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </WorkspaceProvider>
    </AuthProvider>
  );
}
