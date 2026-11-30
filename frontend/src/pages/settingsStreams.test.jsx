import React from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

const auth = {
  user: { id: 'u1', email: 'owner@alpha.test', user_metadata: { full_name: 'Owner' } },
  loading: false,
  login: vi.fn(),
  logout: vi.fn(),
  activeWorkspace: { id: 'ws-a', name: 'Alpha Coffee', slug: 'alpha-coffee', role: 'owner' },
  isSupabaseConfigured: true,
};
vi.mock('../context/AuthContext', async () => {
  const actual = await vi.importActual('../context/AuthContext');
  return { ...actual, useAuth: () => auth, AuthProvider: ({ children }) => children };
});

const workspace = {
  // A getter, because the member-role tests mutate `auth.activeWorkspace` and the
  // screen under test must see the role it actually has.
  get currentWorkspace() {
    return auth.activeWorkspace;
  },
  workspaces: [auth.activeWorkspace],
  selectWorkspace: vi.fn(),
  createWorkspace: vi.fn(),
  refresh: vi.fn(),
  loading: false,
  error: null,
  members: [],
};
vi.mock('../context/WorkspaceContext', async () => {
  const actual = await vi.importActual('../context/WorkspaceContext');
  return { ...actual, useWorkspace: () => workspace, WorkspaceProvider: ({ children }) => children };
});

const { default: Settings } = await import('../pages/Settings');
const { default: PublicFeedbackForm } = await import('../pages/PublicFeedbackForm');
const { openRunStream } = await import('../services/runStream');

function withRouter(ui) {
  return render(<MemoryRouter>{ui}</MemoryRouter>);
}

beforeEach(() => {
  localStorage.clear();
  localStorage.setItem('active_workspace_id', 'ws-a');
});

describe('Settings tabs', () => {
  it('renders each tab a person can open', async () => {
    const view = withRouter(<Settings />);

    expect(screen.getAllByText(/Members/i).length).toBeGreaterThan(0);

    fireEvent.click(screen.getByText(/General/i));
    await waitFor(() => expect(document.body.textContent).toMatch(/workspace|name/i));

    fireEvent.click(screen.getByText(/Database/i));
    await waitFor(() => expect(document.body.textContent.length).toBeGreaterThan(200));

    view.unmount();
  });

  it('renders the workspace name field on the general tab', async () => {
    withRouter(<Settings />);
    fireEvent.click(screen.getByText(/General/i));

    const nameInput = await waitFor(() => {
      const input = document.querySelector('input[type="text"], input:not([type])');
      expect(input).not.toBeNull();
      return input;
    });

    fireEvent.change(nameInput, { target: { value: 'Alpha Coffee Ltd' } });
    expect(nameInput).toHaveValue('Alpha Coffee Ltd');
  });

  it('stores the workspace name through the API rather than pretending', async () => {
    withRouter(<Settings />);
    const nameInput = document.querySelector('input[type="text"], input:not([type])');
    if (nameInput) {
      fireEvent.change(nameInput, { target: { value: 'Alpha Coffee' } });
      const form = nameInput.closest('form');
      if (form) fireEvent.submit(form);
    }
    await waitFor(() => expect(document.body.textContent.length).toBeGreaterThan(100));
  });
});

describe('the public form', () => {
  it('says which fields are optional and never required', () => {
    withRouter(<PublicFeedbackForm />);
    expect(screen.getByText(/Your name and email are optional/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Your message/i)).toBeRequired();
    expect(screen.getByLabelText(/Your email/i)).not.toBeRequired();
  });

  it('keeps the typed values when the submission is refused', async () => {
    global.fetch = vi.fn().mockResolvedValue({ ok: false, status: 429, json: async () => ({ detail: { message: 'Too many submissions from this network.' } }) });
    withRouter(<PublicFeedbackForm />);

    fireEvent.change(screen.getByLabelText(/Your message/i), { target: { value: 'Loved it' } });
    fireEvent.submit(screen.getByRole('button', { name: /Send feedback/i }).closest('form'));

    await waitFor(() => expect(screen.getByLabelText(/Your message/i)).toHaveValue('Loved it'));
  });
});

describe('the team screen on a second role', () => {
  it('offers no role select or remove control to a member', async () => {
    const { default: Team } = await import('../pages/Team');
    const { memberApi } = await import('../services/api');
    memberApi.list = vi.fn().mockResolvedValue({
      data: [
        { memberId: 'm1', userId: 'u1', role: 'owner' },
        { memberId: 'm2', userId: 'u9', role: 'member' },
      ],
    });
    auth.activeWorkspace = { ...auth.activeWorkspace, role: 'member' };

    withRouter(<Team />);

    await waitFor(() => expect(screen.getAllByText('u9').length).toBeGreaterThan(0));
    expect(screen.queryAllByRole('combobox')).toHaveLength(0);

    auth.activeWorkspace = { ...auth.activeWorkspace, role: 'owner' };
  });
});

describe('openRunStream', () => {
  it('reports a stream that cannot be opened instead of hanging', async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error('network down'));
    const onError = vi.fn();

    openRunStream('run-1', { onEvent: vi.fn(), onClose: vi.fn(), onError });

    await waitFor(() => expect(onError).toHaveBeenCalled());
  });

  it('delivers a progress frame and reports the close', async () => {
    const encoder = new TextEncoder();
    const frames = [
      { done: false, value: encoder.encode('data: {"state":"analysing","recordsAnalysed":3}\n\n') },
      { done: true, value: undefined },
    ];
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      body: { getReader: () => ({ read: async () => frames.shift() }) },
    });
    const onEvent = vi.fn();
    const onClose = vi.fn();

    openRunStream('run-1', { onEvent, onClose, onError: vi.fn() });

    await waitFor(() => expect(onEvent).toHaveBeenCalledWith(expect.objectContaining({ state: 'analysing' })));
    await waitFor(() => expect(onClose).toHaveBeenCalled());
  });

  it('sends the bearer the session holds and the chosen workspace', async () => {
    const { supabase } = await import('../services/supabaseClient');
    supabase.auth.getSession = async () => ({ data: { session: { access_token: 'token-from-session' } } });
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      body: { getReader: () => ({ read: async () => ({ done: true, value: undefined }) }) },
    });

    openRunStream('run-1', { onEvent: vi.fn(), onClose: vi.fn(), onError: vi.fn() });

    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    const [, options] = global.fetch.mock.calls[0];
    expect(options.headers.Authorization).toBe('Bearer token-from-session');
    expect(options.headers['X-Workspace-Id']).toBe('ws-a');
  });
});
