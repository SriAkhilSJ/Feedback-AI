import React, { useState } from 'react';
import { FileBarChart2, Download, CheckCircle, FileText, Table, Sparkles } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';

export default function Reports() {
  const { currentWorkspace } = useWorkspace();
  const [reportType, setReportType] = useState('executive_summary');
  const [format, setFormat] = useState('pdf');
  const [downloading, setDownloading] = useState(false);

  const handleDownload = () => {
    setDownloading(true);
    const downloadUrl = `http://localhost:8000/api/reports/download/rep-${Date.now()}?format=${format}&type=${reportType}&workspace_id=${currentWorkspace.id}`;
    
    // Open download in hidden link
    const link = document.createElement('a');
    link.href = downloadUrl;
    link.download = `Feedback_Intelligence_Report.${format}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    setTimeout(() => {
      setDownloading(false);
    }, 1000);
  };

  return (
    <div className="space-y-6">
      <div className="pb-2 border-b border-slate-200 dark:border-slate-800">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
          Reports & Intelligence Export
        </h1>
        <p className="text-xs text-slate-500">
          Generate comprehensive audit, executive summary, and departmental feedback intelligence reports in PDF or CSV
        </p>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6 max-w-xl space-y-4 shadow-sm">
        <div>
          <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
            Report Type
          </label>
          <select
            value={reportType}
            onChange={(e) => setReportType(e.target.value)}
            className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-brand-500"
          >
            <option value="executive_summary">Executive Summary Report (KPIs, Issues, Recommendations)</option>
            <option value="sentiment">Sentiment & Tone Breakdown</option>
            <option value="issues">Critical Issues & Resolution Progress</option>
            <option value="trends">Multi-Month Historical Comparison (Sep vs Nov)</option>
            <option value="recommendations">AI Recommendations & Action Plan</option>
          </select>
        </div>

        <div>
          <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
            Export Format
          </label>
          <div className="flex gap-4 text-xs font-medium">
            <label className="flex items-center gap-2 cursor-pointer p-3 rounded-lg border border-slate-200 dark:border-slate-800 flex-1 hover:border-brand-500">
              <input
                type="radio"
                name="format"
                value="pdf"
                checked={format === 'pdf'}
                onChange={() => setFormat('pdf')}
              />
              <FileText className="w-4 h-4 text-rose-500" />
              <span>PDF Document (Formatted ReportLab)</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer p-3 rounded-lg border border-slate-200 dark:border-slate-800 flex-1 hover:border-brand-500">
              <input
                type="radio"
                name="format"
                value="csv"
                checked={format === 'csv'}
                onChange={() => setFormat('csv')}
              />
              <Table className="w-4 h-4 text-emerald-500" />
              <span>CSV Spreadsheet (Full Raw Data)</span>
            </label>
          </div>
        </div>

        <button
          onClick={handleDownload}
          disabled={downloading}
          className="w-full py-2.5 rounded-xl text-xs font-semibold bg-brand-600 hover:bg-brand-700 text-white shadow-glow transition-all flex items-center justify-center gap-2 disabled:opacity-50 mt-2"
        >
          <Download className="w-4 h-4" />
          <span>{downloading ? 'Compiling Report from Database...' : `Download ${format.toUpperCase()} Report`}</span>
        </button>
      </div>
    </div>
  );
}
