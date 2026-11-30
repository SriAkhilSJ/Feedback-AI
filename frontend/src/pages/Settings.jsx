import React, { useState } from 'react';
import {
  Settings as SettingsIcon,
  Shield,
  Key,
  Bell,
  Users,
  Database,
  UserPlus,
  Trash2,
  CheckCircle2,
  ShieldCheck,
  AlertCircle
} from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { useAuth } from '../context/AuthContext';

export default function Settings() {
  const { currentWorkspace, members, addMember, updateMemberRole, removeMember } = useWorkspace();
  const { user, isSupabaseConfigured } = useAuth();
  const [workspaceName, setWorkspaceName] = useState(currentWorkspace?.name || '');
  const [savedName, setSavedName] = useState('');
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('analyst');
  const [inviteSuccess, setInviteSuccess] = useState(false);
  const [inviteNotice, setInviteNotice] = useState('');
  const [activeTab, setActiveTab] = useState('members'); // 'members', 'general', 'database'
  const canManageMembers = ['owner', 'admin'].includes(currentWorkspace?.role);

  const handleInvite = (e) => {
    e.preventDefault();
    // There is no invite route in v1 (U3 deferred it on 2026-11-29), so this form
    // does not pretend to add anyone: it says so instead of showing a success it
    // did not earn.
    setInviteSuccess(false);
    setInviteNotice(
      'Invitations are not part of this release. Roles and removal apply to people already in the workspace.',
    );
  };

  // The workspace arrives asynchronously; render the page and let the fields fill in
  // rather than dereferencing undefined on the first pass.
  if (!currentWorkspace) {
    return (
      <div className="max-w-5xl">
        <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
          Workspace settings
        </h1>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
          Loading your workspace…
        </p>
      </div>
    );
  }

  const handleRename = (event) => {
    event.preventDefault();
    // Renaming a workspace has no route in v1, so the form says so instead of
    // reporting a save that never happened.
    setSavedName(
      'Renaming a workspace is not available in this release. The name is fixed at creation.',
    );
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="pb-2 border-b border-slate-200 dark:border-slate-800">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
          Workspace & Access Control
        </h1>
        <p className="text-xs text-slate-500">
          Manage workspace members, role-based security policies, and Supabase database infrastructure
        </p>
      </div>

      {/* Settings Navigation Tabs */}
      <div className="flex border-b border-slate-200 dark:border-slate-800 space-x-6 text-xs font-semibold">
        <button
          onClick={() => setActiveTab('members')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition-all ${
            activeTab === 'members'
              ? 'border-brand-600 text-brand-600 dark:text-brand-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
          }`}
        >
          <Users className="w-4 h-4" />
          <span>Team Members & Roles</span>
        </button>
        <button
          onClick={() => setActiveTab('general')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition-all ${
            activeTab === 'general'
              ? 'border-brand-600 text-brand-600 dark:text-brand-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
          }`}
        >
          <SettingsIcon className="w-4 h-4" />
          <span>Workspace General</span>
        </button>
        <button
          onClick={() => setActiveTab('database')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition-all ${
            activeTab === 'database'
              ? 'border-brand-600 text-brand-600 dark:text-brand-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
          }`}
        >
          <Database className="w-4 h-4" />
          <span>Supabase Infrastructure</span>
        </button>
      </div>

      {/* Tab 1: Members & Access Control */}
      {activeTab === 'members' && (
        <div className="space-y-6">
          {/* Invite Box - owner and admin only */}
          {!canManageMembers ? (
            <div className="rounded-xl border border-slate-200 bg-white p-5 text-xs text-slate-600 shadow-sm dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
              Only an owner or an admin can invite people to this workspace.
            </div>
          ) : null}
          {canManageMembers ? (
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm">
            <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-1">
              Invite member to {currentWorkspace.name}
            </h2>
            <p className="text-xs text-slate-500 mb-4">
              Workspace data is completely isolated. Invited users can only access feedback within this workspace.
            </p>
            <form onSubmit={handleInvite} className="flex flex-col sm:flex-row gap-3">
              <input
                type="email"
                required
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="colleague@organization.com"
                className="flex-1 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl px-3.5 py-2 text-xs focus:outline-none focus:border-brand-500"
              />
              <select
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value)}
                className="bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 text-xs font-medium focus:outline-none focus:border-brand-500"
              >
                <option value="owner">Owner (Full admin & billing)</option>
                <option value="admin">Admin (Manage data & users)</option>
                <option value="analyst">Analyst (Upload & run AI analysis)</option>
                <option value="viewer">Viewer (Read-only reports)</option>
              </select>
              <button
                type="submit"
                className="px-4 py-2 rounded-xl text-xs font-semibold bg-brand-600 hover:bg-brand-700 text-white shadow-sm flex items-center justify-center gap-1.5 transition-all"
              >
                <UserPlus className="w-3.5 h-3.5" />
                <span>Send Invite</span>
              </button>
            </form>

            {inviteSuccess && (
              <div className="mt-3 p-2.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4" />
                <span>Invitation sent successfully. Workspace access role granted.</span>
              </div>
            )}

            {inviteNotice && (
              <p className="mt-3 rounded-lg bg-slate-100 p-2.5 text-xs text-slate-700 dark:bg-slate-900 dark:text-slate-300" role="status">
                {inviteNotice}
              </p>
            )}
          </div>
          ) : null}

          {/* Members Table */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <h3 className="text-xs font-bold text-slate-900 dark:text-white uppercase tracking-wider">
                Current Workspace Members ({members.length})
              </h3>
              <span className="text-[11px] text-slate-500">Row Level Security Enforced</span>
            </div>
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 font-semibold text-slate-600 dark:text-slate-300">
                  <th className="py-3 px-4">User</th>
                  <th className="py-3 px-4">Role</th>
                  <th className="py-3 px-4">Date Joined</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                {members.map((m) => (
                  <tr key={m.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/40">
                    <td className="py-3 px-4">
                      <div className="font-semibold text-slate-900 dark:text-white">{m.fullName}</div>
                      <div className="text-[11px] text-slate-400">{m.email}</div>
                    </td>
                    <td className="py-3 px-4">
                      <select
                        value={m.role}
                        onChange={(e) => updateMemberRole(m.id, e.target.value)}
                        className="bg-slate-100 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg px-2 py-1 text-xs font-semibold capitalize focus:outline-none"
                      >
                        <option value="owner">Owner</option>
                        <option value="admin">Admin</option>
                        <option value="analyst">Analyst</option>
                        <option value="viewer">Viewer</option>
                      </select>
                    </td>
                    <td className="py-3 px-4 text-slate-500">{m.joinedAt}</td>
                    <td className="py-3 px-4 text-right">
                      {m.role !== 'owner' && (
                        <button
                          onClick={() => removeMember(m.id)}
                          className="text-slate-400 hover:text-rose-500 p-1 transition-colors"
                          title="Revoke access"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Workspace General */}
      {activeTab === 'general' && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">Workspace Configuration</h2>
          <div className="space-y-3 max-w-lg">
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
                Workspace Name
              </label>
              <input
                type="text"
                value={workspaceName}
                onChange={(e) => setWorkspaceName(e.target.value)}
                className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl px-3.5 py-2 text-xs focus:outline-none focus:border-brand-500"
              />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
                Workspace Slug / URL Identifier
              </label>
              <input
                type="text"
                readOnly
                value={currentWorkspace.slug || ''}
                className="w-full bg-slate-100 dark:bg-slate-800 text-slate-500 font-mono border border-slate-300 dark:border-slate-700 rounded-xl px-3.5 py-2 text-xs"
              />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
                Workspace Description
              </label>
              <textarea
                rows={3}
                defaultValue={currentWorkspace.description || ''}
                className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl px-3.5 py-2 text-xs focus:outline-none focus:border-brand-500"
              />
            </div>
            <button className="px-4 py-2 rounded-xl text-xs font-semibold bg-brand-600 text-white hover:bg-brand-700">
              Save Changes
            </button>
          </div>
        </div>
      )}

      {/* Tab 3: Supabase Infrastructure */}
      {activeTab === 'database' && (
        <div className="space-y-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm space-y-3">
            <div className="flex items-center gap-2">
              <Database className="w-4 h-4 text-brand-500" />
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">Supabase Cloud Infrastructure</h2>
            </div>
            <p className="text-xs text-slate-500">
              Connection Status:{' '}
              {isSupabaseConfigured ? (
                <span className="text-emerald-500 font-semibold">Live Connected to Supabase</span>
              ) : (
                <span className="text-amber-500 font-semibold">
                  Local Dev / Resilient Offline Mode (Configure .env for cloud sync)
                </span>
              )}
            </p>
            <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800 text-[11px] font-mono text-slate-600 dark:text-slate-400">
              Database schema ready: backend/database/supabase_schema.sql (11 tables with pgvector & RLS)
            </div>
          </div>

          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm space-y-3">
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">File & Privacy Storage Policy</h2>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Per strict privacy policies, uploaded CSV and Excel files are processed in backend memory temporarily and not permanently stored as raw files by default. Analysed structured feedback records and vector embeddings are securely stored in Supabase PostgreSQL under tenant-isolated workspace boundaries.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
