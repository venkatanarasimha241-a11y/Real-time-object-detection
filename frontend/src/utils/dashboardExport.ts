import html2canvas from "html2canvas";
import { jsPDF } from "jspdf";
import type {
  AlertPublic,
  DashboardStatistics,
  DashboardSummary,
  RecentEventItem,
} from "../types/api";
import { formatConfidence, formatStatusLabel, formatTimestamp } from "./formatters";

export async function exportDashboardToPdf(
  element: HTMLElement,
  filename = "smart-campus-dashboard-report.pdf"
): Promise<void> {
  const canvas = await html2canvas(element, {
    scale: 2,
    useCORS: true,
    backgroundColor: "#f4f7fb",
  });
  const imgData = canvas.toDataURL("image/png");
  const pdf = new jsPDF("p", "mm", "a4");
  const pageWidth = pdf.internal.pageSize.getWidth();
  const pageHeight = pdf.internal.pageSize.getHeight();
  const imgWidth = pageWidth - 16;
  const imgHeight = (canvas.height * imgWidth) / canvas.width;

  let heightLeft = imgHeight;
  let position = 8;

  pdf.addImage(imgData, "PNG", 8, position, imgWidth, imgHeight);
  heightLeft -= pageHeight - 16;

  while (heightLeft > 0) {
    position = heightLeft - imgHeight + 8;
    pdf.addPage();
    pdf.addImage(imgData, "PNG", 8, position, imgWidth, imgHeight);
    heightLeft -= pageHeight - 16;
  }

  pdf.save(filename);
}

function escapeHtml(value: string | number | null | undefined): string {
  const raw = value === null || value === undefined ? "" : String(value);
  return raw
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export async function exportDashboardToDoc(params: {
  title: string;
  summary: DashboardSummary | null;
  stats: DashboardStatistics | null;
  events: RecentEventItem[];
  alerts: AlertPublic[];
  chartsContainer: HTMLElement | null;
  filename?: string;
}): Promise<void> {
  const {
    title,
    summary,
    stats,
    events,
    alerts,
    chartsContainer,
    filename = "smart-campus-dashboard-report.doc",
  } = params;

  let chartsImgHtml = "<p>No visualizations rendered.</p>";
  if (chartsContainer) {
    const canvas = await html2canvas(chartsContainer, {
      scale: 2,
      useCORS: true,
      backgroundColor: "#ffffff",
    });
    const dataUrl = canvas.toDataURL("image/png");
    chartsImgHtml = `<img src="${dataUrl}" style="width:100%;max-width:680px;height:auto;border:1px solid #cbd5e1;" alt="Dashboard Visualizations" />`;
  }

  const deptRows = (stats?.by_department ?? [])
    .map(
      (d) => `
      <tr>
        <td>${escapeHtml(d.department_code)}</td>
        <td>${escapeHtml(d.department_name)}</td>
        <td>${d.students_recognized}</td>
        <td>${d.faculty_recognized}</td>
        <td>${d.unrecognized_events}</td>
        <td>${d.total_events}</td>
      </tr>`
    )
    .join("");

  const eventRows = events
    .map(
      (e) => `
      <tr>
        <td>${escapeHtml(e.name)}</td>
        <td>${escapeHtml(e.role)}</td>
        <td>${escapeHtml(e.department)}</td>
        <td>${escapeHtml(e.camera)}</td>
        <td>${escapeHtml(formatTimestamp(e.time))}</td>
        <td>${escapeHtml(formatConfidence(e.confidence))}</td>
        <td>${escapeHtml(formatStatusLabel(e.status))}</td>
      </tr>`
    )
    .join("");

  const alertRows = alerts
    .map(
      (a) => `
      <tr>
        <td>${escapeHtml(a.label)}</td>
        <td>${escapeHtml(a.camera_name)}</td>
        <td>${escapeHtml(formatTimestamp(a.timestamp))}</td>
        <td>${escapeHtml(a.status)}</td>
      </tr>`
    )
    .join("");

  const docHtml = `<!DOCTYPE html>
<html xmlns:o="urn:schemas-microsoft-com:office:office"
      xmlns:w="urn:schemas-microsoft-com:office:word"
      xmlns="http://www.w3.org/TR/REC-html40">
<head>
  <meta charset="utf-8" />
  <title>${escapeHtml(title)}</title>
  <style>
    body { font-family: Calibri, Arial, sans-serif; color: #1e293b; margin: 24px; }
    h1 { color: #1d4ed8; border-bottom: 2px solid #2563eb; padding-bottom: 6px; }
    h2 { color: #0f172a; margin-top: 22px; }
    table { width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 11pt; }
    th { background-color: #2563eb; color: #ffffff; text-align: left; padding: 6px 8px; }
    td { border: 1px solid #cbd5e1; padding: 6px 8px; }
  </style>
</head>
<body>
  <h1>${escapeHtml(title)}</h1>
  <p><strong>Generated At:</strong> ${escapeHtml(new Date().toLocaleString())}</p>

  <h2>1. Executive KPI Summary</h2>
  <table>
    <tr><th>Metric</th><th>Value</th><th>Metric</th><th>Value</th></tr>
    <tr>
      <td>Students Enrolled</td><td>${summary?.students_count ?? 0}</td>
      <td>Faculty Enrolled</td><td>${summary?.faculty_count ?? 0}</td>
    </tr>
    <tr>
      <td>Departments</td><td>${summary?.departments_count ?? 0}</td>
      <td>Active Cameras</td><td>${summary?.active_cameras_count ?? 0}</td>
    </tr>
    <tr>
      <td>Today's Detections</td><td>${summary?.todays_detections_count ?? 0}</td>
      <td>Recognized Today</td><td>${summary?.recognized_today_count ?? 0}</td>
    </tr>
    <tr>
      <td>Unrecognized Today</td><td>${summary?.unrecognized_today_count ?? 0}</td>
      <td>Pending Alerts</td><td>${summary?.pending_alerts_count ?? 0}</td>
    </tr>
  </table>

  <h2>2. Dashboard Visualizations (All 5 Charts)</h2>
  ${chartsImgHtml}

  <h2>3. Department-Wise Statistics</h2>
  <table>
    <tr><th>Code</th><th>Department</th><th>Students</th><th>Faculty</th><th>Unrecognized</th><th>Total</th></tr>
    ${deptRows || '<tr><td colspan="6">No department statistics available.</td></tr>'}
  </table>

  <h2>4. Recent Detection Events</h2>
  <table>
    <tr><th>Name</th><th>Role</th><th>Department</th><th>Camera</th><th>Time</th><th>Confidence</th><th>Status</th></tr>
    ${eventRows || '<tr><td colspan="7">No detection events available.</td></tr>'}
  </table>

  <h2>5. Pending Security Alerts</h2>
  <table>
    <tr><th>Alert</th><th>Camera</th><th>Timestamp</th><th>Status</th></tr>
    ${alertRows || '<tr><td colspan="4">No pending alerts.</td></tr>'}
  </table>
</body>
</html>`;

  const blob = new Blob(["\ufeff", docHtml], { type: "application/msword" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
