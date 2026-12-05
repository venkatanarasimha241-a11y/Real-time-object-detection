import React from "react";
import { Card } from "./Card";
import { Typography } from "./Typography";

export interface TableColumn<T> {
  key: string;
  header: string;
  render: (row: T) => React.ReactNode;
}

export interface DataTableProps<T> {
  columns: TableColumn<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  emptyMessage?: string;
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  emptyMessage = "No records found.",
}: DataTableProps<T>): React.ReactElement {
  if (rows.length === 0) {
    return (
      <Card subtle padding="md">
        <Typography variant="body" tone="muted">
          {emptyMessage}
        </Typography>
      </Card>
    );
  }

  return (
    <div className="ui-table-wrap">
      <table className="ui-table">
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={col.key}>{col.header}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={rowKey(row)}>
              {columns.map((col) => (
                <td key={col.key}>{col.render(row)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export type StatAccent =
  | "blue"
  | "emerald"
  | "violet"
  | "sky"
  | "amber"
  | "rose"
  | "teal"
  | "indigo";

export interface StatCardProps {
  label: string;
  value: string | number;
  hint?: string;
  icon?: React.ReactNode;
  accent?: StatAccent;
}

export const StatCard: React.FC<StatCardProps> = React.memo(
  ({ label, value, hint, icon, accent = "blue" }) => (
    <Card interactive padding="md">
      <div className={`stack gap-2 stat-accent-${accent}`}>
        <div className="row-between">
          <Typography variant="caption" tone="muted" as="span">
            {label}
          </Typography>
          {icon && <span className={`stat-icon-box stat-icon-${accent}`}>{icon}</span>}
        </div>
        <Typography variant="display" tone="primary" as="p">
          {value}
        </Typography>
        {hint && (
          <Typography variant="caption" tone="secondary" as="span">
            {hint}
          </Typography>
        )}
      </div>
    </Card>
  )
);
StatCard.displayName = "StatCard";
