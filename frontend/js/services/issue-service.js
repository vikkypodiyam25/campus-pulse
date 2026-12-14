import { apiRequest } from "./api.js";

function queryString(params) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") query.set(key, value);
  });
  return query.toString();
}

export function listIssues(params = {}) {
  const suffix = queryString(params);
  return apiRequest(`/issues${suffix ? `?${suffix}` : ""}`);
}

export function listMyIssues(params = {}) {
  const suffix = queryString(params);
  return apiRequest(`/issues/mine${suffix ? `?${suffix}` : ""}`);
}

export const getIssue = (id) => apiRequest(`/issues/${id}`);
export const listCategories = () => apiRequest("/issues/categories");
export const createIssue = (data) => apiRequest("/issues", { method: "POST", body: data });
export const updateIssue = (id, data) => apiRequest(`/issues/${id}`, { method: "PATCH", body: data });
export const listComments = (id) => apiRequest(`/issues/${id}/comments`);
export const addComment = (id, body, is_internal = false) => apiRequest(`/issues/${id}/comments`, { method: "POST", body: { body, is_internal } });
export const getVoteStatus = (id) => apiRequest(`/issues/${id}/upvote`);
export const voteIssue = (id, voted) => apiRequest(`/issues/${id}/upvote`, { method: voted ? "DELETE" : "POST" });
export const getIssueHistory = (id) => apiRequest(`/issues/${id}/history`);
export const updateIssueStatus = (id, new_status, note) =>
  apiRequest(`/issues/${id}/status`, { method: "PATCH", body: { new_status, note: note || null } });
export const updateIssuePriority = (id, priority) =>
  apiRequest(`/issues/${id}/priority`, { method: "PATCH", body: { priority } });
export const reportIssue = (data) => apiRequest("/reports/", { method: "POST", body: data });
export const mergeIssue = (id, target_id) => apiRequest(`/issues/${id}/merge/${target_id}`, { method: "POST" });
export const revealReporter = (id, reason) => apiRequest(`/issues/${id}/reveal-reporter`, { method: "POST", body: { reason } });
