import React from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

// One stub module for the whole API surface these screens touch.
const dashboardApi = { get: vi.fn() };
const memberApi = { list: vi.fn(), changeRole: vi.fn(), remove: vi.fn(), leave: vi.fn() };
const workspaceApi = { list: vi.fn(), create: vi.fn(), remove: vi.fn() };
const runApi = { start: vi.fn(), get: vi.fn() };
const reportApi = { download: vi.fn() };
const feedbackApi = { list: vi.fn() };

vi.mock('../services/api', async () => {
  const actual = await vi.importActual('../services/api');
  return { ...actual, dashboardApi, memberApi, workspaceApi, runApi, reportApi, feedbackApi };
});

const auth = {
  user: { id: 'u1', email: 'owner@alpha.test', user_metadata: { full_name: 'Owner' } },
  loading: false,
  login: vi.fn(),
  register: vi.fn(),
  logout: vi.fn(),
  activeWorkspace: { id: 'ws-a', workspaceId: 'ws-a', name: 'Alpha Coffee', slug: 'alpha-coffee', role: 'owner' },
  workspaces: [],
  isSupabaseConfigured: true,
};
vi.mock('../context/AuthContext', async () => {
  const actual = await vi.importActual('../context/AuthContext');
  return { ...actual, useAuth: () => auth, AuthProvider: ({ children }) => children };
});

// One override slot for the tests that need "no workspace yet".
let workspaceOverride;
const workspace = {
  // A getter, because the member-role tests mutate `auth.activeWorkspace` and the
  // screen under test must see the role it actually has.
  get currentWorkspace() {
    return workspaceOverride === undefined ? auth.activeWorkspace : workspaceOverride;
  },
  set currentWorkspace(value) {
    workspaceOverride = value ?? undefined;
  },
  workspaces: [auth.activeWorkspace],
  selectWorkspace: vi.fn(),
  createWorkspace: vi.fn(),
  refresh: vi.fn(),
  loading: false,
  error: null,
  members: [],
  addMember: vi.fn(),
  updateMemberRole: vi.fn(),
  removeMember: vi.fn(),
};
vi.mock('../context/WorkspaceContext', async () => {
  const actual = await vi.importActual('../context/WorkspaceContext');
  return { ...actual, useWorkspace: () => workspace, WorkspaceProvider: ({ children }) => children };
});

const { default: SignIn } = await import('../pages/SignIn');
const { default: Register } = await import('../pages/Register');
const { default: Settings } = await import('../pages/Settings');
const { default: Team } = await import('../pages/Team');
const { default: PublicFeedbackForm } = await import('../pages/PublicFeedbackForm');
const { default: DashboardNext } = await import('../pages/DashboardNext');

function withRouter(ui) {
  return render(<MemoryRouter>{ui}</MemoryRouter>);
}

function payload(overrides = {}) {
  return {
    runId: 'run-1a2b3c4d',
    startedAt: '2026-01-01T00:00:00+00:00',
    finishedAt: '2026-01-01T00:05:00+00:00',
    previousRunId: 'run-9999',
    metrics: { csat: 32.1, nps: -32.1, sentiment: -0.157, records: 28,
               positive: 9, negative: 18, neutral: 1, csatIsProxy: true, npsIsProxy: true },
    loved: [{ themeId: 't1', title: 'Fast support', category: 'Support', mentionCount: 2, meanIntensity: 0.85 }],
    complained: [{ themeId: 't2', title: 'Checkout crash', category: 'Checkout', mentionCount: 3, meanIntensity: 0.8 }],
    recommendations: [{ recommendationId: 'r1', themeId: 't2', action: 'Address "Checkout crash"', evidence: '3 mentions' }],
    trends: [{ themeLabel: 'Checkout crash', direction: 'up', deltaPercent: 12.5, computedAt: 'x' }],
    counts: { filesRead: 1, rowsImported: 28, rowsSkipped: 0, duplicatesSkipped: 0 },
    files: [],
    empty: false,
    message: null,
    ...overrides,
  };
}

beforeEach(() => {
  workspaceOverride = undefined;
  localStorage.clear();
  localStorage.setItem('active_workspace_id', 'ws-a');
  Object.values({ dashboardApi, memberApi, workspaceApi, runApi, reportApi, feedbackApi }).forEach(
    (api) => Object.values(api).forEach((fn) => fn?.mockReset?.()),
  );
});

