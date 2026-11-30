import React, { useMemo, useRef, useState } from 'react';

const ROW_HEIGHT = 44;
const WINDOW = 40;
const OVERSCAN = 10;

/**
 * Every row in the array, a bounded slice in the DOM (NFR13.5, NFR13.25).
 *
 * Themes may not be truncated (FR4.6), so a pager is not an option; the answer is
 * a window over the full array. The scroll container's height reflects the whole
 * list, so dragging the scrollbar does not lie about how much there is.
 */
export default function WindowedList({ items, renderRow, label, rowHeight = ROW_HEIGHT }) {
  const [offset, setOffset] = useState(0);
  const scrollRef = useRef(null);

  const total = items.length;
  const start = Math.max(0, offset - OVERSCAN);
  const end = Math.min(total, offset + WINDOW + OVERSCAN);

  const visible = useMemo(() => items.slice(start, end), [items, start, end]);

  if (total === 0) return null;

  return (
    <div
      ref={scrollRef}
      className="max-h-[28rem] overflow-y-auto focus:outline-none focus:ring-2 focus:ring-brand-500"
      style={{ position: 'relative' }}
      tabIndex={0}
      role="list"
      aria-label={label}
      aria-rowcount={total}
      onScroll={(event) => {
        const next = Math.floor(event.currentTarget.scrollTop / rowHeight);
        if (next !== offset) setOffset(next);
      }}
    >
      <div style={{ height: total * rowHeight, position: 'relative' }}>
        <div style={{ transform: `translateY(${start * rowHeight}px)` }}>
          {visible.map((item, index) => (
            <div key={start + index} style={{ height: rowHeight }} role="listitem">
              {renderRow(item, start + index)}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
