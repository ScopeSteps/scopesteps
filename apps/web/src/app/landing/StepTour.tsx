import { useId, useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';

import { screenshotUrl, STEPS, VIDEOS, watchUrl } from '@/app/landing/content';
import { ScreenFrame } from '@/app/landing/ScreenFrame';
import { cx } from '@/lib/cx';

const NEXT_KEYS = new Set(['ArrowDown', 'ArrowRight']);
const PREVIOUS_KEYS = new Set(['ArrowUp', 'ArrowLeft']);

/** The six steps as tabs; the chosen one shows its real screen and a link to its video. */
export function StepTour() {
  const [selected, setSelected] = useState(0);
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);
  const id = useId();
  const step = STEPS[selected] ?? STEPS[0];
  const video = VIDEOS[step.video];

  function onKeyDown(event: KeyboardEvent) {
    let next: number;
    if (NEXT_KEYS.has(event.key)) {
      next = (selected + 1) % STEPS.length;
    } else if (PREVIOUS_KEYS.has(event.key)) {
      next = (selected - 1 + STEPS.length) % STEPS.length;
    } else if (event.key === 'Home') {
      next = 0;
    } else if (event.key === 'End') {
      next = STEPS.length - 1;
    } else {
      return;
    }
    event.preventDefault();
    setSelected(next);
    tabs.current[next]?.focus();
  }

  return (
    <div className="mt-10 grid items-start gap-6 lg:grid-cols-[minmax(0,360px)_minmax(0,1fr)] lg:gap-10">
      <div
        role="tablist"
        aria-label="How ScopeSteps works"
        aria-orientation="vertical"
        onKeyDown={onKeyDown}
        className="flex snap-x gap-2 overflow-x-auto pb-1.5 lg:flex-col lg:overflow-visible"
      >
        {STEPS.map((s, index) => (
          <button
            key={s.title}
            ref={(element) => {
              tabs.current[index] = element;
            }}
            type="button"
            role="tab"
            id={`${id}-tab-${String(index)}`}
            aria-controls={`${id}-panel`}
            aria-selected={index === selected}
            tabIndex={index === selected ? 0 : -1}
            onClick={() => {
              setSelected(index);
            }}
            className={cx(
              'grid min-w-56 cursor-pointer snap-start grid-cols-[32px_1fr] items-start gap-3 rounded-xl border p-3.5 text-left',
              index === selected
                ? 'border-accent bg-surface shadow-raised'
                : 'border-transparent hover:border-line hover:bg-surface',
            )}
          >
            <span
              className={cx(
                'grid size-8 place-items-center rounded-lg font-mono font-bold tabular-nums',
                index === selected ? 'bg-accent text-accent-fg' : 'bg-accent-soft text-accent-ink',
              )}
            >
              {index + 1}
            </span>
            <span>
              <span className="block font-semibold">{s.title}</span>
              <span className="block text-[13px] text-muted">{s.hint}</span>
            </span>
          </button>
        ))}
      </div>
      <div
        role="tabpanel"
        id={`${id}-panel`}
        aria-labelledby={`${id}-tab-${String(selected)}`}
        className="lg:sticky lg:top-24"
      >
        <ScreenFrame
          title={`ScopeSteps · ${step.screen}`}
          src={screenshotUrl(step.screenshot)}
          alt={`ScopeSteps screen: ${step.title}`}
        />
        <div className="mt-4 flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
          <p className="max-w-[60ch] text-muted">{step.text}</p>
          <a
            className="font-semibold whitespace-nowrap text-accent-ink underline"
            href={watchUrl(video)}
          >
            Watch: {video.title} ({video.duration})
          </a>
        </div>
      </div>
    </div>
  );
}
