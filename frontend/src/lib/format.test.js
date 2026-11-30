import { describe, expect, it } from 'vitest';
import { formatFigure, directionLabel } from './format';

describe('formatFigure', () => {
  it('prints n/a for a null figure, never zero', () => {
    expect(formatFigure(null)).toBe('n/a');
    expect(formatFigure(undefined, { unit: '%' })).toBe('n/a');
  });

  it('keeps a real zero a measurement', () => {
    expect(formatFigure(0, { unit: '%', places: 1 })).toBe('0.0%');
  });

  it('prints at the stated precision, never float repr', () => {
    expect(formatFigure(0.4244444444444444, { places: 2 })).toBe('0.42');
    expect(formatFigure(0.1234, { places: 3 })).toBe('0.123');
  });

  it('signs a positive change and leaves a negative one alone', () => {
    expect(formatFigure(12.5, { places: 1, signed: true, unit: '%' })).toBe('+12.5%');
    expect(formatFigure(-12.5, { places: 1, signed: true, unit: '%' })).toBe('-12.5%');
  });

  it('passes a string through unchanged', () => {
    expect(formatFigure('a sentence')).toBe('a sentence');
  });
});

describe('directionLabel', () => {
  it('names the three directions in words', () => {
    expect(directionLabel('up')).toBe('more often');
    expect(directionLabel('down')).toBe('less often');
    expect(directionLabel(undefined)).toBe('unchanged');
  });
});
