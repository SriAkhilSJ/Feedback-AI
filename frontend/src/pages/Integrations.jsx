import React, { useState } from 'react';
import { Globe, Webhook, Code, CheckCircle, Copy, Plus } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';

export default function Integrations() {
  const { currentWorkspace } = useWorkspace();
  const [activeTab, setActiveTab] = useState('url'); // 'url', 'webhook', 'embed'
  const [urlInput, setUrlInput] = useState('');
  const [copied, setCopied] = useState(false);

  const sampleApiKey = `lws_live_${currentWorkspace?.id?.slice(0, 8) || 'key99'}`;
  const embedCode = `<iframe src="https://intelligence.lunetron.com/embed/${currentWorkspace?.id || 'ws'}" width="100%" height="450" frameborder="0"></iframe>`;

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div className="pb-2 border-b border-slate-200 dark:border-slate-800">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
          Website & External Integrations
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Connect external websites, ingest feedback via secure webhooks, or embed custom feedback widgets
        </p>
      </div>

      {/* Method Tabs */}
      <div className="flex border-b border-slate-200 dark:border-slate-800 space-x-6 text-xs font-semibold">
        <button
          onClick={() => setActiveTab('url')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition-all ${
            activeTab === 'url'
              ? 'border-brand-600 text-brand-600 dark:text-brand-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
          }`}
        >
          <Globe className="w-4 h-4" />
          <span>Method 1: Website URL Scraping</span>
        </button>
        <button
          onClick={() => setActiveTab('webhook')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition-all ${
            activeTab === 'webhook'
              ? 'border-brand-600 text-brand-600 dark:text-brand-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
          }`}
        >
          <Webhook className="w-4 h-4" />
          <span>Method 2: API & Webhooks</span>
        </button>
        <button
          onClick={() => setActiveTab('embed')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition-all ${
            activeTab === 'embed'
              ? 'border-brand-600 text-brand-600 dark:text-brand-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
          }`}
        >
          <Code className="w-4 h-4" />
          <span>Method 3: Embedded Widget</span>
        </button>
      </div>

      {/* Tab 1: URL Scraping */}
      {activeTab === 'url' && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6 space-y-4">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            Extract Feedback from Public Website
          </h2>
          <p className="text-xs text-slate-500 max-w-xl">
            Enter a supported public website or portal URL. The system validates robots.txt, respects rate limits, and extracts public reviews or testimonial feedback safely.
          </p>
          <div className="flex gap-2 max-w-xl">
            <input
              type="url"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              placeholder="https://example.com/reviews"
              className="flex-1 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl px-3.5 py-2 text-xs focus:outline-none focus:border-brand-500"
            />
            <button className="px-4 py-2 rounded-xl text-xs font-semibold bg-brand-600 text-white hover:bg-brand-700 transition-all">
              Inspect & Ingest
            </button>
          </div>
        </div>
      )}

      {/* Tab 2: API & Webhooks */}
      {activeTab === 'webhook' && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6 space-y-4">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            REST API & Webhook Ingestion
          </h2>
          <p className="text-xs text-slate-500">
            Send real-time feedback submissions straight from your product or customer support platform into this workspace.
          </p>
          <div>
            <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
              Workspace Ingestion API Key
            </label>
            <div className="flex items-center gap-2 max-w-lg">
              <input
                type="text"
                readOnly
                value={sampleApiKey}
                className="flex-1 bg-slate-100 dark:bg-slate-800 font-mono text-xs px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700"
              />
              <button
                onClick={() => copyToClipboard(sampleApiKey)}
                className="p-2 rounded-lg border border-slate-300 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 text-xs"
              >
                {copied ? <CheckCircle className="w-4 h-4 text-emerald-500" /> : <Copy className="w-4 h-4" />}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Embedded Widget */}
      {activeTab === 'embed' && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6 space-y-4">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            Embeddable Feedback Form Snippet
          </h2>
          <p className="text-xs text-slate-500">
            Drop this snippet onto any web page or intranet site to collect structured feedback directly into your workspace.
          </p>
          <pre className="bg-slate-950 text-slate-200 p-4 rounded-xl text-xs font-mono overflow-x-auto border border-slate-800">
            {embedCode}
          </pre>
          <button
            onClick={() => copyToClipboard(embedCode)}
            className="px-4 py-2 rounded-lg text-xs font-semibold bg-brand-600 text-white hover:bg-brand-700 transition-all flex items-center gap-2"
          >
            <Copy className="w-3.5 h-3.5" />
            <span>Copy Embed Code</span>
          </button>
        </div>
      )}
    </div>
  );
}
