import { API_BASE_URL } from "../config.js";

const SESSION_KEY = "patient-profiles-session";

export const session = {
  get: () => JSON.parse(sessionStorage.getItem(SESSION_KEY) ?? "null"),
  set: (value) => sessionStorage.setItem(SESSION_KEY, JSON.stringify(value)),
  clear: () => sessionStorage.removeItem(SESSION_KEY),
};

export class ApiError extends Error {
  constructor(status, message, fields = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

export async function api(method, path, body) {
  const headers = {};
  const token = session.get()?.token;
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(API_BASE_URL + path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(15000),
    });
  } catch {
    throw new ApiError(0, "The service cannot be reached. Check your connection and try again.");
  }

  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (response.ok) return data;

  // Parallel requests can all get 401. Only the first one ends that session.
  if (response.status === 401 && token && session.get()?.token === token) {
    session.clear();
    window.dispatchEvent(new CustomEvent("session-expired"));
  }
  if (Array.isArray(data?.detail)) {
    const fields = Object.fromEntries(data.detail.map((e) => [e.field, e.message]));
    throw new ApiError(response.status, "Check the highlighted fields.", fields);
  }
  throw new ApiError(
    response.status,
    data?.detail ?? "The service had a problem. Try again in a moment.",
  );
}
