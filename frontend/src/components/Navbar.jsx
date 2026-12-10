import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Bell,
  Search,
  User,
  LogOut,
  Sparkles,
  ExternalLink,
  PlusCircle,
  ShieldCheck,
  Menu
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { useApiHealth } from '../hooks/useApiHealth';

export default function Navbar({ onOpenMenu = () => {} }) {
  const { user, logout, isSupabaseConfigured } = useAuth();
  const { currentWorkspace } = useWorkspace();
  const [showProfileMenu, setShowProfileMenu] = useState(false);
  const health = useApiHealth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/signin');
  };

  return (
    <header className="h-16 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border-b border-slate-200/80 dark:border-slate-800 sticky top-0 z-20 px-6 flex items-center justify-between">
      {/* Left: the menu button below lg, then the active context */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMenu}
          aria-label="Open the menu"
          className="rounded-md border border-slate-200 p-1.5 text-slate-700 lg:hidden dark:border-slate-700 dark:text-slate-200"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
          <span className="font-semibold text-slate-800 dark:text-slate-200">
            {currentWorkspace?.name || 'Workspace'}
          </span>
          <span>/</span>
          {/* No role, no badge: claiming "OWNER" with no workspace is a permission
              the account may not have. */}
          {currentWorkspace?.role ? (
            <span className="rounded-full border border-brand-200/60 bg-brand-50 px-2 py-0.5 text-[10px] font-semibold text-brand-700 dark:border-brand-800/40 dark:bg-brand-950/60 dark:text-brand-300">
              {currentWorkspace.role.toUpperCase()}
            </span>
          ) : null}
        </div>
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-3">
        {/* Quick Direct Feedback Action */}
        {/* Starting an analysis is a write. A member cannot do it, so the button is
            not offered rather than failing at the server. */}
        {['owner', 'admin', 'analyst'].includes(currentWorkspace?.role) ? (
          <button
            onClick={() => navigate('/dashboard/upload')}
            className="flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition-all hover:bg-brand-700"
          >
            <PlusCircle className="w-3.5 h-3.5" />
            <span>Run Analysis</span>
          </button>
        ) : null}

        {/* API status: what /health answered, not whether a key exists. */}
        <div
          title={
            health.status === 'healthy'
              ? 'The API answered /health and reported its database connected'
              : health.status === 'degraded'
                ? 'The API answered /health but reported a degraded dependency'
                : health.status === 'offline'
                  ? 'The API could not be reached'
                  : health.status === 'waking'
                    ? 'The API is starting up; a free host sleeps when idle'
                    : 'Checking the API'
          }
          className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700"
          role="status"
        >
          <ShieldCheck
            className={`w-3.5 h-3.5 ${
              health.status === 'healthy'
                ? 'text-emerald-500'
                : health.status === 'degraded'
                  ? 'text-amber-500'
                  : health.status === 'offline'
                    ? 'text-rose-500'
                    : health.status === 'waking'
                      ? 'text-amber-500'
                      : 'text-slate-400'
            }`}
          />
          <span>
            {health.status === 'healthy'
              ? 'API healthy'
              : health.status === 'degraded'
                ? 'API degraded'
                : health.status === 'offline'
                  ? 'API unreachable'
                  : health.status === 'waking'
                    ? 'API waking…'
                    : 'Checking API…'}
          </span>
        </div>

        {/* Profile Dropdown */}
        <div className="relative">
          <button
            onClick={() => setShowProfileMenu(!showProfileMenu)}
            aria-label="User Profile Menu"
            className="w-8 h-8 rounded-full bg-gradient-to-tr from-brand-500 to-indigo-600 text-white flex items-center justify-center font-bold text-xs ring-2 ring-brand-200 dark:ring-brand-900 focus:outline-none"
          >
            {user?.email?.charAt(0).toUpperCase() || 'U'}
          </button>

          {showProfileMenu && (
            <div className="absolute right-0 mt-2 w-56 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xl py-2 z-50 text-xs">
              <div className="px-4 py-2 border-b border-slate-100 dark:border-slate-800">
                <p className="font-semibold text-slate-900 dark:text-white truncate">
                  {user?.user_metadata?.full_name || user?.email?.split('@')[0] || 'You'}
                </p>
                <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                  {user?.email || ''}
                </p>
              </div>
              <button
                onClick={() => {
                  setShowProfileMenu(false);
                  navigate('/dashboard/settings');
                }}
                className="w-full text-left px-4 py-2 hover:bg-slate-50 dark:hover:bg-slate-800/60 text-slate-700 dark:text-slate-300 flex items-center gap-2"
              >
                <User className="w-3.5 h-3.5 text-slate-400" />
                <span>Account Settings</span>
              </button>
              <button
                onClick={handleLogout}
                className="w-full text-left px-4 py-2 hover:bg-rose-50 dark:hover:bg-rose-950/30 text-rose-600 dark:text-rose-400 flex items-center gap-2 border-t border-slate-100 dark:border-slate-800 mt-1"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Log Out</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
