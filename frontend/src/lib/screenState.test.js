import { describe, expect, it } from 'vitest';
import { stateFor, stateFromDashboard } from '../lib/screenState';

describe('stateFor', () => {
  it('puts a running analysis first, whatever else is true', () => {
    expect(stateFor({ running: true, pending: true, error: new Error('x'), empty: true })).toBe('running');
  });

  it('reports loading before error, so a retry does not flash an old failure', () => {
    expect(stateFor({ pending: true, error: new Error('x') })).toBe('loading');
  });

  it('reports the remaining states in order', () => {
    expect(stateFor({ error: new Error('x') })).toBe('error');
    expect(stateFor({ empty: true })).toBe('empty');
    expect(stateFor({ partial: true })).toBe('partial');
    expect(stateFor({})).toBe('populated');
  });
});

describe('stateFromDashboard', () => {
  const full = {
    runId: 'run-1',
    loved: [{}],
    complained: [{}],
    recommendations: [{}],
    trends: [{}],
  };

  it('is empty with no completed run', () => {
    expect(stateFromDashboard({ runId: null })).toBe('empty');
  });

  it('is running while a run streams, even with a full payload on hand', () => {
    expect(stateFromDashboard(full, { running: true })).toBe('running');
  });

  it('is partial when some panels are bare', () => {
    expect(stateFromDashboard({ ...full, trends: [] })).toBe('partial');
  });

  it('is populated when every panel has something', () => {
    expect(stateFromDashboard(full)).toBe('populated');
  });
});
