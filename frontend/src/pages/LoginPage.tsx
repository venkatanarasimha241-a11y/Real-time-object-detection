import React, { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/FormControls";
import { FormBlock, Row, Stack } from "../components/ui/Layout";
import { Typography } from "../components/ui/Typography";
import { useAuth } from "../hooks/useAuth";

export const LoginPage: React.FC = () => {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (demoEmail: string, demoPass: string) => {
    setEmail(demoEmail);
    setPassword(demoPass);
  };

  return (
    <main className="login-shell">
      <div className="login-card-wrap">
        <Card padding="lg">
          <Stack gap={6}>
            <Stack gap={2}>
              <Row gap={3}>
                <img
                  className="login-logo-img"
                  src="https://res.cloudinary.com/yuvxajzx/image/upload/v1796555500/AI_Surveillance_Detection_Emblem.png"
                  alt="CampusVision AI Emblem"
                />
                <Typography variant="h1" tone="primary">
                  CampusVision AI
                </Typography>
              </Row>
              <Typography variant="body" tone="secondary">
                Sign in to Smart College Campus Monitoring & Department Security.
              </Typography>
            </Stack>

            {error && <AlertBanner tone="danger" message={error} />}

            <FormBlock onSubmit={handleSubmit}>
              <Input
                label="Institutional Email"
                name="email"
                type="email"
                placeholder="admin@campus.edu"
                value={email}
                onChange={setEmail}
                required
              />
              <Input
                label="Password"
                name="password"
                type="password"
                placeholder="Enter password"
                value={password}
                onChange={setPassword}
                required
              />
              <Button type="submit" variant="primary" size="lg" fullWidth disabled={submitting}>
                {submitting ? "Signing in..." : "Sign In"}
              </Button>
            </FormBlock>

            <Card subtle padding="sm">
              <Stack gap={2}>
                <Typography variant="caption" tone="muted">
                  Development Mode Demo Accounts (Quick Fill)
                </Typography>
                <Row gap={2}>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => fillDemo("admin@campus.edu", "Admin@123")}
                  >
                    Super Admin
                  </Button>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => fillDemo("cse.admin@campus.edu", "Dept@123")}
                  >
                    CSE Admin
                  </Button>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => fillDemo("security@campus.edu", "Security@123")}
                  >
                    Security Officer
                  </Button>
                </Row>
                <Badge tone="info">Role-based permissions enforced on all APIs</Badge>
              </Stack>
            </Card>
          </Stack>
        </Card>
      </div>
    </main>
  );
};
