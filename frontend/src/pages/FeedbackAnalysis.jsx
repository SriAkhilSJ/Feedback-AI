import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { AlertCircle, ChevronLeft, ChevronRight, RefreshCw, Search } from 'lucide-react';
import { feedbackApi } from '../services/api';

const PAGE_SIZE = 50;

// The API pages records (`page`, `size`) and attaches the latest run's analysis
// to each one. Search and the two filters are applied to the page in front of
// the reader; the route does not accept them, and pretending otherwise would
// show an unfiltered list as if it were filtered.
function matches(record, search, sentiment, category) {
  if (sentiment !== 'all' && record.sentiment !== sentiment) return false;
  if (category !== 'all' && record.category !== category) return false;
  if (search && !(record.text || '').toLowerCase().includes(search)) return false;
  return true;
}

export default function FeedbackAnalysis() {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [filterSentiment, setFilterSentiment] = useState('all');
  const [filterCategory, setFilterCategory] = useState('all');

  const fetchRecords = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const response = await feedbackApi.list({ page, size: PAGE_SIZE });
      setRecords(response.data?.records || []);
      setTotal(response.data?.total || 0);
    } catch (err) {
      setError(
        err.response?.data?.detail?.message || 'The records could not be loaded.',
      );
      setRecords([]);
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    fetchRecords();
  }, [fetchRecords]);

  const categories = useMemo(
    () => [...new Set(records.map((record) => record.category).filter(Boolean))].sort(),
    [records],
  );

  const visible = records.filter((record) =>
    matches(record, searchTerm.trim().toLowerCase(), filterSentiment, filterCategory),
  );

  const lastPage = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200 dark:border-slate-800">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
            Feedback Records
          </h1>
          <p className="text-xs text-slate-500">
            Every imported record with the sentiment, score and category the last run gave it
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

      {error && (
        <div className="p-3 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 rounded-lg text-xs text-rose-700 dark:text-rose-300 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Filter Bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search this page of feedback..."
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
          {categories.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </select>
      </div>

      {/* Record Table */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm">
        <div className="p-3 bg-slate-50/70 dark:bg-slate-800/40 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500">
          <span>
            Showing <strong>{visible.length}</strong> of {total} record(s) in this workspace
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPage((current) => Math.max(1, current - 1))}
              disabled={page <= 1 || loading}
              className="p-1 rounded disabled:opacity-40"
              aria-label="Previous page"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span>
              Page {page} of {lastPage}
            </span>
            <button
              onClick={() => setPage((current) => Math.min(lastPage, current + 1))}
              disabled={page >= lastPage || loading}
              className="p-1 rounded disabled:opacity-40"
              aria-label="Next page"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>

        {visible.length === 0 && !loading ? (
          <p className="p-6 text-xs text-slate-500">
            {total === 0
              ? 'No records yet. Choose a folder of CSV files and run the analysis.'
              : 'No record on this page matches those filters.'}
          </p>
        ) : (
          <div className="w-full min-w-0 overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 font-semibold text-slate-600 dark:text-slate-300">
                <th className="py-3 px-4">Feedback Content</th>
                <th className="py-3 px-4">Sentiment &amp; Score</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Submitted</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
              {visible.map((record) => (
                <tr
                  key={record.feedbackId}
                  className="hover:bg-slate-50/60 dark:hover:bg-slate-800/40 transition-colors"
                >
                  <td className="py-3 px-4 font-medium text-slate-800 dark:text-slate-200 max-w-sm">
                    <div className="line-clamp-2" title={record.text}>
                      {record.text}
                    </div>
                    {record.rating && (
                      <span className="text-[10px] text-amber-500 font-bold block mt-0.5">
                        ★ {record.rating}/5 Stars
                      </span>
                    )}
                  </td>
                  <td className="py-3 px-4">
                    {record.sentiment ? (
                      <span
                        className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          record.sentiment === 'positive'
                            ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                            : record.sentiment === 'negative'
                            ? 'bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300'
                            : 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-300'
                        }`}
                      >
                        {record.sentiment.toUpperCase()} (
                        {(Number(record.sentimentScore || 0) > 0 ? '+' : '') +
                          Number(record.sentimentScore || 0).toFixed(2)}
                        )
                      </span>
                    ) : (
                      <span className="text-slate-400">Not analysed yet</span>
                    )}
                  </td>
                  <td className="py-3 px-4 text-slate-600 dark:text-slate-400 font-medium">
                    {record.category || '—'}
                  </td>
                  <td className="py-3 px-4 text-slate-400 text-[11px]">
                    {record.submittedAt ? String(record.submittedAt).split('T')[0] : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        )}
      </div>
    </div>
  );
}
