import { apiRequest } from "./api.js";

export const listUsers = () => apiRequest("/api/users/");
export const updateUser = (id, data) => apiRequest(`/api/users/${id}`, { method: "PATCH", body: data });
export const removeUser = (id) => apiRequest(`/api/users/${id}`, { method: "DELETE" });
export const getWeeklyReport = (campusId, weekStart) => apiRequest(`/admin/analytics/weekly?campus_id=${encodeURIComponent(campusId)}&week_start=${encodeURIComponent(weekStart)}`);
export const listEscalations = () => apiRequest("/escalations");
