import React from "react";
import { Button } from "./Button";
import { Typography } from "./Typography";

export interface AlertBannerProps {
  tone: "info" | "success" | "warning" | "danger";
  message: string;
  onDismiss?: () => void;
}

export const AlertBanner: React.FC<AlertBannerProps> = React.memo(
  ({ tone, message, onDismiss }) => (
    <div className={`ui-banner ui-banner-${tone}`} role="status">
      <Typography variant="body" tone={tone === "info" ? "primary" : tone}>
        {message}
      </Typography>
      {onDismiss && (
        <Button variant="ghost" size="sm" onClick={onDismiss}>
          Dismiss
        </Button>
      )}
    </div>
  )
);
AlertBanner.displayName = "AlertBanner";
