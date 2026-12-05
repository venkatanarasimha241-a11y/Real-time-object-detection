import React from "react";

type ButtonVariant = "primary" | "secondary" | "danger" | "success" | "ghost";
type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps {
  variant?: ButtonVariant;
  size?: ButtonSize;
  fullWidth?: boolean;
  type?: "button" | "submit" | "reset";
  disabled?: boolean;
  onClick?: () => void;
  children: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = React.memo(
  ({
    variant = "primary",
    size = "md",
    fullWidth = false,
    type = "button",
    disabled = false,
    onClick,
    children,
  }) => {
    const classes = [
      "ui-btn",
      `ui-btn-${variant}`,
      `ui-btn-${size}`,
      fullWidth ? "ui-btn-full" : "",
    ]
      .filter(Boolean)
      .join(" ");

    return (
      <button type={type} className={classes} disabled={disabled} onClick={onClick}>
        {children}
      </button>
    );
  }
);

Button.displayName = "Button";
