/** One formatter, so the paper, the CSV and the screen agree (BR11.17, NFR13.18). */
export function formatFigure(value, { unit = null, places = null, signed = false } = {}) {
  if (value === null || value === undefined) return 'n/a';
  if (typeof value !== 'number') return String(value);
  const rendered = places === null ? String(value) : value.toFixed(places);
  const signedText = signed && value > 0 ? `+${rendered}` : rendered;
  return unit === '%' ? `${signedText}%` : signedText;
}

/** A deterministic, greppable label for a theme or a category. */
export function prettyCategory(category) {
  if (!category) return 'Uncategorised';
  return String(category);
}

export function directionLabel(direction) {
  if (direction === 'up') return 'more often';
  if (direction === 'down') return 'less often';
  return 'unchanged';
}
