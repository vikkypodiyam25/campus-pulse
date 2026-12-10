import { PROFILE_KEY, TOKEN_KEY } from "../config/api-config.js";
import { apiRequest } from "./api.js";

export async function login(email, password) {
  const result = await apiRequest("/api/auth/login", {
    method: "POST",
    body: { email, password },
  });
  localStorage.setItem(TOKEN_KEY, result.access_token);
  localStorage.removeItem(PROFILE_KEY);
  return result;
}

export async function register(name, email, password) {
  return apiRequest("/api/auth/register", {
    method: "POST",
    body: { name, email, password },
  });
}

export async function getProfile() {
  // Fetch the current account on each navigation so campus assignments or
  // role changes made by an administrator are reflected without stale cache.
  const profile = await apiRequest("/api/users/me");
  localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
  return profile;
}

export function logout() {
  let profile = null;
  try { profile = JSON.parse(localStorage.getItem(PROFILE_KEY) || "null"); } catch { /* clear a malformed cached profile */ }
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(PROFILE_KEY);
  window.location.href = ["campus_admin", "org_admin"].includes(profile?.role)
    ? "/admin-login/"
    : "/student-login/";
}
