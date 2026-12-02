import { useState } from 'react';

import { screenshotUrl, watchUrl } from '@/app/landing/content';
import type { Video } from '@/app/landing/content';
import { cx } from '@/lib/cx';

// Privacy-enhanced mode: YouTube sets no cookies until the viewer plays the video.
const EMBED_ORIGIN = 'https://www.youtube-nocookie.com';

interface VideoFacadeProps {
  video: Video;
  /** The large first card, with the text beside the video on wide screens. */
  featured?: boolean;
}

/**
 * A video card that loads nothing from YouTube until the viewer chooses to play it. Before that
 * it is our own screenshot and a play button; after, the YouTube player in its place.
 */
export function VideoFacade({ video, featured = false }: VideoFacadeProps) {
  const [playing, setPlaying] = useState(false);
  return (
    <article
      className={cx(
        'overflow-hidden rounded-2xl border border-line bg-surface',
        featured && 'sm:col-span-2 lg:col-span-3 lg:grid lg:grid-cols-[2fr_1fr] lg:items-center',
      )}
    >
      <div className="relative aspect-video bg-surface-2">
        {playing ? (
          <iframe
            className="absolute inset-0 size-full"
            src={`${EMBED_ORIGIN}/embed/${video.youtubeId}?autoplay=1&rel=0`}
            title={`ScopeSteps video: ${video.title}`}
            allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
            allowFullScreen
            referrerPolicy="strict-origin-when-cross-origin"
          />
        ) : (
          <button
            type="button"
            className="group absolute inset-0 cursor-pointer"
            aria-label={`Play ${video.title}, ${video.duration}`}
            onClick={() => {
              setPlaying(true);
            }}
          >
            <img
              src={screenshotUrl(video.poster)}
              alt=""
              loading="lazy"
              decoding="async"
              width={1440}
              height={900}
              className="size-full object-cover object-top-left"
            />
            <span className="absolute inset-0 grid place-items-center">
              <span className="grid size-14 place-items-center rounded-full bg-accent text-accent-fg shadow-pop transition-transform group-hover:scale-105 motion-reduce:transition-none">
                <svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M8 5.5v13l10.5-6.5z" fill="currentColor" />
                </svg>
              </span>
            </span>
            <span className="absolute right-2.5 bottom-2.5 rounded-md bg-surface px-1.5 py-0.5 font-mono text-xs tabular-nums">
              {video.duration}
            </span>
          </button>
        )}
      </div>
      <div className={cx('flex flex-col gap-1 p-4', featured && 'lg:p-7')}>
        <h3 className={cx('font-bold', featured ? 'text-xl' : 'text-base')}>{video.title}</h3>
        <p className="text-muted">{video.summary}</p>
        <a
          className="mt-1 text-[13px] font-semibold text-accent-ink underline"
          href={watchUrl(video)}
        >
          Watch on YouTube<span className="sr-only">: {video.title}</span>
        </a>
      </div>
    </article>
  );
}
