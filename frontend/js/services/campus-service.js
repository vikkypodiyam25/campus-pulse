import { apiRequest } from "./api.js";

export const listCampuses = () => apiRequest("/api/campuses/");
export const createCampus = (data) => apiRequest("/api/campuses/", { method: "POST", body: data });
export const updateCampus = (id, data) => apiRequest(`/api/campuses/${id}`, { method: "PUT", body: data });
