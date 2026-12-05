import React from "react";

type GapSize = 1 | 2 | 3 | 4 | 6;

export const Stack: React.FC<{ gap?: GapSize; children: React.ReactNode }> = React.memo(
  ({ gap = 4, children }) => <div className={`stack gap-${gap}`}>{children}</div>
);
Stack.displayName = "Stack";

export const Row: React.FC<{
  gap?: GapSize;
  between?: boolean;
  children: React.ReactNode;
}> = React.memo(({ gap = 3, between = false, children }) => (
  <div className={`${between ? "row-between" : "row"} gap-${gap}`}>{children}</div>
));
Row.displayName = "Row";

export const Grid: React.FC<{
  columns?: 2 | 3 | 4 | "auto" | "main-aside";
  children: React.ReactNode;
}> = React.memo(({ columns = 4, children }) => (
  <div className={`grid-${columns}`}>{children}</div>
));
Grid.displayName = "Grid";

export const FormBlock: React.FC<{
  onSubmit: (event: React.FormEvent<HTMLFormElement>) => void;
  children: React.ReactNode;
}> = ({ onSubmit, children }) => (
  <form className="stack gap-4" onSubmit={onSubmit}>
    {children}
  </form>
);
