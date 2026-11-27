import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  MessageSquarePlus,
  UploadCloud,
  Globe2,
  PieChart,
  AlertTriangle,
  TrendingUp,
  Lightbulb,
  Bot,
  FileBarChart2,
  Database,
  Settings,
  ChevronDown,
  Building2,
  Sparkles,
  PlusCircle,
  X
} from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';

const NAV_ITEMS = [
  { label: 'Overview', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Collect Feedback', path: '/dashboard/collect', icon: MessageSquarePlus },
  { label: 'Upload Datasets', path: '/dashboard/upload', icon: UploadCloud },
  { label: 'Website Integrations', path: '/dashboard/integrations', icon: Globe2 },
  { label: 'Feedback Analysis', path: '/dashboard/analysis', icon: PieChart },
  { label: 'Issue Detection', path: '/dashboard/issues', icon: AlertTriangle },
  { label: 'Trend Analysis', path: '/dashboard/trends', icon: TrendingUp },
  { label: 'AI Recommendations', path: '/dashboard/recommendations', icon: Lightbulb },
  { label: 'AI Chatbot', path: '/dashboard/chatbot', icon: Bot, badge: 'RAG' },
  { label: 'Reports', path: '/dashboard/reports', icon: FileBarChart2 },
  { label: 'Dataset History', path: '/dashboard/datasets', icon: Database },
  { label: 'Settings', path: '/dashboard/settings', icon: Settings },
];

export default function Sidebar() {
  const { workspaces, currentWorkspace, selectWorkspace, createWorkspace } = useWorkspace();
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newWsName, setNewWsName] = useState('');
  const [newWsDesc, setNewWsDesc] = useState('');

  const handleCreateWorkspace = (e) => {
    e.preventDefault();
    if (!newWsName.trim()) return;
    createWorkspace(newWsName, newWsDesc);
    setNewWsName('');
    setNewWsDesc('');
    setShowCreateModal(false);
  };

  return (
    <>
      <aside className="w-64 bg-slate-900 border-r border-slate-800 flex flex-col h-screen fixed left-0 top-0 text-slate-300 z-30 select-none">
        {/* Brand Header */}
        <div className="h-16 px-5 flex items-center gap-3 border-b border-slate-800 bg-slate-950/40">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-brand-600 to-indigo-500 flex items-center justify-center text-white shadow-glow">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <span className="font-bold text-white text-sm tracking-tight block">AI Feedback Intel</span>
            <span className="text-[10px] text-brand-400 font-medium uppercase tracking-wider block">Lunetron Enterprise</span>
          </div>
        </div>

        {/* Workspace Selector */}
        <div className="p-3 border-b border-slate-800">
          <div className="flex items-center justify-between px-2 mb-1">
            <label className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider block">
              Active Workspace
            </label>
            <button
              onClick={() => setShowCreateModal(true)}
              className="text-[10px] text-brand-400 hover:text-brand-300 font-medium flex items-center gap-1"
              title="Create new workspace"
            >
              <PlusCircle className="w-3 h-3" />
              <span>New</span>
            </button>
          </div>
          <div className="relative">
            <select
              value={currentWorkspace?.id}
              onChange={(e) => {
                const ws = workspaces.find((w) => w.id === e.target.value);
                if (ws) selectWorkspace(ws);
              }}
              aria-label="Active Workspace"
              className="w-full appearance-none bg-slate-800/90 text-slate-200 text-xs rounded-lg px-3 py-2 pr-8 border border-slate-700/80 focus:outline-none focus:border-brand-500 font-medium cursor-pointer transition-colors"
            >
              {workspaces.map((ws) => (
                <option key={ws.id} value={ws.id} className="bg-slate-900 text-white">
                  {ws.name}
                </option>
              ))}
            </select>
            <ChevronDown className="w-4 h-4 text-slate-400 absolute right-2.5 top-2.5 pointer-events-none" />
          </div>
        </div>

        {/* Navigation List */}
        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/dashboard'}
                className={({ isActive }) =>
                  `flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all duration-150 ${
                    isActive
                      ? 'bg-brand-600/20 text-brand-300 border border-brand-500/30 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                  }`
                }
              >
                <div className="flex items-center gap-2.5">
                  <Icon className="w-4 h-4" />
                  <span>{item.label}</span>
                </div>
                {item.badge && (
                  <span className="px-1.5 py-0.5 text-[9px] font-bold rounded bg-brand-500/20 text-brand-300 border border-brand-500/30">
                    {item.badge}
                  </span>
                )}
              </NavLink>
            );
          })}
        </nav>

        {/* System Status Footer */}
        <div className="p-3 border-t border-slate-800 bg-slate-950/40 text-[11px] flex items-center justify-between text-slate-400">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
            <span>AI Engine Online</span>
          </div>
          <span className="text-[10px] text-slate-400">v1.0.0</span>
        </div>
      </aside>

      {/* Modal: Create Workspace */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md p-6 shadow-2xl relative">
            <button
              onClick={() => setShowCreateModal(false)}
              className="absolute right-4 top-4 text-slate-400 hover:text-white"
            >
              <X className="w-4 h-4" />
            </button>
            <div className="flex items-center gap-2.5 mb-4">
              <div className="w-8 h-8 rounded-lg bg-brand-950 border border-brand-800 text-brand-400 flex items-center justify-center">
                <Building2 className="w-4 h-4" />
              </div>
              <h2 className="text-base font-bold text-white">Create Workspace</h2>
            </div>
            <p className="text-xs text-slate-400 mb-4">
              Create an isolated workspace for an educational institution, product division, or corporate department.
            </p>
            <form onSubmit={handleCreateWorkspace} className="space-y-4">
              <div>
                <label className="text-xs font-semibold text-slate-300 block mb-1">
                  Workspace Name *
                </label>
                <input
                  type="text"
                  required
                  value={newWsName}
                  onChange={(e) => setNewWsName(e.target.value)}
                  placeholder="e.g. ABC College Workspace or Apex Business"
                  className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3.5 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-brand-500"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-300 block mb-1">
                  Description
                </label>
                <textarea
                  rows={2}
                  value={newWsDesc}
                  onChange={(e) => setNewWsDesc(e.target.value)}
                  placeholder="Briefly state the feedback focus for this workspace..."
                  className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3.5 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-brand-500"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 rounded-xl text-xs font-medium text-slate-400 hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl text-xs font-semibold bg-brand-600 hover:bg-brand-500 text-white shadow-glow"
                >
                  Create & Launch Workspace
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
