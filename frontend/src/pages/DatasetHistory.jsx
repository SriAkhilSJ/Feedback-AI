import React, { useState, useEffect } from 'react';
import { Database, Calendar, FileText, CheckCircle2, Trash2, RotateCw } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { uploadApi } from '../services/api';

export default function DatasetHistory() {
  const { currentWorkspace } = useWorkspace();
  const [datasets, setDatasets] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchDatasets = async () => {
    setLoading(true);
    try {
      const res = await uploadApi.getDatasets(currentWorkspace.id);
      setDatasets(res.data || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDatasets();
  }, [currentWorkspace]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200 dark:border-slate-800">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
            Dataset History & Cohort Archives
          </h1>
          <p className="text-xs text-slate-500">
            Audit previously ingested feedback cohorts, review record counts, and inspect processing statuses
          </p>
        </div>
        <button
          onClick={fetchDatasets}
          className="text-xs text-slate-500 hover:text-brand-600 flex items-center gap-1 font-medium"
        >
          <RotateCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh Datasets</span>
        </button>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 font-semibold text-slate-600 dark:text-slate-300">
              <th className="py-3 px-4">Dataset Name</th>
              <th className="py-3 px-4">Source File</th>
              <th className="py-3 px-4">Cohort Period</th>
              <th className="py-3 px-4">Total Records</th>
              <th className="py-3 px-4">Processed Status</th>
              <th className="py-3 px-4">Upload Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
            {datasets.map((ds) => (
              <tr key={ds.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/40 transition-colors">
                <td className="py-3 px-4 font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                  <Database className="w-4 h-4 text-brand-500" />
                  <span>{ds.name}</span>
                </td>
                <td className="py-3 px-4 text-slate-500 font-mono text-[11px]">{ds.file_name}</td>
                <td className="py-3 px-4 text-slate-600 dark:text-slate-400 font-medium">{ds.time_period}</td>
                <td className="py-3 px-4 font-bold text-slate-700 dark:text-slate-300">{ds.processed_records || ds.total_records}</td>
                <td className="py-3 px-4">
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300">
                    <CheckCircle2 className="w-3 h-3" />
                    <span>Analyzed & Indexed</span>
                  </span>
                </td>
                <td className="py-3 px-4 text-slate-400">{ds.created_at?.split('T')[0]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
