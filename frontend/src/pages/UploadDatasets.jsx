import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, FileSpreadsheet, FolderOpen, Loader2, ShieldCheck } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { runApi } from '../services/api';

const ACTIVE_RUN_KEY = 'active_run_id';

function isCsv(file) {
  return file.name.toLowerCase().endsWith('.csv');
}

function isArchive(file) {
  return file.name.toLowerCase().endsWith('.zip');
}

export default function UploadDatasets() {
  const { currentWorkspace } = useWorkspace();
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const folderRef = useRef(null);

  const [selection, setSelection] = useState({ files: [], message: '' });
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState('');

  const handleFolder = (event) => {
    const chosen = Array.from(event.target.files || []);
    const usable = chosen.filter((file) => isCsv(file) || isArchive(file));
    const archives = usable.filter(isArchive);

    if (chosen.length === 0) {
      setSelection({ files: [], message: '' });
      return;
    }
    if (usable.length === 0) {
      setSelection({
        files: [],
        message: 'Those files are not .csv or .zip, so there is nothing to analyse.',
      });
      return;
    }
    // A zip is unpacked on the server: the browser cannot look inside it here.
    setSelection({
      files: usable,
      message:
        archives.length > 0
          ? `${archives.length} archive(s) ready. The server unpacks every .csv inside them.`
          : `${usable.length} CSV file(s) ready. ${chosen.length - usable.length} other file(s) will be ignored.`,
    });
  };

  const handleRun = async () => {
    if (selection.files.length === 0) return;
    setStarting(true);
    setError('');

    const formData = new FormData();
    selection.files.forEach((file) => formData.append('files', file, file.name));

    try {
      const response = await runApi.start(formData);
      localStorage.setItem(ACTIVE_RUN_KEY, response.data.runId);
      navigate('/dashboard');
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(
        detail?.message ||
          'The run could not be started. Check the folder and try again.',
      );
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="pb-2 border-b border-slate-200 dark:border-slate-800">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
          Choose the feedback folder
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
          Every .csv file in the folder is read. Columns for feedback text, date, rating and customer
          name are detected automatically.
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 rounded-lg text-xs text-rose-700 dark:text-rose-300 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="border-2 border-dashed border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 rounded-2xl p-10 text-center">
        <div className="w-14 h-14 rounded-2xl bg-brand-50 dark:bg-brand-950/60 text-brand-600 dark:text-brand-400 flex items-center justify-center mx-auto mb-4 border border-brand-200 dark:border-brand-800">
          <FolderOpen className="w-7 h-7" />
        </div>
        <h2 className="mb-1 text-base font-bold text-slate-900 dark:text-white">
          Choose your CSV files
        </h2>
        <p className="text-xs text-slate-500 max-w-md mx-auto mb-4">
          .csv files are read, directly or inside a .zip. A file with no feedback text column is
          reported as unreadable and the rest is still processed.
        </p>
        <p className="mb-4 text-xs text-slate-500">
          No files handy?{' '}
          <a href="/samples/september-2026.csv" download className="text-brand-600 underline dark:text-brand-400">
            September
          </a>
          {' · '}
          <a href="/samples/october-2026.csv" download className="text-brand-600 underline dark:text-brand-400">
            October
          </a>
          {' · '}
          <a href="/samples/november-2026.csv" download className="text-brand-600 underline dark:text-brand-400">
            November
          </a>
          {' — or '}
          <a href="/samples/feedback-sample.zip" download className="text-brand-600 underline dark:text-brand-400">
            all three as a zip
          </a>
          . On a phone, pick all three in one go; the picker accepts several files.
        </p>

        {/* `sr-only` rather than `hidden`: a display:none input is unreachable by
            keyboard, so the picker could only be opened with a mouse. */}
        <div className="flex flex-col items-center gap-2 sm:flex-row sm:justify-center">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-brand-600 px-4 py-2 text-xs font-semibold text-white shadow-sm transition-all hover:bg-brand-700 focus-within:ring-2 focus-within:ring-brand-400 focus-within:ring-offset-2">
            <FolderOpen className="w-4 h-4" />
            <span>Choose CSV or ZIP files</span>
            <input
              ref={inputRef}
              type="file"
              multiple
              accept=".csv,.zip,text/csv,application/zip"
              aria-label="Choose CSV or ZIP files to analyse"
              onChange={handleFolder}
              className="sr-only"
            />
          </label>

          {/* A folder can only be chosen on a desktop; on a phone this control is
              hidden, because webkitdirectory makes the picker refuse loose files. */}
          <label className="hidden cursor-pointer items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 shadow-sm transition-all hover:bg-slate-50 focus-within:ring-2 focus-within:ring-brand-400 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 sm:inline-flex">
            <FolderOpen className="w-4 h-4" />
            <span>Browse a folder instead</span>
            <input
              ref={folderRef}
              type="file"
              multiple
              webkitdirectory=""
              directory=""
              aria-label="Browse a folder of CSV files"
              onChange={handleFolder}
              className="sr-only"
            />
          </label>
        </div>

        {selection.message && (
          <p className="text-xs text-slate-500 mt-4 flex items-center justify-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-500" />
            <span>{selection.message}</span>
          </p>
        )}
      </div>

      {selection.files.length > 0 && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 space-y-4">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            Files queued for analysis ({selection.files.length})
          </h2>

          <div className="space-y-2 max-h-64 overflow-y-auto">
            {selection.files.map((file) => (
              <div
                key={file.webkitRelativePath || file.name}
                className="flex items-center justify-between p-3 rounded-lg bg-slate-50 dark:bg-slate-800 text-xs"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <FileSpreadsheet className="w-4 h-4 text-emerald-500 shrink-0" />
                  <span className="font-semibold text-slate-800 dark:text-slate-200 truncate">
                    {file.webkitRelativePath || file.name}
                  </span>
                  <span className="text-slate-400 shrink-0">({(file.size / 1024).toFixed(1)} KB)</span>
                </div>
              </div>
            ))}
          </div>

          <button
            onClick={handleRun}
            disabled={starting}
            className="px-5 py-2.5 rounded-xl text-xs font-semibold bg-gradient-to-r from-brand-600 to-indigo-600 text-white shadow-glow hover:opacity-95 transition-all flex items-center gap-2 disabled:opacity-50"
          >
            {starting ? <Loader2 className="w-4 h-4 animate-spin" /> : <ArrowRight className="w-4 h-4" />}
            <span>{starting ? 'Starting the run…' : 'Run analysis'}</span>
          </button>

          <p className="text-[11px] text-slate-400">
            The run belongs to {currentWorkspace?.name || 'this workspace'} and keeps its progress
            visible while it reads and analyses.
          </p>
        </div>
      )}

      {selection.message && selection.files.length === 0 && !error && (
        <div className="p-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg text-xs text-amber-800 dark:text-amber-200 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>Run analysis stays disabled until the folder holds at least one .csv file.</span>
        </div>
      )}
    </div>
  );
}
