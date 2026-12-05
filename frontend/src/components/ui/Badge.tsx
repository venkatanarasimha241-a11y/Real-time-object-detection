import React from "react";

export type BadgeTone = "neutral" | "success" | "warning" | "danger" | "info";

export interface BadgeProps {
  tone?: BadgeTone;
  children: React.ReactNode;
}

export const Badge: React.FC<BadgeProps> = React.memo(({ tone = "neutral", children }) => (
  <span className={`ui-badge ui-badge-${tone}`}>{children}</span>
));

Badge.displayName = "Badge";

export function statusBadgeTone(status: string): BadgeTone {
  switch (status) {
    case "MATCHED":
    case "ONLINE":
    case "ACTIVE":
    case "RESOLVED":
      return "success";
    case "REVIEW_REQUIRED":
    case "PENDING":
    case "MAINTENANCE":
    case "REVIEWED":
      return "warning";
    case "UNRECOGNIZED":
    case "OFFLINE":
    case "SUSPENDED":
      return "danger";
    default:
      return "neutral";
  }
}
