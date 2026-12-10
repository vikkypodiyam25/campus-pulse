import { apiRequest } from "./api.js";

export const listCampuses = (activeOnly = false) => apiRequest(`/api/campuses/${activeOnly ? "?active_only=true" : ""}`);
export const createCampus = (data) => apiRequest("/api/campuses/", { method: "POST", body: data });
export const updateCampus = (id, data) => apiRequest(`/api/campuses/${id}`, { method: "PUT", body: data });
export const requestCampus = (data) => apiRequest("/api/campuses/requests", { method: "POST", body: data });
export const listCampusRequests = () => apiRequest("/api/campuses/requests");
export const approveCampusRequest = (id) => apiRequest(`/api/campuses/requests/${id}/approve`, { method: "POST" });
