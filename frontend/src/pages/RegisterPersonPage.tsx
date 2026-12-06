import React, { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { CheckCircle2 } from "lucide-react";
import { WebcamCaptureStrip } from "../components/camera/WebcamCaptureStrip";
import { AppShell } from "../components/layout/AppShell";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { Checkbox, FilePickerField, Input, Select } from "../components/ui/FormControls";
import { FormBlock, Grid, Row, Stack } from "../components/ui/Layout";
import { Typography } from "../components/ui/Typography";
import { campusService } from "../services/campusService";
import { getStoredToken } from "../services/httpClient";
import type { DepartmentPublic, PersonRole, PersonStatus } from "../types/api";

function fileToDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(new Error(`Failed to read ${file.name}`));
    reader.readAsDataURL(file);
  });
}

export const RegisterPersonPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [departments, setDepartments] = useState<DepartmentPublic[]>([]);
  const [collegeId, setCollegeId] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [role, setRole] = useState<PersonRole>("Student");
  const [departmentId, setDepartmentId] = useState("");
  const [status, setStatus] = useState<PersonStatus>("ACTIVE");
  const [consentConfirmed, setConsentConfirmed] = useState(true);
  const [faceImages, setFaceImages] = useState<string[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  useEffect(() => {
    void campusService
      .getDepartments()
      .then((depts) => {
        setDepartments(depts);
        if (depts.length > 0) setDepartmentId(depts[0].id);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load departments.");
      });
  }, []);

  useEffect(() => {
    const state = location.state as { snapshotUrl?: string } | null;
    const snapUrl = state?.snapshotUrl;
    if (!snapUrl || snapUrl.startsWith("gs://")) return;
    const token = getStoredToken();
    void fetch(snapUrl, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    })
      .then((res) => (res.ok ? res.blob() : null))
      .then((blob) => {
        if (!blob) return;
        const reader = new FileReader();
        reader.onload = () => {
          const dataUrl = String(reader.result);
          setFaceImages((prev) => (prev.includes(dataUrl) ? prev : [dataUrl, ...prev]));
        };
        reader.readAsDataURL(blob);
      })
      .catch(() => undefined);
  }, [location.state]);

  const handleFiles = async (files: FileList) => {
    setError(null);
    try {
      const converted = await Promise.all(Array.from(files).slice(0, 6).map(fileToDataUrl));
      setFaceImages((prev) => [...prev, ...converted].slice(0, 10));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load selected image files.");
    }
  };

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSuccessMsg(null);

    if (faceImages.length === 0) {
      setError("Please capture or upload at least one clear front-facing photo.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await campusService.registerPerson({
        college_id: collegeId,
        name,
        email: email.trim() || undefined,
        phone_number: phoneNumber.trim() || undefined,
        role,
        department_id: departmentId,
        status,
        face_images: faceImages,
        consent_confirmed: consentConfirmed,
      });
      setSuccessMsg(
        `Registered ${res.person.name} (${res.images_accepted} face sample(s) embedded, ${res.images_rejected} rejected).`
      );
      setCollegeId("");
      setName("");
      setEmail("");
      setPhoneNumber("");
      setFaceImages([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell
      title="Register Authorized Person"
      subtitle="Enroll students and faculty with multi-image quality checks and encrypted embedding extraction"
    >
      {error && <AlertBanner tone="danger" message={error} onDismiss={() => setError(null)} />}
      {successMsg && (
        <AlertBanner
          tone="success"
          message={successMsg}
          onDismiss={() => setSuccessMsg(null)}
        />
      )}

      <Grid columns="main-aside">
        <Card padding="md">
          <FormBlock onSubmit={handleSubmit}>
            <Typography variant="h3" tone="primary">
              Identity Details
            </Typography>
            <Grid columns={2}>
              <Input
                label="College ID"
                name="collegeId"
                placeholder="e.g. 22CSE104"
                value={collegeId}
                onChange={setCollegeId}
                required
              />
              <Input
                label="Full Name"
                name="fullName"
                placeholder="e.g. Rahul Sharma"
                value={name}
                onChange={setName}
                required
              />
              <Input
                label="Institutional Email"
                name="email"
                type="email"
                placeholder="e.g. rahul.sharma@campus.edu"
                value={email}
                onChange={setEmail}
              />
              <Input
                label="Phone Number"
                name="phoneNumber"
                type="text"
                placeholder="e.g. +91 98765 43210"
                value={phoneNumber}
                onChange={setPhoneNumber}
              />
              <Select
                label="Role"
                name="role"
                value={role}
                onChange={(v) => setRole(v as PersonRole)}
                options={[
                  { value: "Student", label: "Student" },
                  { value: "Faculty", label: "Faculty" },
                ]}
              />
              <Select
                label="Department"
                name="department"
                value={departmentId}
                onChange={setDepartmentId}
                options={departments.map((d) => ({
                  value: d.id,
                  label: `${d.code} — ${d.name}`,
                }))}
              />
              <Select
                label="Status"
                name="status"
                value={status}
                onChange={(v) => setStatus(v as PersonStatus)}
                options={[
                  { value: "ACTIVE", label: "Active" },
                  { value: "INACTIVE", label: "Inactive" },
                ]}
              />
            </Grid>

            <FilePickerField
              label="Upload Face Photos (1–6 clear single-face photos recommended)"
              onFilesSelected={handleFiles}
            />

            <WebcamCaptureStrip
              images={faceImages}
              onAddImage={(img) => setFaceImages((prev) => [...prev, img].slice(0, 10))}
              onRemoveImage={(idx) =>
                setFaceImages((prev) => prev.filter((_, i) => i !== idx))
              }
            />

            <Checkbox
              label="I confirm institutional authorization and individual consent to extract and store facial embeddings for campus access verification."
              checked={consentConfirmed}
              onChange={setConsentConfirmed}
            />

            <Row gap={3}>
              <Button type="submit" variant="primary" size="lg" disabled={submitting}>
                <CheckCircle2 size={16} />
                {submitting ? "Generating Embedding..." : "Complete Registration"}
              </Button>
              <Button variant="secondary" size="lg" onClick={() => navigate("/persons")}>
                View Directory
              </Button>
            </Row>
          </FormBlock>
        </Card>

        <Card padding="md">
          <Stack gap={3}>
            <Typography variant="h3" tone="primary">
              Biometric Enrollment Guidelines
            </Typography>
            <Typography variant="body" tone="secondary">
              1. Capture 2–4 front-facing images under even indoor lighting for higher recognition reliability.
            </Typography>
            <Typography variant="body" tone="secondary">
              2. Each photo must contain exactly one clear face; blurry or multi-face photos are automatically rejected.
            </Typography>
            <Typography variant="body" tone="secondary">
              3. Raw enrollment images are processed in memory to compute an L2-normalized embedding vector and are not retained permanently.
            </Typography>
          </Stack>
        </Card>
      </Grid>
    </AppShell>
  );
};
