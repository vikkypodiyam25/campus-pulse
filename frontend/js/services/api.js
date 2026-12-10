import { API_BASE_URL, TOKEN_KEY } from "../config/api-config.js";

export async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {});
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body !== undefined && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      body: options.body !== undefined && !(options.body instanceof FormData)
        ? JSON.stringify(options.body)
        : options.body,
    });
  } catch {
    throw new Error(`Could not reach the Campus Pulse API at ${API_BASE_URL}. Start the backend and try again.`);
  }

  if (response.status === 204) return null;
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const detail = payload?.detail;
    let message = typeof payload === "string"
      ? payload
      : typeof detail === "object" && detail !== null
        ? detail.message || payload?.message
        : detail || payload?.message;
    if (Array.isArray(message)) message = message.map((item) => item.msg || String(item)).join(", ");
    const error = new Error(message || `Request failed (${response.status}).`);
    error.status = response.status;
    error.data = payload;
    throw error;
  }
  return payload;
}
