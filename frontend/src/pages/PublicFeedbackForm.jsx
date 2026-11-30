import React, { useState } from 'react';
import axios from 'axios';

const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';
const BASE = configuredBaseUrl.replace(/\/+$/, '');

/**
 * The unauthenticated form (S6): no shell, no session, no workspace header.
 *
 * It posts to `/public/{slug}/feedback` with its own axios instance, so no
 * interceptor can attach a bearer or a tenant the visitor does not have.
 */
export default function PublicFeedbackForm() {
  const slug = window.location.pathname.replace(/^\/f\//, '');
  const [text, setText] = useState('');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [state, setState] = useState('idle');
  const [error, setError] = useState(null);

  async function submit(event) {
    event.preventDefault();
    setState('sending');
    setError(null);
    try {
      await axios.post(
        `${BASE}/public/${slug}/feedback`,
        { text, name: name || undefined, email: email || undefined },
        { headers: { 'Content-Type': 'application/json' }, timeout: 30000 },
      );
      setState('sent');
      setText('');
      setName('');
      setEmail('');
    } catch (caught) {
      setState('idle');
      setError(caught?.response?.data?.detail?.message || 'That could not be sent. Try again.');
    }
  }

  if (state === 'sent') {
    return (
      <main className="mx-auto max-w-xl px-4 py-16">
        <h1 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Thank you</h1>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">Your feedback was received.</p>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-xl px-4 py-16">
      <h1 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Share your feedback</h1>
      <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
        Your name and email are optional. They are never analysed — only your message is.
      </p>
      <form onSubmit={submit} className="mt-6 space-y-3">
        <label className="block text-xs text-slate-600 dark:text-slate-400" htmlFor="message">
          Your message
        </label>
        <textarea
          id="message"
          value={text}
          onChange={(event) => setText(event.target.value)}
          required
          rows={5}
          className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
        />
        <label className="block text-xs text-slate-600 dark:text-slate-400" htmlFor="name">
          Your name (optional)
        </label>
        <input
          id="name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
        />
        <label className="block text-xs text-slate-600 dark:text-slate-400" htmlFor="email">
          Your email (optional)
        </label>
        <input
          id="email"
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
        />
        {error ? (
          <p role="alert" className="text-xs text-rose-700 dark:text-rose-300">
            {error}
          </p>
        ) : null}
        <button
          type="submit"
          disabled={state === 'sending'}
          className="rounded-md bg-brand-600 px-4 py-2 text-sm text-white disabled:opacity-50"
        >
          {state === 'sending' ? 'Sending…' : 'Send feedback'}
        </button>
      </form>
    </main>
  );
}
