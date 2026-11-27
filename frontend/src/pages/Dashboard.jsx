import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  MessageSquare,
  Smile,
  Frown,
  Meh,
  AlertTriangle,
  Flame,
  CheckCircle2,
  Database,
  Filter,
  Calendar,
  Layers,
  ArrowUpRight,
  TrendingDown,
  TrendingUp,
  ArrowRight,
  ShieldAlert,
  Loader2,
  RefreshCw
} from 'lucide-react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  LineChart,
  Line,
  Legend
} from 'recharts';
import { useWorkspace } from '../context/WorkspaceContext';
import { analysisApi, trendsApi, issuesApi } from '../services/api';

export default function Dashboard() {
  const { currentWorkspace } = useWorkspace();
  const navigate = useNavigate();
  const [timeRange, setTimeRange] = useState('30d');
  const [selectedCategory, setSelectedCategory] = useState('all');

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [overview, setOverview] = useState({
    total_feedback: 0,
    positive_count: 0,
    negative_count: 0,
    neutral_count: 0,
    positive_percentage: 0,
    negative_percentage: 0,
    neutral_percentage: 0,
    critical_issues: 0,
    total_issues: 0,
    resolved_issues: 0,
    active_datasets: 0
  });

  const [categoryData, setCategoryData] = useState([]);
  const [monthlyTrendData, setMonthlyTrendData] = useState([]);
  const [topComplaints, setTopComplaints] = useState([]);

  const fetchDashboardData = async () => {
    if (!currentWorkspace?.id) return;
    setLoading(true);
    setError(null);
    try {
      const [ovRes, catRes, trendRes, issuesRes] = await Promise.all([
        analysisApi.getOverview(currentWorkspace.id, { time_range: timeRange }),
        analysisApi.getCategories(currentWorkspace.id),
        trendsApi.getMonthly(currentWorkspace.id),
        issuesApi.list(currentWorkspace.id)
      ]);

      if (ovRes.data) {
        setOverview(ovRes.data);
      }
      if (catRes.data && Array.isArray(catRes.data)) {
        setCategoryData(catRes.data);
      }
      if (trendRes.data && Array.isArray(trendRes.data)) {
        setMonthlyTrendData(trendRes.data);
      }
      if (issuesRes.data && Array.isArray(issuesRes.data)) {
        setTopComplaints(issuesRes.data.slice(0, 5));
      }
    } catch (err) {
      console.error('Failed to load dashboard dynamic analytics:', err);
      setError('Failed to fetch real-time analytics. Please check backend connection.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, [currentWorkspace?.id, timeRange]);

  const sentimentData = [
    { name: 'Positive', value: overview.positive_count, color: '#10b981' },
    { name: 'Negative', value: overview.negative_count, color: '#ef4444' },
    { name: 'Neutral', value: overview.neutral_count, color: '#64748b' },
  ];

  // Filter category chart if specific category selected
  const filteredCategoryData = selectedCategory === 'all'
    ? categoryData
    : categoryData.filter((c) => c.category.toLowerCase().includes(selectedCategory.toLowerCase()));

  return (
    <div className="space-y-6">
      {/* Top Header & Filters */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-slate-200 dark:border-slate-800">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
              {currentWorkspace?.name || 'Workspace Dashboard'}
            </h1>
            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-brand-100 text-brand-800 dark:bg-brand-950/80 dark:text-brand-300">
              Live Intel
            </span>
            {loading && <Loader2 className="w-4 h-4 text-brand-500 animate-spin" />}
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Real-time analytics and NLP-derived insights calculated dynamically from persistent feedback records
          </p>
        </div>

        {/* Global Dashboard Filters */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={fetchDashboardData}
            title="Refresh statistics"
            className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-400 hover:text-brand-600 dark:hover:text-brand-400 transition-colors shadow-sm"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>

          <div className="inline-flex rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-0.5 text-xs shadow-sm">
            {['7d', '30d', '3m', '6m', '12m', 'all'].map((period) => (
              <button
                key={period}
                onClick={() => setTimeRange(period)}
                className={`px-2.5 py-1 rounded-md font-medium transition-colors ${
                  timeRange === period
                    ? 'bg-brand-600 text-white shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                {period.toUpperCase()}
              </button>
            ))}
          </div>

          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-700 dark:text-slate-300 font-medium focus:outline-none focus:border-brand-500 shadow-sm"
          >
            <option value="all">All Categories</option>
            {categoryData.map((c) => (
              <option key={c.category} value={c.category}>
                {c.category}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 rounded-lg text-xs text-rose-700 dark:text-rose-300 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={fetchDashboardData} className="underline font-semibold ml-2">Retry</button>
        </div>
      )}

      {/* KPI Cards Grid (8 Cards) */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium">Total Feedback Analysed</span>
            <MessageSquare className="w-4 h-4 text-brand-500" />
          </div>
          <div className="text-2xl font-bold text-slate-900 dark:text-white">{overview.total_feedback}</div>
          <div className="text-[11px] text-slate-500 mt-1 flex items-center gap-1">
            <span className="text-emerald-500 font-semibold flex items-center">
              <TrendingUp className="w-3 h-3 mr-0.5" /> Dynamic Live Count
            </span>
          </div>
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium">Positive Feedback</span>
            <Smile className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">{overview.positive_count}</div>
          <div className="text-[11px] text-slate-500 mt-1 font-medium">
            {overview.positive_percentage}% of total volume
          </div>
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium">Negative Feedback</span>
            <Frown className="w-4 h-4 text-rose-500" />
          </div>
          <div className="text-2xl font-bold text-rose-600 dark:text-rose-400">{overview.negative_count}</div>
          <div className="text-[11px] text-slate-500 mt-1 font-medium">
            {overview.negative_percentage}% of total volume
          </div>
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium">Neutral Feedback</span>
            <Meh className="w-4 h-4 text-slate-400" />
          </div>
          <div className="text-2xl font-bold text-slate-600 dark:text-slate-300">{overview.neutral_count}</div>
          <div className="text-[11px] text-slate-500 mt-1 font-medium">
            {overview.neutral_percentage}% of total volume
          </div>
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium">Total Issues Detected</span>
            <AlertTriangle className="w-4 h-4 text-amber-500" />
          </div>
          <div className="text-2xl font-bold text-amber-600 dark:text-amber-400">{overview.total_issues}</div>
          <div className="text-[11px] text-slate-500 mt-1">AI-clustered root causes</div>
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium">Critical Priority Issues</span>
            <Flame className="w-4 h-4 text-rose-600" />
          </div>
          <div className="text-2xl font-bold text-rose-600 dark:text-rose-400">{overview.critical_issues}</div>
          <div className="text-[11px] text-rose-500 font-medium mt-1">Requires immediate response</div>
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium">Resolved Issues</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">{overview.resolved_issues}</div>
          <div className="text-[11px] text-slate-500 mt-1">
            {overview.total_issues > 0 ? Math.round((overview.resolved_issues / overview.total_issues) * 100) : 0}% resolution rate
          </div>
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium">Active Datasets</span>
            <Database className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="text-2xl font-bold text-indigo-600 dark:text-indigo-400">{overview.active_datasets}</div>
          <div className="text-[11px] text-slate-500 mt-1">Batch cohorts & live streams</div>
        </div>
      </div>

      {/* Visual Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Sentiment Distribution Pie */}
        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-5 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-1">Sentiment Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Sentiment ratio for active period ({timeRange.toUpperCase()})</p>
          <div className="h-56 flex items-center justify-center">
            {overview.total_feedback === 0 ? (
              <div className="text-center text-xs text-slate-400">
                <Database className="w-8 h-8 mx-auto mb-2 text-slate-300 dark:text-slate-600" />
                No feedback data recorded yet
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={sentimentData}
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={75}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {sentimentData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend verticalAlign="bottom" height={36} iconType="circle" />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Category Breakdown Bar Chart */}
        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-5 shadow-sm lg:col-span-2">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-1">Feedback by Category Domain</h2>
          <p className="text-xs text-slate-500 mb-4">Positive vs Negative breakdown per topic domain</p>
          <div className="h-56 flex items-center justify-center">
            {filteredCategoryData.length === 0 ? (
              <div className="text-center text-xs text-slate-400">
                <Layers className="w-8 h-8 mx-auto mb-2 text-slate-300 dark:text-slate-600" />
                No categorized feedback entries found
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={filteredCategoryData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                  <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend verticalAlign="top" align="right" height={28} />
                  <Bar dataKey="positive" name="Positive" fill="#10b981" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="negative" name="Negative" fill="#ef4444" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      {/* Historical Trend and Top Recurring Complaints Table */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Monthly Historical Trend */}
        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">Historical Sentiment Trajectory</h2>
              <p className="text-xs text-slate-500">Cross-month trend demonstrating issue improvements over time</p>
            </div>
            {monthlyTrendData.length > 1 && (
              <span className="text-xs font-semibold text-emerald-600 bg-emerald-50 dark:bg-emerald-950/40 px-2.5 py-1 rounded-full border border-emerald-200 dark:border-emerald-800">
                Live Cohort Feed
              </span>
            )}
          </div>
          <div className="h-60 flex items-center justify-center">
            {monthlyTrendData.length === 0 ? (
              <div className="text-center text-xs text-slate-400">
                <Calendar className="w-8 h-8 mx-auto mb-2 text-slate-300 dark:text-slate-600" />
                No time-series data available
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={monthlyTrendData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend verticalAlign="top" align="right" height={28} />
                  <Line type="monotone" dataKey="positive" name="Positive Sentiment" stroke="#10b981" strokeWidth={3} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="negative" name="Negative Sentiment" stroke="#ef4444" strokeWidth={3} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="neutral" name="Neutral Sentiment" stroke="#64748b" strokeWidth={2} strokeDasharray="5 5" />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Top Recurring Complaints Table */}
        <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-xl p-5 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white">Top Recurring Complaints</h2>
                <p className="text-xs text-slate-500">Clustered issues ranked by priority and complaint frequency</p>
              </div>
              <button
                onClick={() => navigate('/dashboard/issues')}
                className="text-xs text-brand-600 dark:text-brand-400 font-semibold hover:underline flex items-center gap-1"
              >
                <span>View All Issues</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="space-y-2.5">
              {topComplaints.length === 0 ? (
                <div className="p-6 text-center text-xs text-slate-400 border border-dashed border-slate-200 dark:border-slate-800 rounded-lg">
                  <CheckCircle2 className="w-8 h-8 mx-auto mb-2 text-emerald-500" />
                  No open issues or complaints detected for this workspace.
                </div>
              ) : (
                topComplaints.map((item) => (
                  <div
                    key={item.id}
                    onClick={() => navigate('/dashboard/issues')}
                    className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200/60 dark:border-slate-700/60 hover:border-brand-500 cursor-pointer transition-all flex items-center justify-between text-xs"
                  >
                    <div className="space-y-0.5 max-w-[280px]">
                      <div className="font-semibold text-slate-900 dark:text-white truncate">{item.title}</div>
                      <div className="text-[11px] text-slate-400">
                        {item.category} • {item.feedback_count || 1} complaints
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                          item.priority === 'critical'
                            ? 'bg-rose-100 text-rose-700 dark:bg-rose-950/80 dark:text-rose-300'
                            : item.priority === 'high'
                            ? 'bg-amber-100 text-amber-700 dark:bg-amber-950/80 dark:text-amber-300'
                            : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                        }`}
                      >
                        {item.priority}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-semibold capitalize ${
                          item.status === 'resolved'
                            ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                            : item.status === 'in_progress'
                            ? 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                            : 'bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300'
                        }`}
                      >
                        {item.status.replace('_', ' ')}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-[11px] text-slate-400 mt-4">
            <span>Issue resolution loop active</span>
            <span className="text-emerald-500 font-semibold flex items-center gap-1">
              <CheckCircle2 className="w-3.5 h-3.5" />{' '}
              {overview.total_issues > 0
                ? `${Math.round((overview.resolved_issues / overview.total_issues) * 100)}% Resolved`
                : 'All Clear'}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
