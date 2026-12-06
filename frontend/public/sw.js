/* Service Worker for Smart Campus AI Targeted Web Push Notifications */
self.addEventListener("push", (event) => {
  if (!event.data) return;
  let payload = { title: "CampusVision AI Alert", body: "New targeted security notification." };
  try {
    payload = event.data.json();
  } catch {
    payload.body = event.data.text();
  }
  event.waitUntil(
    self.registration.showNotification(payload.title || "CampusVision AI", {
      body: payload.body,
      icon: "https://res.cloudinary.com/yuvxajzx/image/upload/v1796555500/AI_Surveillance_Detection_Emblem.png",
      badge: "https://res.cloudinary.com/yuvxajzx/image/upload/v1796555500/AI_Surveillance_Detection_Emblem.png",
      tag: payload.tag || "campus-alert",
      requireInteraction: payload.severity === "CRITICAL",
    })
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(self.clients.openWindow("/alerts"));
});
