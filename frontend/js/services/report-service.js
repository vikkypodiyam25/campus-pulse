import { apiRequest } from "./api.js";

export const listReports = (status = "pending") =>
  apiRequest(`/reports/?status=${encodeURIComponent(status)}`);

export const reviewReport = (report_id, action, reason) =>
  apiRequest("/moderate", { method: "POST", body: { report_id, action, reason } });

export const escalateReport = (report_id, reason) =>
  apiRequest("/escalations", { method: "POST", body: { report_id, reason } });
