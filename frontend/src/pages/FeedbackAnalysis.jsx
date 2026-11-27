import React, { useState, useEffect } from 'react';
import { PieChart, Filter, Search, Tag, MessageSquare, AlertCircle, RefreshCw } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { feedbackApi } from '../services/api';

export default function FeedbackAnalysis() {
  const { currentWorkspace } = useWorkspace();
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterSentiment, setFilterSentiment] = useState('all');
  const [filterCategory, setFilterCategory] = useState('all');

  const fetchRecords = async () => {
    setLoading(true);
    try {
      const params = {
        workspace_id: currentWorkspace.id,
        limit: 100,
      };
      if (filterSentiment !== 'all') params.sentiment = filterSentiment;
      if (filterCategory !== 'all') params.category = filterCategory;
      if (searchTerm.trim()) params.search = searchTerm.trim();

      const res = await feedbackApi.list(params);
      setRecords(res.data || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecords();
  }, [currentWorkspace, filterSentiment, filterCategory]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200 dark:border-slate-800">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
            Feedback Deep Dive & Record Analysis
          </h1>
          <p className="text-xs text-slate-500">
            Browse, filter, and inspect individual feedback records and their AI-derived classification scores
          </p>
        </div>
        <button
          onClick={fetchRecords}
          className="text-xs text-slate-500 hover:text-brand-600 flex items-center gap-1 font-medium"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && fetchRecords()}
            placeholder="Search feedback text, topics or keywords (Press Enter)..."
            className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs focus:outline-none focus:border-brand-500 pl-9 shadow-sm"
          />
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
        </div>

        <select
          value={filterSentiment}
          onChange={(e) => setFilterSentiment(e.target.value)}
          className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-brand-500 shadow-sm"
        >
          <option value="all">All Sentiments</option>
          <option value="positive">Positive</option>
          <option value="negative">Negative</option>
          <option value="neutral">Neutral</option>
        </select>

        <select
          value={filterCategory}
          onChange={(e) => setFilterCategory(e.target.value)}
          className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-brand-500 shadow-sm"
        >
          <option value="all">All Categories</option>
          <option value="Infrastructure">Infrastructure</option>
          <option value="Customer Service">Customer Service</option>
          <option value="Product Quality">Product Quality</option>
          <option value="Teaching">Teaching</option>
          <option value="Food and Canteen">Food & Canteen</option>
          <option value="Technical Issues">Technical Issues</option>
        </select>
      </div>

      {/* Record Table */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm">
        <div className="p-3 bg-slate-50/70 dark:bg-slate-800/40 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500">
          <span>Showing <strong>{records.length}</strong> matching feedback records</span>
        </div>
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 font-semibold text-slate-600 dark:text-slate-300">
              <th className="py-3 px-4">Feedback Content</th>
              <th className="py-3 px-4">Sentiment & Score</th>
              <th className="py-3 px-4">Category</th>
              <th className="py-3 px-4">Topics Extracted</th>
              <th className="py-3 px-4">Priority</th>
              <th className="py-3 px-4">Submission Date</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
            {records.map((item) => (
              <tr key={item.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/40 transition-colors">
                <td className="py-3 px-4 font-medium text-slate-800 dark:text-slate-200 max-w-sm">
                  <div className="line-clamp-2" title={item.original_text}>
                    {item.original_text}
                  </div>
                  {item.rating && (
                    <span className="text-[10px] text-amber-500 font-bold block mt-0.5">
                      ★ {item.rating}/5 Stars
                    </span>
                  )}
                </td>
                <td className="py-3 px-4">
                  <span
                    className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      item.sentiment === 'positive'
                        ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                        : item.sentiment === 'negative'
                        ? 'bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300'
                        : 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-300'
                    }`}
                  >
                    {item.sentiment.toUpperCase()} ({(item.sentiment_score > 0 ? '+' : '') + item.sentiment_score.toFixed(2)})
                  </span>
                </td>
                <td className="py-3 px-4 text-slate-600 dark:text-slate-400 font-medium">{item.category}</td>
                <td className="py-3 px-4">
                  <div className="flex flex-wrap gap-1">
                    {item.extracted_topics?.map((t, i) => (
                      <span key={i} className="px-1.5 py-0.5 bg-slate-100 dark:bg-slate-800 rounded text-[10px] text-slate-600 dark:text-slate-400">
                        {t}
                      </span>
                    ))}
                  </div>
                </td>
                <td className="py-3 px-4">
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
                </td>
                <td className="py-3 px-4 text-slate-400 text-[11px]">
                  {item.submission_date?.split('T')[0]}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
