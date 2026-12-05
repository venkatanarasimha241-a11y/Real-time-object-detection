import React, { useEffect, useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Bell,
  Building2,
  Camera,
  LayoutDashboard,
  LogOut,
  Menu,
  ScanFace,
  Settings,
  ShieldAlert,
  ShieldCheck,
  UserPlus,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../../hooks/useAuth";
import { campusService } from "../../services/campusService";
import type { NotificationPublic, UserRole } from "../../types/api";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Row, Stack } from "../ui/Layout";
import { Typography } from "../ui/Typography";

interface NavItem {
  to: string;
  label: string;
  roles: UserRole[];
  icon: React.ReactNode;
}

const NAV_ITEMS: NavItem[] = [
  {
    to: "/dashboard",
    label: "Dashboard",
    roles: ["SUPER_ADMIN", "DEPARTMENT_ADMIN", "SECURITY_OFFICER"],
    icon: <LayoutDashboard size={18} />,
  },
  {
    to: "/cameras",
    label: "Live Cameras",
    roles: ["SUPER_ADMIN", "DEPARTMENT_ADMIN", "SECURITY_OFFICER"],
    icon: <Camera size={18} />,
  },
  {
    to: "/persons",
    label: "Directory",
    roles: ["SUPER_ADMIN", "DEPARTMENT_ADMIN"],
    icon: <Users size={18} />,
  },
  {
    to: "/persons/register",
    label: "Register Person",
    roles: ["SUPER_ADMIN", "DEPARTMENT_ADMIN"],
    icon: <UserPlus size={18} />,
  },
  {
    to: "/departments",
    label: "Departments",
    roles: ["SUPER_ADMIN", "DEPARTMENT_ADMIN"],
    icon: <Building2 size={18} />,
  },
  {
    to: "/detections",
    label: "Detections Log",
    roles: ["SUPER_ADMIN", "DEPARTMENT_ADMIN", "SECURITY_OFFICER"],
    icon: <ScanFace size={18} />,
  },
  {
    to: "/alerts",
    label: "Alerts Queue",
    roles: ["SUPER_ADMIN", "DEPARTMENT_ADMIN", "SECURITY_OFFICER"],
    icon: <ShieldAlert size={18} />,
  },
  {
    to: "/security",
    label: "Security Center",
    roles: ["SUPER_ADMIN", "SECURITY_OFFICER"],
    icon: <ShieldCheck size={18} />,
  },
  {
    to: "/settings",
    label: "System Settings",
    roles: ["SUPER_ADMIN", "DEPARTMENT_ADMIN", "SECURITY_OFFICER"],
    icon: <Settings size={18} />,
  },
];

export const AppShell: React.FC<{
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}> = ({ title, subtitle, children }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState<NotificationPublic[]>([]);

  useEffect(() => {
    let active = true;
    const loadNotifications = async () => {
      try {
        const list = await campusService.getNotifications(8);
        if (!active) return;
        setNotifications(list);
        setUnreadCount(list.filter((n) => n.status === "UNREAD").length);
      } catch {
        // Non-blocking notification fetch
      }
    };
    void loadNotifications();
    const timer = window.setInterval(() => {
      void loadNotifications();
    }, 15000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const visibleNav = NAV_ITEMS.filter((item) =>
    user ? item.roles.includes(user.role) : false
  );

  return (
    <div className="app-shell">
      <aside className={`app-sidebar ${sidebarOpen ? "app-sidebar-open" : ""}`}>
        <div className="brand-pill">
          <Row between>
            <Stack gap={1}>
              <Typography variant="h3" tone="primary">
                CampusVision AI
              </Typography>
              <Typography variant="caption" tone="secondary">
                Smart Campus Security
              </Typography>
            </Stack>
            <span className="mobile-menu-toggle">
              <Button variant="ghost" size="sm" onClick={() => setSidebarOpen(false)}>
                <X size={18} />
              </Button>
            </span>
          </Row>
        </div>

        <nav className="app-nav" aria-label="Primary Navigation">
          {visibleNav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/persons"}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `app-nav-link ${isActive ? "app-nav-link-active" : ""}`
              }
            >
              {item.icon}
              <Typography variant="body" tone="primary" as="span">
                {item.label}
              </Typography>
            </NavLink>
          ))}
        </nav>

        {user && (
          <Stack gap={2}>
            <Typography variant="caption" tone="muted">
              Signed in as
            </Typography>
            <Typography variant="body" tone="primary">
              {user.name}
            </Typography>
            <Row gap={2}>
              <Badge tone="info">{user.role}</Badge>
              {user.department_code && <Badge tone="neutral">{user.department_code}</Badge>}
            </Row>
            <Button variant="secondary" size="sm" fullWidth onClick={handleLogout}>
              <LogOut size={15} />
              Sign Out
            </Button>
          </Stack>
        )}
      </aside>

      <div className="app-main">
        <header className="app-header">
          <Row gap={3}>
            <span className="mobile-menu-toggle">
              <Button variant="secondary" size="sm" onClick={() => setSidebarOpen(true)}>
                <Menu size={18} />
              </Button>
            </span>
            <Stack gap={1}>
              <Typography variant="h2" tone="primary">
                {title}
              </Typography>
              {subtitle && (
                <Typography variant="caption" tone="muted">
                  {subtitle}
                </Typography>
              )}
            </Stack>
          </Row>

          <Row gap={3}>
            <Button variant="secondary" size="sm" onClick={() => navigate("/alerts")}>
              <Bell size={15} />
              {unreadCount > 0 ? `${unreadCount} New Alerts` : `${notifications.length} Alerts`}
            </Button>
          </Row>
        </header>

        <main className="app-content">{children}</main>
      </div>
    </div>
  );
};
