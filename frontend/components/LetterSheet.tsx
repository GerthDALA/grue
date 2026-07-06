import type { ReactNode } from "react";
import { CraneMark } from "./CraneMark";

/**
 * The administration speaks in serif. Used exactly twice: the landing
 * Instructeur section and /app/verdict. Paragraph blocks fade up staggered
 * (the third orchestrated motion moment).
 */
export function LetterSheet({
  letterFr,
  animate = false,
  header,
  footer,
  className,
}: {
  letterFr: string;
  animate?: boolean;
  header?: ReactNode;
  footer?: ReactNode;
  className?: string;
}) {
  const blocks = letterFr
    .split(/\n{2,}/)
    .map((b) => b.trim())
    .filter(Boolean);

  return (
    <div
      className={`print-sheet rounded-xl border border-plume-18 bg-aile px-8 py-10 shadow-card sm:px-12 sm:py-12 ${className ?? ""}`}
    >
      <div className="flex items-start justify-between gap-6">
        <CraneMark size={16} className="text-plume" />
        {header}
      </div>
      <div className="type-letter mt-8 space-y-5 text-[17px] text-encre">
        {blocks.map((block, i) => (
          <p
            key={i}
            className={animate ? "anim-letter-block" : undefined}
            style={animate ? ({ "--stagger-i": i } as React.CSSProperties) : undefined}
          >
            {block.split("\n").map((line, j) => (
              <span key={j}>
                {j > 0 && <br />}
                {line}
              </span>
            ))}
          </p>
        ))}
      </div>
      {footer}
    </div>
  );
}
