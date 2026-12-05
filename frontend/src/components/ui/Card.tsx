import React from "react";

export interface CardProps {
  padding?: "sm" | "md" | "lg";
  subtle?: boolean;
  interactive?: boolean;
  children: React.ReactNode;
}

export const Card: React.FC<CardProps> = React.memo(
  ({ padding = "md", subtle = false, interactive = false, children }) => {
    const classes = [
      "ui-card",
      `ui-card-pad-${padding}`,
      subtle ? "ui-card-subtle" : "",
      interactive ? "ui-card-interactive" : "",
    ]
      .filter(Boolean)
      .join(" ");

    return <section className={classes}>{children}</section>;
  }
);

Card.displayName = "Card";
