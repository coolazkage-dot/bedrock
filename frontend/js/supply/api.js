// API helper for BEDROCK SUPPLY pages. Uses the same token keys as assets/bedrock-core.js,
// so sign-in from login.html works on every page.
const TK = "bedrock.token";
const base = () => ((window.BEDROCK || {}).API_BASE || "http://localhost:8000").replace(/\/$/, "");

export const token = () => localStorage.getItem(TK) || sessionStorage.getItem(TK);
export const isSignedIn = () => !!token();

export function errorText(data, fallback) {
  const detail = data && data.detail;
  if (typeof detail === "string") return detail;
  if (detail && detail.message) return detail.message;
  if (Array.isArray(detail) && detail.length) return detail[0].msg || fallback;
  return fallback;
}

/** Fetch JSON from the BEDROCK API. Returns {ok, status, data}. Rejects only when the server cannot be reached. */
export async function api(path, { method = "GET", body, auth = true, headers = {} } = {}) {
  const h = { Accept: "application/json", ...headers };
  if (body !== undefined && !(body instanceof FormData)) h["Content-Type"] = "application/json";
  if (auth && token()) h.Authorization = "Bearer " + token();
  let response;
  try {
    response = await fetch(base() + path, {
      method,
      headers: h,
      body: body === undefined ? undefined : body instanceof FormData ? body : JSON.stringify(body),
    });
  } catch {
    throw new Error("Could not reach the BEDROCK server at " + base() + ". Is the backend running?");
  }
  let data = null;
  const type = response.headers.get("content-type") || "";
  if (type.includes("application/json")) {
    try { data = await response.json(); } catch { data = null; }
  } else {
    try { data = await response.text(); } catch { data = null; }
  }
  return { ok: response.ok, status: response.status, data };
}

export function query(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") search.set(key, value);
  });
  const text = search.toString();
  return text ? "?" + text : "";
}
