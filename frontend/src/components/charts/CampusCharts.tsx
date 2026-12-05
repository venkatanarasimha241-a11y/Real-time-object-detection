import React from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type {
  CameraStatItem,
  DepartmentStatItem,
  HourlyTrendItem,
} from "../../types/api";
import { Card } from "../ui/Card";
import { Stack } from "../ui/Layout";
import { Typography } from "../ui/Typography";

export const DepartmentBarChart: React.FC<{ data: DepartmentStatItem[] }> = React.memo(
  ({ data }) => (
    <Card padding="md">
      <Stack gap={3}>
        <Typography variant="h3" tone="primary">
          Department-Wise Recognition Breakdown
        </Typography>
        <div className="chart-box">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="department_code" stroke="#64748b" fontSize={12} />
              <YAxis allowDecimals={false} stroke="#64748b" fontSize={12} />
              <Tooltip />
              <Legend />
              <Bar dataKey="students_recognized" name="Students" fill="#2563eb" radius={[6, 6, 0, 0]} />
              <Bar dataKey="faculty_recognized" name="Faculty" fill="#059669" radius={[6, 6, 0, 0]} />
              <Bar dataKey="unrecognized_events" name="Unrecognized" fill="#e11d48" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Stack>
    </Card>
  )
);
DepartmentBarChart.displayName = "DepartmentBarChart";

export const HourlyTrendChart: React.FC<{ data: HourlyTrendItem[] }> = React.memo(
  ({ data }) => (
    <Card padding="md">
      <Stack gap={3}>
        <Typography variant="h3" tone="primary">
          Detection Timeline (Hourly)
        </Typography>
        <div className="chart-box">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="hour" stroke="#64748b" fontSize={12} />
              <YAxis allowDecimals={false} stroke="#64748b" fontSize={12} />
              <Tooltip />
              <Legend />
              <Area
                type="monotone"
                dataKey="recognized"
                name="Verified"
                stroke="#059669"
                fill="#a7f3d0"
                strokeWidth={2}
              />
              <Area
                type="monotone"
                dataKey="review_required"
                name="Pending Verification"
                stroke="#d97706"
                fill="#fde68a"
                strokeWidth={2}
              />
              <Area
                type="monotone"
                dataKey="unrecognized"
                name="Unrecognized"
                stroke="#e11d48"
                fill="#fecdd3"
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Stack>
    </Card>
  )
);
HourlyTrendChart.displayName = "HourlyTrendChart";

const STATUS_COLORS: Record<string, string> = {
  MATCHED: "#059669",
  REVIEW_REQUIRED: "#d97706",
  UNRECOGNIZED: "#e11d48",
};

const STATUS_LABELS: Record<string, string> = {
  MATCHED: "Verified Match",
  REVIEW_REQUIRED: "Pending Verification",
  UNRECOGNIZED: "Unrecognized",
};

export const StatusDonutChart: React.FC<{ breakdown: Record<string, number> }> = React.memo(
  ({ breakdown }) => {
    const chartData = Object.entries(breakdown)
      .map(([key, value]) => ({
        key,
        name: STATUS_LABELS[key] ?? key,
        value,
      }))
      .filter((item) => item.value > 0);

    return (
      <Card padding="md">
        <Stack gap={3}>
          <Typography variant="h3" tone="primary">
            Verification Outcome Share
          </Typography>
          <div className="chart-box">
            {chartData.length === 0 ? (
              <Typography variant="body" tone="muted">
                No detection events recorded yet.
              </Typography>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={chartData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={56}
                    outerRadius={90}
                    paddingAngle={4}
                    label
                  >
                    {chartData.map((entry) => (
                      <Cell
                        key={entry.key}
                        fill={STATUS_COLORS[entry.key] ?? "#64748b"}
                      />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </Stack>
      </Card>
    );
  }
);
StatusDonutChart.displayName = "StatusDonutChart";

export const CameraActivityChart: React.FC<{ data: CameraStatItem[] }> = React.memo(
  ({ data }) => (
    <Card padding="md">
      <Stack gap={3}>
        <Typography variant="h3" tone="primary">
          Activity by Camera Location
        </Typography>
        <div className="chart-box">
          {data.length === 0 ? (
            <Typography variant="body" tone="muted">
              No camera activity recorded yet.
            </Typography>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" allowDecimals={false} stroke="#64748b" fontSize={12} />
                <YAxis
                  type="category"
                  dataKey="camera_name"
                  width={130}
                  stroke="#64748b"
                  fontSize={12}
                />
                <Tooltip />
                <Legend />
                <Bar
                  dataKey="recognized"
                  name="Verified"
                  stackId="cam"
                  fill="#0284c7"
                  radius={[0, 0, 0, 0]}
                />
                <Bar
                  dataKey="unrecognized"
                  name="Unrecognized / Alert"
                  stackId="cam"
                  fill="#e11d48"
                  radius={[0, 6, 6, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </Stack>
    </Card>
  )
);
CameraActivityChart.displayName = "CameraActivityChart";

const ROLE_COLORS = ["#4f46e5", "#0d9488", "#e11d48"];

export const RoleDistributionChart: React.FC<{ byRole: Record<string, number> }> = React.memo(
  ({ byRole }) => {
    const rows = Object.entries(byRole).map(([role, count], idx) => ({
      role,
      count,
      fill: ROLE_COLORS[idx % ROLE_COLORS.length],
    }));

    return (
      <Card padding="md">
        <Stack gap={3}>
          <Typography variant="h3" tone="primary">
            Campus Role & Visitor Distribution
          </Typography>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={rows}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="role" stroke="#64748b" fontSize={12} />
                <YAxis allowDecimals={false} stroke="#64748b" fontSize={12} />
                <Tooltip />
                <Bar dataKey="count" name="Detections" radius={[8, 8, 0, 0]}>
                  {rows.map((entry) => (
                    <Cell key={entry.role} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Stack>
      </Card>
    );
  }
);
RoleDistributionChart.displayName = "RoleDistributionChart";
