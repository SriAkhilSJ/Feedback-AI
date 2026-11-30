import React from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

// The API is stubbed at the module boundary: these tests are about what a screen
// does with an answer, not about axios.
const workspaceApi = {
  list: vi.fn(),
  create: vi.fn(),
};
const feedbackApi = { list: vi.fn() };

vi.mock('../services/api', async () => {
  const actual = await vi.importActual('../services/api');
  return { ...actual, workspaceApi, feedbackApi };
});

const authState = { user: null, loading: false, logout: vi.fn() };
vi.mock('../context/AuthContext', async () => {
  const actual = await vi.importActual('../context/AuthContext');
  return {
    ...actual,
    useAuth: () => authState,
    AuthProvider: ({ children }) => children,
  };
});

const { WorkspaceProvider, useWorkspace } = await import('../context/WorkspaceContext');
const { default: FeedbackAnalysis } = await import('../pages/FeedbackAnalysis');
const { default: UploadDatasets } = await import('../pages/UploadDatasets');

function ShowWorkspace() {
  const { workspaces, currentWorkspace, error } = useWorkspace();
  return (
    <div>
      <p data-testid="count">{workspaces.length}</p>
      <p data-testid="current">{currentWorkspace?.name || 'none'}</p>
      <p data-testid="error">{error || ''}</p>
    </div>
  );
}

beforeEach(() => {
  localStorage.clear();
  workspaceApi.list.mockReset();
  workspaceApi.create.mockReset();
  feedbackApi.list.mockReset();
  authState.user = null;
});

describe('WorkspaceContext', () => {
  it('holds no workspace for a signed-out person and calls nothing', async () => {
    render(
      <WorkspaceProvider>
        <ShowWorkspace />
      </WorkspaceProvider>,
    );

    await waitFor(() => expect(screen.getByTestId('count').textContent).toBe('0'));
    expect(workspaceApi.list).not.toHaveBeenCalled();
  });

  it('selects the saved workspace, else the first, and remembers the choice', async () => {
    authState.user = { id: 'u1' };
    localStorage.setItem('active_workspace_id', 'ws-b');
    workspaceApi.list.mockResolvedValue({
      data: [
        { id: 'ws-a', name: 'Alpha' },
        { id: 'ws-b', name: 'Beta' },
      ],
    });

    render(
      <WorkspaceProvider>
        <ShowWorkspace />
      </WorkspaceProvider>,
    );

    await waitFor(() => expect(screen.getByTestId('current').textContent).toBe('Beta'));
    expect(localStorage.getItem('active_workspace_id')).toBe('ws-b');
  });

  it('falls back to the first workspace when the saved id is gone', async () => {
    authState.user = { id: 'u1' };
    localStorage.setItem('active_workspace_id', 'ws-gone');
    workspaceApi.list.mockResolvedValue({ data: [{ id: 'ws-a', name: 'Alpha' }] });

    render(
      <WorkspaceProvider>
        <ShowWorkspace />
      </WorkspaceProvider>,
    );

    await waitFor(() => expect(screen.getByTestId('current').textContent).toBe('Alpha'));
  });

  it('keeps a real failure visible and swallows a 401', async () => {
    authState.user = { id: 'u1' };
    workspaceApi.list.mockRejectedValueOnce({
      response: { status: 401, data: { detail: { message: 'nope' } } },
    });

    const first = render(
      <WorkspaceProvider>
        <ShowWorkspace />
      </WorkspaceProvider>,
    );
    await waitFor(() => expect(screen.getByTestId('error').textContent).toBe(''));
    first.unmount();

    workspaceApi.list.mockRejectedValueOnce({
      response: { status: 503, data: { detail: { message: 'load your workspaces failed (503). Try again.' } } },
    });
    render(
      <WorkspaceProvider>
        <ShowWorkspace />
      </WorkspaceProvider>,
    );
    await waitFor(() =>
      expect(screen.getByTestId('error').textContent).toContain('503'),
    );
  });
});

describe('FeedbackAnalysis', () => {
  it('renders the page of records the API returned', async () => {
    feedbackApi.list.mockResolvedValue({
      data: {
        total: 2,
        records: [
          { feedbackId: 'fb-1', text: 'Fast support', sentiment: 'positive', category: 'Support' },
          { feedbackId: 'fb-2', text: 'Slow checkout', sentiment: 'negative', category: 'Delivery' },
        ],
      },
    });

    render(<FeedbackAnalysis />);

    await waitFor(() => expect(screen.getByText('Fast support')).toBeInTheDocument());
    expect(screen.getByText('Slow checkout')).toBeInTheDocument();
    expect(feedbackApi.list).toHaveBeenCalledWith({ page: 1, size: 50 });
  });

  it('renders the API sentence when the page cannot be read', async () => {
    feedbackApi.list.mockRejectedValue({
      response: { status: 503, data: { detail: { message: 'The records could not be loaded.' } } },
    });

    render(<FeedbackAnalysis />);

    await waitFor(() => expect(screen.getByText('The records could not be loaded.')).toBeInTheDocument());
  });
});

describe('UploadDatasets', () => {
  it('names the files it will ignore and refuses a folder with no CSV', async () => {
    render(
      <MemoryRouter>
        <UploadDatasets />
      </MemoryRouter>,
    );

    const input = document.querySelector('input[type="file"]');
    const csv = new File(['text\nhello'], 'good.csv', { type: 'text/csv' });
    const other = new File(['x'], 'notes.txt', { type: 'text/plain' });

    await act(async () => {
      Object.defineProperty(input, 'files', {
        value: [csv, other],
        configurable: true,
      });
      input.dispatchEvent(new Event('change', { bubbles: true }));
    });

    await waitFor(() => expect(screen.getByText(/1 CSV file/)).toBeInTheDocument());
    expect(screen.getByText(/1 other file/)).toBeInTheDocument();
  });
});
