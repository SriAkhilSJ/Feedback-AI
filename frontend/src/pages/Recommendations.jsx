import React, { useState, useEffect } from 'react';
import { Lightbulb, CheckCircle2, XCircle, Clock, ArrowRight, ShieldCheck, RefreshCw } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { recommendationsApi } from '../services/api';

export default function Recommendations() {
  const { currentWorkspace } = useWorkspace();
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchRecs = async () => {
    setLoading(true);
    try {
      const res = await recommendationsApi.list(currentWorkspace.id);
      setRecommendations(res.data || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecs();
  }, [currentWorkspace]);

  const handleStatus = async (id, newStatus) => {
    try {
      await recommendationsApi.update(id, { status: newStatus });
      setRecommendations(recommendations.map((r) => (r.id === id ? { ...r, status: newStatus } : r)));
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200 dark:border-slate-800">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
            AI Recommendation Centre
          </h1>
          <p className="text-xs text-slate-500">
            Actionable, evidence-grounded recommendations synthesized from verified customer feedback patterns
          </p>
        </div>
        <button
          onClick={fetchRecs}
          className="text-xs text-slate-500 hover:text-brand-600 flex items-center gap-1 font-medium"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      <div className="space-y-4">
        {recommendations.map((rec) => (
          <div
            key={rec.id}
            className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm space-y-3"
          >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-brand-100 text-brand-800 dark:bg-brand-950/80 dark:text-brand-300">
                  {rec.priority} Priority
                </span>
                <span className="text-xs text-slate-400">Related Complaints: {rec.related_feedback_count}</span>
              </div>

              {/* Status Action Buttons */}
              <div className="flex items-center gap-2">
                <button
                  onClick={() => handleStatus(rec.id, 'accepted')}
                  className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ${
                    rec.status === 'accepted' || rec.status === 'in_progress'
                      ? 'bg-emerald-600 text-white shadow-sm'
                      : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200'
                  }`}
                >
                  Accept Action
                </button>
                <button
                  onClick={() => handleStatus(rec.id, 'completed')}
                  className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ${
                    rec.status === 'completed'
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200'
                  }`}
                >
                  Mark Completed
                </button>
              </div>
            </div>

            <h2 className="text-base font-bold text-slate-900 dark:text-white">{rec.title}</h2>

            <div className="text-xs text-slate-600 dark:text-slate-300 space-y-1.5 p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200/60 dark:border-slate-700/60">
              <p>
                <strong>Supporting Evidence:</strong> {rec.supporting_evidence}
              </p>
              <p>
                <strong>Suggested Action:</strong> {rec.suggested_action}
              </p>
              <p className="text-emerald-600 dark:text-emerald-400 font-medium">
                <strong>Expected Impact:</strong> {rec.expected_impact}
              </p>
              {rec.admin_notes && (
                <p className="text-slate-500 italic">
                  <strong>Notes:</strong> {rec.admin_notes}
                </p>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
