import type { ButtonHTMLAttributes, ReactNode } from "react";

export function Alert({
  tone = "danger",
  children,
}: {
  tone?: "danger" | "warn" | "ok";
  children: ReactNode;
}) {
  const toneClass =
    tone === "ok" ? "border-ok/40 text-ok" : tone === "warn" ? "border-warn/40 text-warn" : "border-danger/40 text-danger";
  return (
    <div role="alert" className={`rounded-md border bg-surface px-3 py-2 text-sm ${toneClass}`}>
      {children}
    </div>
  );
}

export function EmptyState({ title, body, action }: { title: string; body: string; action?: ReactNode }) {
  return (
    <div className="card px-6 py-10 text-center">
      <h2 className="font-serif text-xl">{title}</h2>
      <p className="mx-auto mt-2 max-w-md text-sm text-muted">{body}</p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

export function Spinner() {
  return (
    <span
      className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent"
      aria-hidden="true"
    />
  );
}

export function IconButton({
  label,
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { label: string }) {
  return (
    <button type="button" aria-label={label} className="btn-ghost px-2" {...props}>
      {children}
    </button>
  );
}
