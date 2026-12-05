import React from "react";

type Variant = "display" | "h1" | "h2" | "h3" | "body" | "caption" | "mono";
type Tone = "primary" | "secondary" | "muted" | "danger" | "success" | "warning" | "light" | "light-muted";

export interface TypographyProps {
  variant?: Variant;
  tone?: Tone;
  as?: "h1" | "h2" | "h3" | "p" | "span" | "label";
  children: React.ReactNode;
}

const DEFAULT_TAG: Record<Variant, "h1" | "h2" | "h3" | "p" | "span"> = {
  display: "h1",
  h1: "h1",
  h2: "h2",
  h3: "h3",
  body: "p",
  caption: "span",
  mono: "span",
};

export const Typography: React.FC<TypographyProps> = React.memo(
  ({ variant = "body", tone = "primary", as, children }) => {
    const Tag = as ?? DEFAULT_TAG[variant];
    return <Tag className={`typo-${variant} typo-tone-${tone}`}>{children}</Tag>;
  }
);

Typography.displayName = "Typography";
