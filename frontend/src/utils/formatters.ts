export function formatTimestamp(isoString?: string | null): string {
  if (!isoString) return "—";
  const dt = new Date(isoString);
  if (Number.isNaN(dt.getTime())) return isoString;
  return dt.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function formatConfidence(value: number): string {
  if (!Number.isFinite(value)) return "0%";
  return `${Math.round(value * 100)}%`;
}

export function formatStatusLabel(status: string): string {
  switch (status) {
    case "MATCHED":
      return "Verified";
    case "REVIEW_REQUIRED":
      return "Pending Verification";
    case "UNRECOGNIZED":
      return "Unrecognized";
    case "PENDING":
      return "Pending";
    case "REVIEWED":
      return "Reviewed";
    case "RESOLVED":
      return "Resolved";
    default:
      return status;
  }
}
