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
    case "DANGER_ZONE":
      return "Danger Zone";
    default:
      return status;
  }
}

export function exportRowsToCsv(
  filename: string,
  headers: string[],
  rows: (string | number | null | undefined)[][]
): void {
  const escapeCell = (val: string | number | null | undefined): string => {
    const raw = val === null || val === undefined ? "" : String(val);
    const escaped = raw.replace(/"/g, '""');
    return `"${escaped}"`;
  };
  const csvLines = [
    headers.map(escapeCell).join(","),
    ...rows.map((r) => r.map(escapeCell).join(",")),
  ];
  const blob = new Blob([csvLines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
