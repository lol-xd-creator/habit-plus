// Cliente de la API REST. Es el único módulo que habla con el servidor.
const BASE = "/api/v1";

export class ApiError extends Error {
  constructor(status, data) {
    super(firstMessage(data) || "Algo salió mal. Inténtalo de nuevo.");
    this.status = status;
    this.fields = data && typeof data === "object" ? data : {};
  }
}

function firstMessage(data) {
  if (typeof data === "string") return data;
  if (Array.isArray(data)) return firstMessage(data[0]);
  if (data && typeof data === "object") return firstMessage(Object.values(data)[0]);
  return "";
}

const csrf = () => document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] ?? "";

async function request(method, path, body) {
  const headers = { Accept: "application/json" };
  if (method !== "GET") headers["X-CSRFToken"] = csrf();
  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(BASE + path, { method, headers, body });
  } catch {
    throw new ApiError(0, "Sin conexión con el servidor. Revisa tu red e inténtalo de nuevo.");
  }
  const isJson = response.headers.get("Content-Type")?.includes("json");
  const data = isJson ? await response.json() : null;
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}

const get = (path) => request("GET", path);
const post = (path, body) => request("POST", path, body);
const query = (params) => {
  const search = new URLSearchParams(Object.entries(params).filter(([, v]) => v));
  return search.size ? `?${search}` : "";
};

export const api = {
  me: () => get("/auth/me/"),
  updateMe: (data) => request("PATCH", "/auth/me/", data),
  login: (data) => post("/auth/login/", data),
  register: (data) => post("/auth/register/", data),
  logout: () => post("/auth/logout/"),

  templates: () => get("/templates/"),
  habits: (archived = false) => get(`/habits/${archived ? "?archived=1" : ""}`),
  habit: (id) => get(`/habits/${id}/`),
  stats: (id) => get(`/habits/${id}/stats/`),
  saveHabit: (id, data) => request(id ? "PATCH" : "POST", id ? `/habits/${id}/` : "/habits/", data),
  deleteHabit: (id) => request("DELETE", `/habits/${id}/`),
  archiveHabit: (id) => post(`/habits/${id}/archive/`),
  unarchiveHabit: (id) => post(`/habits/${id}/unarchive/`),
  log: (id, data) => post(`/habits/${id}/log/`, data),

  day: (date) => get(`/day/${query({ date })}`),

  notes: (params) => get(`/notes/${query(params)}`),
  saveNote: (id, data) => request(id ? "PATCH" : "POST", id ? `/notes/${id}/` : "/notes/", data),
  deleteNote: (id) => request("DELETE", `/notes/${id}/`),

  summary: (type, date) =>
    get(`/summaries/${type === "month" ? "monthly" : "weekly"}/${query({ date })}`),
  pendingSummaries: () => get("/summaries/pending/"),
  markSummarySeen: (type) => post("/summaries/seen/", { type }),
};
