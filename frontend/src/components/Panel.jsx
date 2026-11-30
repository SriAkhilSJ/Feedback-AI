import React from 'react';

/**
 * A titled region whose height does not jump between states (NFR13.2).
 *
 * The heading uses the display face and a tight tracking; the eyebrow above it is the
 * only uppercase text on a screen, which is what keeps the hierarchy readable when a
 * page holds five or six panels.
 */
export default function Panel({ title, caption = null, eyebrow = null, eyebrowTone = null, actions = null, children, minHeight = 'min-h-[10rem]' }) {
  const eyebrowClass =
    eyebrowTone === 'pos' ? 't-pos' : eyebrowTone === 'neg' ? 't-neg' : 't-accent';
  return (
    <section
      className={`rounded-xl border border-line bg-surface p-5 shadow-premium dark:shadow-none ${minHeight}`}
    >
      <header className="mb-4 flex items-start justify-between gap-3">
        <div className="min-w-0">
          {eyebrow ? (
            <p className={`${eyebrowClass} mb-1 text-[10px] font-semibold uppercase tracking-[0.14em]`}>
              {eyebrow}
            </p>
          ) : null}
          <h2 className="t-ink truncate font-display text-[15px] font-semibold tracking-tight">
            {title}
          </h2>
          {caption ? (
            <p className="t-muted mt-1 text-xs leading-relaxed">{caption}</p>
          ) : null}
        </div>
        {actions}
      </header>
      {children}
    </section>
  );
}
