interface ScreenFrameProps {
  /** The window title over the screenshot. */
  title: string;
  src: string;
  alt: string;
  /** Load at once: the first screenshot a visitor sees. */
  eager?: boolean;
}

/** A screenshot of the app in a plain window frame. */
export function ScreenFrame({ title, src, alt, eager = false }: ScreenFrameProps) {
  return (
    <figure className="overflow-hidden rounded-2xl border border-line-strong bg-surface shadow-pop">
      <figcaption className="flex items-center gap-1.5 border-b border-line bg-surface-2 px-3.5 py-2.5">
        <span aria-hidden="true" className="size-2.5 rounded-full bg-line-strong" />
        <span aria-hidden="true" className="size-2.5 rounded-full bg-line-strong" />
        <span aria-hidden="true" className="size-2.5 rounded-full bg-line-strong" />
        <span className="ml-3 truncate font-mono text-xs text-muted">{title}</span>
      </figcaption>
      <img
        src={src}
        alt={alt}
        width={1440}
        height={900}
        loading={eager ? 'eager' : 'lazy'}
        decoding="async"
        className="aspect-[16/10] w-full object-cover object-top-left"
      />
    </figure>
  );
}