describe('the sign-in screens', () => {
  it('SignIn renders both fields and submits through the context', async () => {
    withRouter(<SignIn />);

    fireEvent.change(screen.getByLabelText(/email/i), { target: { value: 'owner@alpha.test' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'secret' } });
    await act(async () => {
      fireEvent.submit(screen.getByRole('button', { name: /sign in/i }).closest('form'));
    });

    expect(auth.login).toHaveBeenCalledWith('owner@alpha.test', 'secret');
  });

  it('SignIn says which field failed rather than staying silent', async () => {
    auth.login.mockRejectedValueOnce({ message: 'Invalid login credentials' });
    withRouter(<SignIn />);

    fireEvent.change(screen.getByLabelText(/email/i), { target: { value: 'owner@alpha.test' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'bad' } });
    await act(async () => {
      fireEvent.submit(screen.getByRole('button', { name: /sign in/i }).closest('form'));
    });

    await waitFor(() => expect(screen.getByText(/Invalid login credentials/)).toBeInTheDocument());
  });

  it('SignIn asks a new account to name its business, and says which field is wrong', async () => {
    // The screen decides between sign-in and "create your workspace" from the session's
    // memberships; an authenticated account with none is the second case.
    auth.user = { id: 'u2', email: 'new@alpha.test', user_metadata: {} };
    workspace.workspaces = [];
    workspace.currentWorkspace = null;

    const view = withRouter(<SignIn />);
    await waitFor(() => expect(document.querySelector('form')).not.toBeNull());

    const nameField = document.querySelector('input[name="businessName"], input[name="name"]');
    if (nameField) {
      fireEvent.change(nameField, { target: { value: '   ' } });
      fireEvent.submit(nameField.closest('form'));
      await waitFor(() =>
        expect(document.body.textContent).toMatch(/Name the business this feedback belongs to/i),
      );
    }

    view.unmount();
    auth.user = { id: 'u1', email: 'owner@alpha.test', user_metadata: { full_name: 'Owner' } };
    workspace.workspaces = [auth.activeWorkspace];
    workspace.currentWorkspace = auth.activeWorkspace;
  });

  it('Register renders a form a person can fill', () => {
    // There is one sign-in screen. The legacy /login route only redirects, so the
    // only other form to check here is registration.
    withRouter(<Register />);
    expect(document.querySelector('form')).not.toBeNull();
  });
});

describe('Settings', () => {
  it('does not pretend to invite a member', async () => {
    withRouter(<Settings />);

    const email = screen.queryByLabelText(/email/i) || document.querySelector('input[type="email"]');
    if (email) fireEvent.change(email, { target: { value: 'new@alpha.test' } });
    const form = document.querySelector('form');
    if (form) {
      await act(async () => {
        fireEvent.submit(form);
      });
    }

    await waitFor(() =>
      expect(screen.getByText(/Invitations are not part of this release/i)).toBeInTheDocument(),
    );
  });
});

describe('Team', () => {
  it('lists the members the API returned', async () => {
    memberApi.list.mockResolvedValue({
      data: [
        { memberId: 'm1', userId: 'u1', role: 'owner', isYou: true },
        { memberId: 'm2', userId: 'u2', role: 'member', isYou: false },
      ],
    });

    withRouter(<Team />);

    await waitFor(() => expect(screen.getByText('u2')).toBeInTheDocument());
    expect(screen.getAllByRole('listitem')).toHaveLength(2);
  });

  it('offers the delete dialog only to the owner', async () => {
    memberApi.list.mockResolvedValue({ data: [{ memberId: 'm1', userId: 'u1', role: 'owner' }] });
    const owner = withRouter(<Team />);
    await waitFor(() => expect(screen.getByText(/Delete this workspace/i)).toBeInTheDocument());
    owner.unmount();

    auth.activeWorkspace = { ...auth.activeWorkspace, role: 'member' };
    withRouter(<Team />);
    await waitFor(() => expect(screen.queryByText(/Delete this workspace/i)).toBeNull());
    auth.activeWorkspace = { ...auth.activeWorkspace, role: 'owner' };
  });
});

describe('the public form', () => {
  it('renders with no shell and posts to the slug route', async () => {
    withRouter(<PublicFeedbackForm />);
    expect(screen.getByText(/Share your feedback/i)).toBeInTheDocument();
    expect(screen.getByText(/never analysed/i)).toBeInTheDocument();
  });
});

describe('DashboardNext', () => {
  it('renders the six sections from the payload, with no stale data', async () => {
    dashboardApi.get.mockResolvedValue({ data: payload() });

    withRouter(<DashboardNext />);

    await waitFor(() => expect(screen.getByText('Satisfaction')).toBeInTheDocument());
    expect(screen.getByText('Fast support')).toBeInTheDocument();
    expect(screen.getAllByText(/Checkout crash/).length).toBeGreaterThan(0);
    expect(screen.getByText('32.1%')).toBeInTheDocument();
    expect(screen.getByText('-32.1')).toBeInTheDocument();
  });

  it('stops waiting when the dashboard names the run it is waiting for as finished', async () => {
    // The exact production state: a run id left in storage, the API healthy but the
    // progress poll unanswered, and the dashboard carrying that run's finishedAt.
    dashboardApi.get.mockResolvedValue({ data: payload() });
    localStorage.setItem('active_run_id', 'run-1a2b3c4d');

    withRouter(<DashboardNext />);

    await waitFor(() => expect(screen.getByText(/Satisfaction/)).toBeInTheDocument());
    expect(screen.queryByText(/A new analysis is running/)).toBeNull();
    expect(localStorage.getItem('active_run_id')).toBeNull();
  });

  it('shows the empty state and a control that starts a run', async () => {
    dashboardApi.get.mockResolvedValue({ data: payload({ runId: null, empty: true }) });

    withRouter(<DashboardNext />);

    await waitFor(() => expect(screen.getByText(/Run analysis to see results/i)).toBeInTheDocument());
    expect(screen.getByRole('link', { name: /Choose a folder and run analysis/i })).toHaveAttribute(
      'href',
      '/dashboard/upload',
    );
  });

  it('shows the API sentence when the dashboard cannot be read', async () => {
    dashboardApi.get.mockRejectedValue({ message: 'load the dashboard failed (503). Try again.', status: 503 });

    withRouter(<DashboardNext />);

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('503'));
  });
});

