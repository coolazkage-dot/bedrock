// Tiny wrapper around fetch for the BEDROCK backend. API_BASE comes from config.js.

/**
 * POST JSON to the backend.
 * @returns {Promise<{ok:boolean, status:number, data:any}>}  rejects only when the server cannot be reached
 */
export async function postJson(path, body) {
  const response = await fetch(window.BEDROCK.API_BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  let data = null;
  try {
    data = await response.json();
  } catch {
    // some error responses have no JSON body
  }
  return { ok: response.ok, status: response.status, data };
}

/** Turn a FastAPI error body into one readable sentence. */
export function errorMessage(data, fallback) {
  const detail = data && data.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) return detail[0].msg || fallback; // validation errors
  return fallback;
}
