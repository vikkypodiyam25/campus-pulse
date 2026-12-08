import { apiRequest } from "./api.js";

export const listCampuses = () => apiRequest("/api/campuses/");