import Link from "next/link";
import type { ComponentProps, ReactNode } from "react";

/* Small shared primitives. The rule of red lives here: PrimaryButton is one
   of the at-most-two --couronne elements a viewport may carry. */

const primaryClasses =
  "inline-flex items-center justify-center gap-2 rounded-lg bg-couronne text-aile " +
  "px-5 py-3 text-[15px] font-[550] leading-none transition-[background,transform] " +
  "duration-150 ease-out hover:bg-[#a92724] active:scale-[0.99] disabled:opacity-50 " +
  "disabled:pointer-events-none";

const quietClasses =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-plume-40 " +
  "bg-aile text-encre px-5 py-3 text-[15px] font-[500] leading-none transition-colors " +
  "duration-150 ease-out hover:border-plume disabled:opacity-50 disabled:pointer-events-none";

export function PrimaryButton(props: ComponentProps<"button">) {
  const { className, ...rest } = props;
  return <button {...rest} className={`${primaryClasses} ${className ?? ""}`} />;
}

export function PrimaryLink(props: ComponentProps<typeof Link>) {
  const { className, ...rest } = props;
  return <Link {...rest} className={`${primaryClasses} ${className ?? ""}`} />;
}

export function QuietButton(props: ComponentProps<"button">) {
  const { className, ...rest } = props;
  return <button {...rest} className={`${quietClasses} ${className ?? ""}`} />;
}

export function QuietLink(props: ComponentProps<typeof Link>) {
  const { className, ...rest } = props;
  return <Link {...rest} className={`${quietClasses} ${className ?? ""}`} />;
}

/** White surface card — the only elevation level in the system. */
export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <div className={`rounded-xl bg-aile shadow-card border border-plume-18 ${className ?? ""}`}>
      {children}
    </div>
  );
}

/** French status line for any wait > 1 s ("Consultation du cadastre…"). */
export function StatusLine({ children }: { children: ReactNode }) {
  return (
    <p role="status" className="anim-fade flex items-center gap-2.5 text-[15px] text-plume">
      <span className="relative inline-flex size-2">
        <span className="absolute inline-flex size-full animate-ping rounded-full bg-plume opacity-60 motion-reduce:animate-none" />
        <span className="relative inline-flex size-2 rounded-full bg-plume" />
      </span>
      {children}
    </p>
  );
}

/** Error block: say what happened, say what to do. Never a vague apology. */
export function ErrorNote({ errorFr, actionFr }: { errorFr: string; actionFr: string }) {
  return (
    <div role="alert" className="anim-settle rounded-lg border border-plume-18 bg-aile px-4 py-3">
      <p className="text-[15px] font-[550] text-encre">{errorFr}</p>
      <p className="mt-0.5 text-[14px] text-plume">{actionFr}</p>
    </div>
  );
}

/** Zone badge — mono, quiet. */
export function ZoneBadge({ code, type }: { code: string | null; type: string }) {
  return (
    <span className="type-data inline-flex items-center rounded-md border border-plume-40 px-2 py-0.5 text-[12.5px] text-encre">
      zone&nbsp;{code ?? type}
    </span>
  );
}
