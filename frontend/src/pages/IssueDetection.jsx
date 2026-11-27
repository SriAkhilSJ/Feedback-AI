import React, { useState, useEffect } from 'react';
import { AlertTriangle, CheckCircle, Clock, TrendingDown, TrendingUp, ShieldAlert, Edit2, Check } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { issuesApi } from '../services/api';

export default function IssueDetection() {
  const { currentWorkspace } = useWorkspace();
  const [issues, setIssues] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editingId, setEditingId] = useState(null);
  const [actionText, setActionText] = useState('');

  const fetchIssues = async () => {
    setLoading(true);
    try {
      const res = await issuesApi.list(currentWorkspace.id);
      setIssues(res.data || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIssues();
  }, [currentWorkspace]);

  const handleStatusChange = async (id, newStatus) => {
    try {
      await issuesApi.update(id, { status: newStatus });
      setIssues(issues.map((i) => (i.id === id ? { ...i, status: newStatus } : i)));
    } catch (err) {
      console.error(err);
    }
  };

  const handleSaveAction = async (id) => {
    try {
      await issuesApi.update(id, { action_taken: actionText });
      setIssues(issues.map((i) => (i.id === id ? { ...i, action_taken: actionText } : i)));
      setEditingId(null);
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-6">
      <div className="pb-2 border-b border-slate-200 dark:border-slate-800">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
          Issue Detection & Resolution Tracking
        </h1>
        <p className="text-xs text-slate-500">
          AI clusters semantically related complaints into trackable issues and monitors if complaint volume drops after actions are taken
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4">
        {issues.map((issue) => (
          <div
            key={issue.id}
            className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm space-y-3"
          >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <span
                  className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                    issue.priority === 'critical'
                      ? 'bg-rose-100 text-rose-800 dark:bg-rose-950/80 dark:text-rose-300'
                      : issue.priority === 'high'
                      ? 'bg-amber-100 text-amber-800 dark:bg-amber-950/80 dark:text-amber-300'
                      : 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {issue.priority} Priority (Severity: {issue.severity}/10)
                </span>
                <span className="text-xs font-semibold text-slate-500">{issue.category}</span>
                <span className="text-xs text-slate-400">• {issue.feedback_count} related complaints</span>
              </div>

              {/* Status Switcher */}
              <div className="flex items-center gap-1.5">
                {['pending', 'in_progress', 'resolved'].map((st) => (
                  <button
                    key={st}
                    onClick={() => handleStatusChange(issue.id, st)}
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold capitalize transition-all ${
                      issue.status === st
                        ? st === 'resolved'
                          ? 'bg-emerald-600 text-white shadow-sm'
                          : st === 'in_progress'
                          ? 'bg-amber-500 text-white shadow-sm'
                          : 'bg-rose-600 text-white shadow-sm'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200'
                    }`}
                  >
                    {st.replace('_', ' ')}
                  </button>
                ))}
              </div>
            </div>

            <h2 className="text-base font-bold text-slate-900 dark:text-white">{issue.title}</h2>

            {/* Action Taken / Resolution notes with in-place editing */}
            <div className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200/60 dark:border-slate-700/40 text-xs">
              <div className="flex items-center justify-between mb-1">
                <span className="font-semibold text-slate-700 dark:text-slate-300">
                  Action Taken / Resolution Audit Note:
                </span>
                {editingId !== issue.id && (
                  <button
                    onClick={() => {
                      setEditingId(issue.id);
                      setActionText(issue.action_taken || '');
                    }}
                    className="text-brand-600 dark:text-brand-400 hover:underline flex items-center gap-1 text-[11px]"
                  >
                    <Edit2 className="w-3 h-3" />
                    <span>{issue.action_taken ? 'Edit Action' : 'Record Action'}</span>
                  </button>
                )}
              </div>

              {editingId === issue.id ? (
                <div className="space-y-2 mt-2">
                  <textarea
                    rows={2}
                    value={actionText}
                    onChange={(e) => setActionText(e.target.value)}
                    placeholder="Describe specific engineering or operational steps taken..."
                    className="w-full bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-lg p-2 text-xs text-slate-900 dark:text-white"
                  />
                  <div className="flex gap-2 justify-end">
                    <button
                      onClick={() => setEditingId(null)}
                      className="px-2.5 py-1 text-slate-400 text-xs"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={() => handleSaveAction(issue.id)}
                      className="px-3 py-1 bg-brand-600 text-white rounded-lg text-xs font-semibold flex items-center gap-1"
                    >
                      <Check className="w-3 h-3" />
                      <span>Save Note</span>
                    </button>
                  </div>
                </div>
              ) : (
                <p className="text-slate-600 dark:text-slate-400">
                  {issue.action_taken || 'No operational actions recorded yet. Click above to log remediation steps.'}
                </p>
              )}
            </div>

            <div className="flex items-center justify-between text-[11px] text-slate-400 pt-1">
              <span>First detected: {issue.first_detected_at?.split('T')[0]} | Latest: {issue.latest_reported_at?.split('T')[0]}</span>
              <div className="flex items-center gap-1 font-semibold text-emerald-500">
                <TrendingDown className="w-3.5 h-3.5" />
                <span>Trend: {issue.trend_direction}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
