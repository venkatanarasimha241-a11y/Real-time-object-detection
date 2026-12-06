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
import { getStoredToken } from "../../services/httpClient";
import type { NotificationPublic, UserRole } from "../../types/api";
import { AlertBanner } from "../ui/AlertBanner";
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

function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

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
  const [liveToast, setLiveToast] = useState<NotificationPublic | null>(null);
  const [notifFeedback, setNotifFeedback] = useState<string | null>(null);
  const [pushEnabled, setPushEnabled] = useState<boolean>(
    typeof Notification !== "undefined" && Notification.permission === "granted"
  );
  const seenIdsRef = React.useRef<Set<string>>(new Set());

  const showBrowserNotification = async (notif: NotificationPublic) => {
    setLiveToast(notif);
    if (typeof Notification === "undefined" || Notification.permission !== "granted") {
      return;
    }
    const titleText =
      notif.category === "DANGER_ZONE"
        ? "CampusVision Danger Zone Alert"
        : "CampusVision Targeted Notification";
    const options: NotificationOptions = {
      body: notif.message,
      icon: "https://res.cloudinary.com/yuvxajzx/image/upload/v1796555500/AI_Surveillance_Detection_Emblem.png",
      badge: "https://res.cloudinary.com/yuvxajzx/image/upload/v1796555500/AI_Surveillance_Detection_Emblem.png",
      tag: notif.id,
    };
    try {
      if ("serviceWorker" in navigator) {
        const reg = await navigator.serviceWorker.getRegistration("/sw.js");
        if (reg) {
          await reg.showNotification(titleText, options);
          return;
        }
      }
      new Notification(titleText, options);
    } catch {
      // Fallback if browser blocks background notification API
    }
  };

  const registerServiceWorkerPush = async () => {
    try {
      const cfg = await campusService.getPushConfig();
      if ("serviceWorker" in navigator) {
        const reg = await navigator.serviceWorker.register("/sw.js");
        if (cfg.web_push_enabled && "pushManager" in reg) {
          const existing = await reg.pushManager.getSubscription();
          const sub =
            existing ??
            (await reg.pushManager.subscribe({
              userVisibleOnly: true,
              applicationServerKey: urlBase64ToUint8Array(cfg.vapid_public_key) as BufferSource,
            }));
          const raw = sub.toJSON();
          await campusService.subscribeWebPush({
            endpoint: sub.endpoint,
            keys: (raw.keys as Record<string, string>) ?? {},
          });
        }
      }
    } catch {
      // Direct browser Notification API still works even if pushManager fails offline
    }
  };

  const enableWebPush = async () => {
    setNotifFeedback(null);
    if (typeof Notification === "undefined") {
      setNotifFeedback("This browser does not support desktop/web notifications.");
      return;
    }
    const permission = await Notification.requestPermission();
    const granted = permission === "granted";
    setPushEnabled(granted);
    if (!granted) {
      setNotifFeedback("Browser notifications are blocked. Allow notifications in site settings.");
      return;
    }
    await registerServiceWorkerPush();
    setNotifFeedback("Web & Browser Notifications enabled for your account.");
  };

  const triggerTestNotification = async () => {
    setNotifFeedback(null);
    try {
      if (typeof Notification !== "undefined" && Notification.permission === "default") {
        await enableWebPush();
      }
      const created = await campusService.sendTestNotification();
      if (!seenIdsRef.current.has(created.id)) {
        seenIdsRef.current.add(created.id);
        setNotifications((prev) => [created, ...prev].slice(0, 15));
        setUnreadCount((c) => c + 1);
        void showBrowserNotification(created);
      }
    } catch (err) {
      setNotifFeedback(
        err instanceof Error ? err.message : "Failed to send test notification."
      );
    }
  };

  useEffect(() => {
    let active = true;
    if (typeof Notification !== "undefined" && Notification.permission === "granted") {
      void registerServiceWorkerPush();
    }

    const syncNotifications = async (notifyNew: boolean) => {
      try {
        const list = await campusService.getNotifications(12);
        if (!active) return;
        for (const item of list) {
          if (!seenIdsRef.current.has(item.id)) {
            seenIdsRef.current.add(item.id);
            if (notifyNew && item.status === "UNREAD") {
              void showBrowserNotification(item);
            }
          }
        }
        setNotifications(list);
        setUnreadCount(list.filter((n) => n.status === "UNREAD").length);
      } catch {
        // Non-blocking notification fetch
      }
    };
    void syncNotifications(false);

    const token = getStoredToken();
    const apiBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) || "";
    let es: EventSource | null = null;
    if (token && typeof EventSource !== "undefined") {
      es = new EventSource(
        `${apiBase}/api/notifications/stream?token=${encodeURIComponent(token)}`
      );
      es.onmessage = (event) => {
        try {
          const parsed = JSON.parse(event.data) as {
            type?: string;
            notification?: NotificationPublic;
          };
          if (parsed.type === "notification" && parsed.notification && active) {
            const incoming = parsed.notification;
            if (!seenIdsRef.current.has(incoming.id)) {
              seenIdsRef.current.add(incoming.id);
              setNotifications((prev) => [incoming, ...prev].slice(0, 15));
              setUnreadCount((c) => c + 1);
              void showBrowserNotification(incoming);
            }
          }
        } catch {
          // Ignore malformed SSE event
        }
      };
    }

    const pollTimer = window.setInterval(() => {
      void syncNotifications(true);
    }, 8000);

    return () => {
      active = false;
      window.clearInterval(pollTimer);
      if (es) es.close();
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
            <Row gap={2}>
              <img
                className="brand-logo-img"
                src="https://res.cloudinary.com/yuvxajzx/image/upload/v1796555500/AI_Surveillance_Detection_Emblem.png"
                alt="CampusVision AI Logo"
              />
              <Stack gap={1}>
                <Typography variant="h3" tone="primary">
                  CampusVision AI
                </Typography>
                <Typography variant="caption" tone="secondary">
                  Smart Campus Security
                </Typography>
              </Stack>
            </Row>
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
            {!pushEnabled ? (
              <Button variant="primary" size="sm" onClick={() => void enableWebPush()}>
                Enable Notifications
              </Button>
            ) : (
              <Badge tone="success">Notifications Active</Badge>
            )}
            <Button variant="ghost" size="sm" onClick={() => void triggerTestNotification()}>
              Test Notification
            </Button>
            <Button variant="secondary" size="sm" onClick={() => navigate("/alerts")}>
              <Bell size={15} />
              {unreadCount > 0 ? `${unreadCount} New Alerts` : `${notifications.length} Alerts`}
            </Button>
          </Row>
        </header>

        <main className="app-content">
          {notifFeedback && (
            <AlertBanner
              tone="info"
              message={notifFeedback}
              onDismiss={() => setNotifFeedback(null)}
            />
          )}
          {liveToast && (
            <AlertBanner
              tone={liveToast.category === "DANGER_ZONE" ? "danger" : "info"}
              message={liveToast.message}
              onDismiss={() => setLiveToast(null)}
            />
          )}
          {children}
        </main>
      </div>
    </div>
  );
};
