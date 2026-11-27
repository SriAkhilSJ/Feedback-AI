import React, { useState } from 'react';
import { UploadCloud, FileSpreadsheet, CheckCircle2, AlertCircle, RefreshCw, ArrowRight, Sparkles, Trash2 } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { uploadApi } from '../services/api';
import api from '../services/api';

export default function UploadDatasets() {
  const { currentWorkspace } = useWorkspace();
  const [dragActive, setDragActive] = useState(false);
  const [files, setFiles] = useState([]);
  const [timePeriod, setTimePeriod] = useState('November 2024');
  const [uploading, setUploading] = useState(false);
  const [uploadResults, setUploadResults] = useState(null);
  const [demoLoading, setDemoLoading] = useState(false);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') setDragActive(true);
    else if (e.type === 'dragleave') setDragActive(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFiles([...e.dataTransfer.files]);
    }
  };

  const handleUploadSubmit = async () => {
    if (!files.length) return;
    setUploading(true);
    const formData = new FormData();
    formData.append('workspace_id', currentWorkspace.id);
    formData.append('time_period', timePeriod);
    files.forEach((f) => formData.append('files', f));

    try {
      const res = await uploadApi.uploadFiles(formData);
      setUploadResults(res.data);
      setFiles([]);
    } catch (err) {
      console.error(err);
      alert('Upload failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setUploading(false);
    }
  };

  const handleLoadDemoCohorts = async () => {
    setDemoLoading(true);
    try {
      const formData = new FormData();
      formData.append('workspace_id', currentWorkspace.id);
      const res = await api.post('/upload/load-samples', formData);
      alert(res.data.message);
      window.location.reload();
    } catch (err) {
      console.error(err);
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200 dark:border-slate-800">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
            Upload & Analyse Feedback
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Upload single or multiple CSV / Excel cohorts for automated NLP sentiment, topic extraction, and issue clustering
          </p>
        </div>

        {/* Instant Demo Data Load Action */}
        <button
          onClick={handleLoadDemoCohorts}
          disabled={demoLoading}
          className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-gradient-to-r from-brand-600 to-indigo-600 hover:from-brand-500 hover:to-indigo-500 text-white shadow-glow transition-all disabled:opacity-50"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>{demoLoading ? 'Ingesting Datasets...' : 'Load Sep, Oct & Nov Cohorts'}</span>
        </button>
      </div>

      {/* Upload Zone */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        className={`border-2 border-dashed rounded-2xl p-10 text-center transition-all ${
          dragActive
            ? 'border-brand-500 bg-brand-50/50 dark:bg-brand-950/20'
            : 'border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900'
        }`}
      >
        <div className="w-14 h-14 rounded-2xl bg-brand-50 dark:bg-brand-950/60 text-brand-600 dark:text-brand-400 flex items-center justify-center mx-auto mb-4 border border-brand-200 dark:border-brand-800">
          <UploadCloud className="w-7 h-7" />
        </div>
        <h2 className="text-base font-bold text-slate-900 dark:text-white mb-1">
          Drag and drop multiple CSV or Excel files
        </h2>
        <p className="text-xs text-slate-500 max-w-sm mx-auto mb-4">
          Accepts .csv, .xlsx, .xls. Automatic column detection maps feedback, rating, date, and category.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-3">
          <label className="cursor-pointer px-4 py-2 rounded-xl text-xs font-semibold bg-brand-600 hover:bg-brand-700 text-white shadow-sm transition-all">
            <span>Browse Files</span>
            <input
              type="file"
              multiple
              accept=".csv,.xlsx,.xls"
              onChange={(e) => setFiles([...e.target.files])}
              className="hidden"
            />
          </label>
        </div>
      </div>

      {/* Selected Files Ready for Batch Processing */}
      {files.length > 0 && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              Files Queued for Analysis ({files.length})
            </h2>
            <div className="flex items-center gap-2">
              <label className="text-xs text-slate-500">Cohort Tag:</label>
              <input
                type="text"
                value={timePeriod}
                onChange={(e) => setTimePeriod(e.target.value)}
                placeholder="e.g. November 2024"
                className="bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-1 text-xs text-slate-800 dark:text-slate-200"
              />
            </div>
          </div>

          <div className="space-y-2">
            {files.map((file, idx) => (
              <div key={idx} className="flex items-center justify-between p-3 rounded-lg bg-slate-50 dark:bg-slate-800 text-xs">
                <div className="flex items-center gap-3">
                  <FileSpreadsheet className="w-4 h-4 text-emerald-500" />
                  <span className="font-semibold text-slate-800 dark:text-slate-200">{file.name}</span>
                  <span className="text-slate-400">({(file.size / 1024).toFixed(1)} KB)</span>
                </div>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
                  Ready to Ingest
                </span>
              </div>
            ))}
          </div>

          <button
            onClick={handleUploadSubmit}
            disabled={uploading}
            className="px-5 py-2.5 rounded-xl text-xs font-semibold bg-gradient-to-r from-brand-600 to-indigo-600 text-white shadow-glow hover:opacity-95 transition-all flex items-center gap-2 disabled:opacity-50"
          >
            <span>{uploading ? 'Processing AI Pipeline...' : 'Run AI Intelligence Pipeline'}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Analysis Results Cards */}
      {uploadResults && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400">
            <CheckCircle2 className="w-5 h-5" />
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">Batch Processing Completed</h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {uploadResults.map((item, idx) => (
              <div key={idx} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200/80 dark:border-slate-700/80 text-xs space-y-2">
                <div className="font-bold text-slate-900 dark:text-white">{item.dataset?.name}</div>
                <div className="text-slate-500 text-[11px]">Duration: {item.dataset?.duration_ms} ms</div>
                <div className="pt-2 border-t border-slate-200 dark:border-slate-700 space-y-1">
                  <div>Records Processed: <strong className="text-emerald-500">{item.dataset?.processed_records}</strong></div>
                  <div>Duplicates Filtered: <strong className="text-slate-600 dark:text-slate-400">{item.dataset?.duplicate_records}</strong></div>
                  <div>Positive Feedback: <strong className="text-emerald-500">{item.summary?.positive_count}</strong></div>
                  <div>Negative Complaints: <strong className="text-rose-500">{item.summary?.negative_count}</strong></div>
                  <div>Critical Issues: <strong className="text-amber-500">{item.summary?.critical_issues}</strong></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
