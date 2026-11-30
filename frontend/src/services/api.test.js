import { describe, expect, it } from 'vitest';
import { ApiError, describeFailure, filenameFromDisposition, DEFAULT_TIMEOUT_MS, REPORT_TIMEOUT_MS } from './api';

describe('filenameFromDisposition', () => {
  it('takes the server filename, quoted or bare', () => {
    expect(filenameFromDisposition('attachment; filename="alpha-coffee-report-1a2b3c4d-2026-01-02.pdf"')).toBe(
      'alpha-coffee-report-1a2b3c4d-2026-01-02.pdf',
    );
    expect(filenameFromDisposition('attachment; filename=report.csv')).toBe('report.csv');
  });

  it('falls back to a fixed name, never to anything the client composed', () => {
    expect(filenameFromDisposition(null, 'report')).toBe('report');
    expect(filenameFromDisposition('attachment', 'report')).toBe('report');
  });
});

describe('describeFailure', () => {
  it('names the action and the status', () => {
    expect(describeFailure('delete the workspace', 503)).toBe('delete the workspace failed (503). Try again.');
  });

  it('has a connection sentence when there is no status', () => {
    expect(describeFailure('load the dashboard', 0)).toContain('Check your connection');
  });
});

describe('ApiError', () => {
  it('carries the status a screen branches on', () => {
    const error = new ApiError(403, 'Your role (member) may not export the records.');
    expect(error.status).toBe(403);
    expect(error.message).toContain('may not export');
    expect(error).toBeInstanceOf(Error);
  });
});

describe('timeouts', () => {
  it('are the ones the design fixed: 30 s for a read, 60 s for a report', () => {
    expect(DEFAULT_TIMEOUT_MS).toBe(30000);
    expect(REPORT_TIMEOUT_MS).toBe(60000);
  });
});
