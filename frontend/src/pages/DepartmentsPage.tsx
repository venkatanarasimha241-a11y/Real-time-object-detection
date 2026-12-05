import React, { useCallback, useEffect, useState } from "react";
import { Building2, Plus } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Badge, statusBadgeTone } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { DataTable, StatCard } from "../components/ui/DataTable";
import { Input, Select } from "../components/ui/FormControls";
import { FormBlock, Grid, Row, Stack } from "../components/ui/Layout";
import { Typography } from "../components/ui/Typography";
import { useAuth } from "../hooks/useAuth";
import { campusService } from "../services/campusService";
import type {
  DashboardStatistics,
  DepartmentPublic,
  RecentEventItem,
} from "../types/api";
import { formatConfidence, formatStatusLabel, formatTimestamp } from "../utils/formatters";

export const DepartmentsPage: React.FC = () => {
  const { user } = useAuth();
  const [departments, setDepartments] = useState<DepartmentPublic[]>([]);
  const [selectedDeptId, setSelectedDeptId] = useState<string>("");
  const [stats, setStats] = useState<DashboardStatistics | null>(null);
  const [recentEvents, setRecentEvents] = useState<RecentEventItem[]>([]);
  const [newDeptName, setNewDeptName] = useState("");
  const [newDeptCode, setNewDeptCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadDepartments = useCallback(async () => {
    try {
      const depts = await campusService.getDepartments();
      setDepartments(depts);
      if (depts.length > 0 && !selectedDeptId) {
        setSelectedDeptId(depts[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load departments.");
    }
  }, [selectedDeptId]);

  const loadDeptDetails = useCallback(async (deptId: string) => {
    if (!deptId) return;
    try {
      const [statRes, evRes] = await Promise.all([
        campusService.getStatistics(deptId),
        campusService.getRecentEvents(deptId, 20),
      ]);
      setStats(statRes);
      setRecentEvents(evRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load department statistics.");
    }
  }, []);

  useEffect(() => {
    void loadDepartments();
  }, [loadDepartments]);

  useEffect(() => {
    if (selectedDeptId) {
      void loadDeptDetails(selectedDeptId);
    }
  }, [selectedDeptId, loadDeptDetails]);

  const handleCreateDept = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      const created = await campusService.createDepartment(newDeptName, newDeptCode);
      setNewDeptName("");
      setNewDeptCode("");
      setSuccess(`Department ${created.code} (${created.name}) added.`);
      await loadDepartments();
      setSelectedDeptId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create department.");
    }
  };

  const activeDept = departments.find((d) => d.id === selectedDeptId);
  const deptStat = stats?.by_department.find((d) => d.department_id === selectedDeptId);

  return (
    <AppShell
      title="Department Dashboard"
      subtitle="Department-scoped recognition totals, faculty/student arrivals, and department security logs"
    >
      {error && <AlertBanner tone="danger" message={error} onDismiss={() => setError(null)} />}
      {success && (
        <AlertBanner tone="success" message={success} onDismiss={() => setSuccess(null)} />
      )}

      <Row between>
        <Select
          label="Active Department View"
          name="deptSelector"
          value={selectedDeptId}
          onChange={setSelectedDeptId}
          options={departments.map((d) => ({ value: d.id, label: `${d.code} — ${d.name}` }))}
        />
      </Row>

      {activeDept && (
        <Grid columns={4}>
          <StatCard
            label="Department"
            value={activeDept.code}
            hint={activeDept.name}
            icon={<Building2 size={18} />}
          />
          <StatCard
            label="Students Recognized"
            value={deptStat?.students_recognized ?? 0}
          />
          <StatCard
            label="Faculty Recognized"
            value={deptStat?.faculty_recognized ?? 0}
          />
          <StatCard
            label="Unrecognized Events"
            value={deptStat?.unrecognized_events ?? 0}
          />
        </Grid>
      )}

      <Grid columns="main-aside">
        <Card padding="md">
          <Stack gap={3}>
            <Typography variant="h3" tone="primary">
              {activeDept ? `${activeDept.code} Recent Events` : "Department Events"}
            </Typography>
            <DataTable
              rows={recentEvents}
              rowKey={(row) => row.id}
              emptyMessage="No events recorded for this department yet."
              columns={[
                {
                  key: "time",
                  header: "Time",
                  render: (row) => (
                    <Typography variant="mono" tone="muted">
                      {formatTimestamp(row.time)}
                    </Typography>
                  ),
                },
                {
                  key: "name",
                  header: "Person",
                  render: (row) => (
                    <Typography variant="body" tone="primary">
                      {row.name}
                    </Typography>
                  ),
                },
                {
                  key: "role",
                  header: "Role",
                  render: (row) => <Badge tone="info">{row.role}</Badge>,
                },
                {
                  key: "camera",
                  header: "Camera",
                  render: (row) => (
                    <Typography variant="caption" tone="secondary">
                      {row.camera}
                    </Typography>
                  ),
                },
                {
                  key: "conf",
                  header: "Confidence",
                  render: (row) => (
                    <Typography variant="mono" tone="primary">
                      {formatConfidence(row.confidence)}
                    </Typography>
                  ),
                },
                {
                  key: "status",
                  header: "Status",
                  render: (row) => (
                    <Badge tone={statusBadgeTone(row.status)}>
                      {formatStatusLabel(row.status)}
                    </Badge>
                  ),
                },
              ]}
            />
          </Stack>
        </Card>

        {user?.role === "SUPER_ADMIN" && (
          <Card padding="md">
            <Stack gap={3}>
              <Typography variant="h3" tone="primary">
                Add Configurable Department
              </Typography>
              <FormBlock onSubmit={handleCreateDept}>
                <Input
                  label="Department Code"
                  name="deptCode"
                  placeholder="e.g. AIDS"
                  value={newDeptCode}
                  onChange={setNewDeptCode}
                  required
                />
                <Input
                  label="Department Name"
                  name="deptName"
                  placeholder="e.g. Artificial Intelligence & Data Science"
                  value={newDeptName}
                  onChange={setNewDeptName}
                  required
                />
                <Button type="submit" variant="primary" fullWidth>
                  <Plus size={16} />
                  Create Department
                </Button>
              </FormBlock>
            </Stack>
          </Card>
        )}
      </Grid>
    </AppShell>
  );
};
