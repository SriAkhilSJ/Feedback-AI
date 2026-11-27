import React, { useState, useEffect } from 'react';
import { TrendingUp, TrendingDown, ArrowRightLeft, Calendar, BarChart2, CheckCircle2 } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from 'recharts';
import { useWorkspace } from '../context/WorkspaceContext';
import { trendsApi } from '../services/api';

export default function TrendAnalysis() {
  const { currentWorkspace } = useWorkspace();
  const [datasetA, setDatasetA] = useState('sep');
  const [datasetB, setDatasetB] = useState('nov');
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchComparison = async () => {
    setLoading(true);
    try {
      const res = await trendsApi.compareDatasets(currentWorkspace.id, datasetA, datasetB);
      setComparison(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchComparison();
  }, [currentWorkspace, datasetA, datasetB]);

  const chartData = comparison?.deltas?.category_breakdown?.map((item) => ({
    category: item.category,
    [comparison.cohort_a.name]: item.count_a,
    [comparison.cohort_b.name]: item.count_b,
  })) || [
    { category: 'Infrastructure', Sep: 22, Nov: 2 },
    { category: 'Customer Service', Sep: 8, Nov: 2 },
    { category: 'Product Quality', Sep: 14, Nov: 9 },
    { category: 'Technical Issues', Sep: 6, Nov: 1 },
  ];

  return (
    <div className="space-y-6">
      <div className="pb-2 border-b border-slate-200 dark:border-slate-800">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
          Historical Trend & Cohort Comparison
        </h1>
        <p className="text-xs text-slate-500">
          Compare cross-dataset cohorts (e.g. September baseline vs November post-action) to verify whether organizational improvements reduced complaint volumes
        </p>
      </div>

      {/* Cohort Selectors */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-4 text-xs font-semibold shadow-sm">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2">
            <span className="text-slate-500">Baseline Cohort:</span>
            <select
              value={datasetA}
              onChange={(e) => setDatasetA(e.target.value)}
              className="bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-1.5 focus:outline-none"
            >
              <option value="sep">September 2024 Feedback</option>
              <option value="oct">October 2024 Feedback</option>
            </select>
          </div>

          <ArrowRightLeft className="w-4 h-4 text-slate-400" />

          <div className="flex items-center gap-2">
            <span className="text-slate-500">Target Cohort:</span>
            <select
              value={datasetB}
              onChange={(e) => setDatasetB(e.target.value)}
              className="bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-1.5 focus:outline-none"
            >
              <option value="nov">November 2024 Feedback</option>
              <option value="oct">October 2024 Feedback</option>
            </select>
          </div>
        </div>

        {comparison && (
          <div className="flex items-center gap-3">
            <span className="text-xs font-bold text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
              <TrendingUp className="w-4 h-4" />
              <span>+{comparison.deltas.sentiment_shift_percentage}% Sentiment Shift</span>
            </span>
          </div>
        )}
      </div>

      {/* Executive Delta Cards */}
      {comparison && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-1">
            <span className="text-xs text-slate-500 font-medium">Complaint Reduction</span>
            <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
              <TrendingDown className="w-5 h-5" />
              <span>{comparison.deltas.complaint_reduction_percentage}% Drop</span>
            </div>
            <p className="text-[11px] text-slate-400">
              Complaints declined from {comparison.cohort_a.negative_count} to {comparison.cohort_b.negative_count}
            </p>
          </div>

          <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-1">
            <span className="text-xs text-slate-500 font-medium">Positive Satisfaction Growth</span>
            <div className="text-2xl font-bold text-brand-600 dark:text-brand-400 flex items-center gap-1">
              <TrendingUp className="w-5 h-5" />
              <span>+{comparison.deltas.sentiment_shift_percentage}%</span>
            </div>
            <p className="text-[11px] text-slate-400">
              Positive rate rose from {comparison.cohort_a.positive_rate}% to {comparison.cohort_b.positive_rate}%
            </p>
          </div>

          <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-1">
            <span className="text-xs text-slate-500 font-medium">Executive Audit Verdict</span>
            <div className="text-sm font-bold text-slate-900 dark:text-white capitalize">
              {comparison.deltas.trajectory_direction} Improvement Loop
            </div>
            <p className="text-[11px] text-emerald-600 dark:text-emerald-400 leading-snug">
              {comparison.deltas.executive_verdict}
            </p>
          </div>
        </div>
      )}

      {/* Comparative Bar Chart */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-1">
          Feedback Volume by Category: Baseline vs Target
        </h2>
        <p className="text-xs text-slate-500 mb-4">
          Notice the drop in recurring complaints following infrastructure remediations
        </p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis dataKey="category" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend verticalAlign="top" align="right" height={28} />
              <Bar dataKey={comparison?.cohort_a?.name || "Baseline"} fill="#94a3b8" radius={[4, 4, 0, 0]} />
              <Bar dataKey={comparison?.cohort_b?.name || "Target"} fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
