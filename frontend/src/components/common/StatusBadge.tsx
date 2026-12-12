import { statusLabel } from "../../utils/format";

export function StatusBadge({ status }: { status: string }) {
  const tone =
    status === "completed"
      ? "bg-ok/15 text-ok"
      : status === "failed"
        ? "bg-danger/15 text-danger"
        : "bg-warn/15 text-warn";
  return <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${tone}`}>{statusLabel(status)}</span>;
}
