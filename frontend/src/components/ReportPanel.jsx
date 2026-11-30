import React, { useEffect, useRef, useState } from 'react';
import Panel from '../components/Panel';
import StateBlock from '../components/StateBlock';
import { reportApi, describeFailure } from '../services/api';
import { useWorkspace } from '../context/WorkspaceContext';

/**
 * The report's three download states (NFR13.32), with the server's filename.
 * The client never composes a filename: it saves the one the API sent.
 */
export default function ReportPanel() {
  const { currentWorkspace } = useWorkspace();
  const slug = currentWorkspace?.slug || '';
  const [state, setState] = useState('idle');
  const [message, setMessage] = useState(null);
  const [name, setName] = useState(null);
  const [link, setLink] = useState(null);
  const objectUrl = useRef(null);

  // The recovery link must stay usable while it is on screen: revoke the blob
  // when the panel goes away, or when the next download replaces it.
  useEffect(
    () => () => {
      if (objectUrl.current) URL.revokeObjectURL(objectUrl.current);
    },
    [],
  );
  const [failedStatus, setFailedStatus] = useState(0);

  async function download(format) {
    setState('preparing');
    setMessage(null);
    try {
      const { blob, name: filename } = await reportApi.download(format);
      setName(filename);
      setState('downloading');
      if (objectUrl.current) URL.revokeObjectURL(objectUrl.current);
      const url = URL.createObjectURL(blob);
      objectUrl.current = url;
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = filename;
      anchor.rel = 'noopener';
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      setLink(url);
      setState('done');
      setMessage(`Saved ${filename}. If nothing appeared, open it here:`);
    } catch (error) {
      setState('failed');
      setFailedStatus(error?.status || 0);
      // A 409 is not a transient failure — it means run an analysis first — so it is
      // reported as an instruction, with no Retry that would fail the same way.
      setMessage(
        error?.status === 409
          ? 'This workspace has no completed analysis yet. Run an analysis, then download the report.'
          : error?.message || describeFailure('download the report', 0),
      );
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="t-ink text-lg font-semibold">Reports</h1>
      <Panel title="Download a report" caption="Six sections, from the last completed run">
      <StateBlock
        state={state === 'failed' ? 'error' : state === 'preparing' || state === 'downloading' ? 'loading' : 'populated'}
        error={state === 'failed' ? { message } : null}
        onRetry={failedStatus === 409 ? undefined : () => download('pdf')}
        loadingLabel={state === 'downloading' ? `Downloading ${name || 'the report'}…` : 'Preparing the report…'}
        minHeight="min-h-[8rem]"
      >
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => download('pdf')}
            className="rounded-md bg-brand-600 px-3 py-1.5 text-xs text-white hover:bg-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-400"
          >
            Download PDF
          </button>
          <button
            type="button"
            onClick={() => download('csv')}
            className="t-ink rounded-md border border-line px-3 py-1.5 text-xs font-medium hover:opacity-80 focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            Download CSV
          </button>
        </div>
        {message && state === 'done' ? (
          <p className="t-muted mt-2 text-xs" role="status">
            {message}{' '}
            {link ? (
              <a href={link} download={name || undefined} className="t-accent underline">
                {name}
              </a>
            ) : null}
          </p>
        ) : null}
      </StateBlock>

      {slug ? (
        <div className="mt-4 border-t border-line pt-3">
          <p className="t-muted text-xs">
            Anyone can send feedback through this workspace&rsquo;s public link:
          </p>
          <p className="t-ink mt-1 select-all break-all font-mono text-xs">
            {typeof window !== 'undefined' ? window.location.origin : ''}/f/{slug}
          </p>
        </div>
      ) : null}
      </Panel>
    </div>
  );
}