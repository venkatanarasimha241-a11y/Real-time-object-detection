import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Trash2, UserPlus } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Badge, statusBadgeTone } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { DataTable } from "../components/ui/DataTable";
import { Input, Select } from "../components/ui/FormControls";
import { Grid, Row, Stack } from "../components/ui/Layout";
import { Typography } from "../components/ui/Typography";
import { campusService } from "../services/campusService";
import type { DepartmentPublic, PersonPublic } from "../types/api";
import { formatTimestamp } from "../utils/formatters";

export const PersonsPage: React.FC = () => {
  const navigate = useNavigate();
  const [persons, setPersons] = useState<PersonPublic[]>([]);
  const [departments, setDepartments] = useState<DepartmentPublic[]>([]);
  const [search, setSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const loadPersons = useCallback(async () => {
    setError(null);
    try {
      const [personRes, deptRes] = await Promise.all([
        campusService.getPersons({
          departmentId: deptFilter || undefined,
          role: roleFilter || undefined,
          search: search || undefined,
          limit: 100,
        }),
        campusService.getDepartments(),
      ]);
      setPersons(personRes.items);
      setDepartments(deptRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load directory.");
    }
  }, [deptFilter, roleFilter, search]);

  useEffect(() => {
    void loadPersons();
  }, [loadPersons]);

  const handleDelete = async (person: PersonPublic) => {
    try {
      await campusService.deletePerson(person.id);
      setMessage(`Deleted ${person.name} and purged biometric embedding.`);
      await loadPersons();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete person.");
    }
  };

  return (
    <AppShell
      title="Authorized Campus Directory"
      subtitle="Enrolled students and faculty (biometric embeddings remain protected on server)"
    >
      {error && <AlertBanner tone="danger" message={error} onDismiss={() => setError(null)} />}
      {message && (
        <AlertBanner tone="success" message={message} onDismiss={() => setMessage(null)} />
      )}

      <Card padding="md">
        <Stack gap={4}>
          <Row between>
            <Typography variant="h3" tone="primary">
              Enrolled Identities ({persons.length})
            </Typography>
            <Button variant="primary" onClick={() => navigate("/persons/register")}>
              <UserPlus size={16} />
              Register New Person
            </Button>
          </Row>

          <Grid columns={3}>
            <Input
              label="Search Name or College ID"
              name="search"
              placeholder="Search..."
              value={search}
              onChange={setSearch}
            />
            <Select
              label="Filter by Department"
              name="deptFilter"
              value={deptFilter}
              onChange={setDeptFilter}
              options={[
                { value: "", label: "All Authorized Departments" },
                ...departments.map((d) => ({ value: d.id, label: `${d.code} — ${d.name}` })),
              ]}
            />
            <Select
              label="Filter by Role"
              name="roleFilter"
              value={roleFilter}
              onChange={setRoleFilter}
              options={[
                { value: "", label: "All Roles" },
                { value: "Student", label: "Student" },
                { value: "Faculty", label: "Faculty" },
              ]}
            />
          </Grid>

          <DataTable
            rows={persons}
            rowKey={(row) => row.id}
            emptyMessage="No authorized people match the current filter."
            columns={[
              {
                key: "college_id",
                header: "College ID",
                render: (row) => (
                  <Typography variant="mono" tone="primary">
                    {row.college_id}
                  </Typography>
                ),
              },
              {
                key: "name",
                header: "Name",
                render: (row) => (
                  <Typography variant="body" tone="primary">
                    {row.name}
                  </Typography>
                ),
              },
              {
                key: "contact",
                header: "Email / Phone",
                render: (row) => (
                  <Stack gap={1}>
                    <Typography variant="caption" tone="secondary">
                      {row.email || "—"}
                    </Typography>
                    <Typography variant="mono" tone="muted">
                      {row.phone_number || "—"}
                    </Typography>
                  </Stack>
                ),
              },
              {
                key: "role",
                header: "Role",
                render: (row) => <Badge tone="info">{row.role}</Badge>,
              },
              {
                key: "dept",
                header: "Department",
                render: (row) => (
                  <Badge tone="neutral">{row.department_code ?? row.department_id}</Badge>
                ),
              },
              {
                key: "samples",
                header: "Face Samples",
                render: (row) => (
                  <Typography variant="mono" tone="secondary">
                    {row.embedding_samples} sample(s)
                  </Typography>
                ),
              },
              {
                key: "status",
                header: "Status",
                render: (row) => (
                  <Badge tone={statusBadgeTone(row.status)}>{row.status}</Badge>
                ),
              },
              {
                key: "updated",
                header: "Updated",
                render: (row) => (
                  <Typography variant="mono" tone="muted">
                    {formatTimestamp(row.updated_at)}
                  </Typography>
                ),
              },
              {
                key: "actions",
                header: "Actions",
                render: (row) => (
                  <Button variant="danger" size="sm" onClick={() => void handleDelete(row)}>
                    <Trash2 size={14} />
                    Remove
                  </Button>
                ),
              },
            ]}
          />
        </Stack>
      </Card>
    </AppShell>
  );
};
