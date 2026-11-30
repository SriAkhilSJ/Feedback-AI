import React from 'react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import ReportPanel from './ReportPanel';
import { reportApi } from '../services/api';

vi.mock('../services/api', async () => {
  const actual = await vi.importActual('../services/api');
  return {
    ...actual,
    reportApi: { download: vi.fn() },
  };
});

beforeEach(() => {
  reportApi.download.mockReset();
  global.URL.createObjectURL = vi.fn(() => 'blob:report');
  global.URL.revokeObjectURL = vi.fn();
});

describe('ReportPanel', () => {
  it('offers both formats', () => {
    render(<ReportPanel />);
    expect(screen.getByRole('button', { name: 'Download PDF' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Download CSV' })).toBeInTheDocument();
  });

  it('shows the server filename and confirms when the download lands', async () => {
    reportApi.download.mockResolvedValue({ blob: new Blob(['%PDF']), name: 'alpha-report-1a2b3c4d-2026-01-02.pdf' });

    render(<ReportPanel />);
    screen.getByRole('button', { name: 'Download PDF' }).click();

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Saved alpha-report-1a2b3c4d-2026-01-02.pdf.');
    });
    expect(reportApi.download).toHaveBeenCalledWith('pdf');
  });

  it('renders the API sentence and a Retry when the download fails', async () => {
    reportApi.download.mockRejectedValue({ message: 'download the report failed (503). Try again.', status: 503 });

    render(<ReportPanel />);
    screen.getByRole('button', { name: 'Download CSV' }).click();

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('download the report failed (503)');
    });

    reportApi.download.mockResolvedValue({ blob: new Blob(['%PDF']), name: 'report.pdf' });
    screen.getByRole('button', { name: 'Retry' }).click();
    await waitFor(() => expect(reportApi.download).toHaveBeenCalledWith('pdf'));
  });

  it('tells a workspace with no run to run an analysis, and offers no dead Retry', async () => {
    reportApi.download.mockRejectedValue({
      message: 'This workspace has no completed analysis yet.',
      status: 409,
    });

    render(<ReportPanel />);
    screen.getByRole('button', { name: 'Download PDF' }).click();

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(/run an analysis/i));
    expect(screen.queryByRole('button', { name: 'Retry' })).toBeNull();
  });
});
