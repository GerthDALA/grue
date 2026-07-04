/**
 * The crane mark — grue cendrée reduced to two calm strokes: beak → neck →
 * body → drooping bustle, and the standing leg. The crown is the single red
 * dot. Drawn once, reused at exactly three scales (nav 28px, hero ghost,
 * report header 16px).
 */

export function CraneMark({
  size = 28,
  className,
  title = "Grue",
}: {
  size?: number;
  className?: string;
  title?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      role="img"
      aria-label={title}
      className={className}
    >
      {/* beak → head → S-neck → back → drooping bustle, one continuous stroke */}
      <path
        d="M53 15 L44.5 15.2 C41.6 15.3 40 16.6 39.4 19.2 C38.4 23.4 38.6 28.6 36.6 32.4 C34.6 36.2 30.8 38.6 26.2 39.2 C21.4 39.8 17 38.6 14.6 35.8 C13 33.9 11 34.8 9.2 38.2"
        stroke="currentColor"
        strokeWidth="2.9"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* the standing leg */}
      <path d="M26.8 39.4 L26 57.5" stroke="currentColor" strokeWidth="2.9" strokeLinecap="round" />
      {/* the crown — the one drop of red */}
      <circle cx="44" cy="11.6" r="2.5" fill="var(--couronne)" />
    </svg>
  );
}

/** Nav lockup: 28px mark + wordmark. */
export function CraneWordmark({ className }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2 ${className ?? ""}`}>
      <CraneMark size={28} className="text-encre" />
      <span className="type-title text-[22px] leading-none tracking-tight">Grue</span>
    </span>
  );
}
