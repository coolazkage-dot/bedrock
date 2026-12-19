/* BEDROCK core: talks to the FastAPI backend, keeps the sign-in token, applies the user's saved appearance.
   Everything important lives in the DATABASE. The browser keeps only (1) the sign-in token and (2) a copy of the appearance
   settings so the page does not flash before the server answers. Usage: Bedrock.api("/users/profile") */
window.Bedrock = (() => {
  const API = ((window.BEDROCK || {}).API_BASE || "http://localhost:8000").replace(/\/$/, "");
  const TK = "bedrock.token", PK = "bedrock.prefs.cache";
  const store = () => (localStorage.getItem(TK) ? localStorage : sessionStorage);
  const token = () => localStorage.getItem(TK) || sessionStorage.getItem(TK);
  function setToken(t, remember) {
    localStorage.removeItem(TK); sessionStorage.removeItem(TK);
    (remember ? localStorage : sessionStorage).setItem(TK, t);
  }
  const clearToken = () => { localStorage.removeItem(TK); sessionStorage.removeItem(TK); };
  const remembered = () => !!localStorage.getItem(TK);

  const FRIENDLY = { "value is not a valid email address": "Enter a valid email address." };
  function parse(d) {  // FastAPI sends a string, a {field,message} object (ours) or a list (validation)
    if (typeof d === "string") return { message: d, fields: {} };
    if (d && d.message) return { message: d.message, fields: d.field ? { [d.field]: d.message } : {} };
    if (Array.isArray(d)) {
      const fields = {};
      d.forEach(x => { const f = x.loc[x.loc.length - 1]; fields[f] = x.type === "string_too_short" ? "That is too short. Use at least " + (x.ctx && x.ctx.min_length || 8) + " characters."
        : Object.entries(FRIENDLY).find(([k]) => (x.msg || "").includes(k))?.[1] || (x.type === "missing" ? "This field is required." : x.msg); });
      return { message: Object.values(fields)[0] || "Please check the form.", fields };
    }
    return { message: "Something went wrong. Please try again.", fields: {} };
  }
  class ApiError extends Error { constructor(status, d) { const p = parse(d); super(p.message); this.status = status; this.fields = p.fields; this.field = Object.keys(p.fields)[0]; } }

  const safeNext = n => (n && /^[a-z0-9_-]+\.html([?#].*)?$/i.test(n) ? n : "");
  function toLogin(expired) {
    const here = location.pathname.split("/").pop() + location.search + location.hash;
    location.replace("login.html?next=" + encodeURIComponent(here) + (expired ? "&expired=1" : ""));
  }
  async function api(path, { method = "GET", body, auth = true, keepalive = false } = {}) {
    const h = { Accept: "application/json" }; if (body !== undefined) h["Content-Type"] = "application/json";
    if (auth && token()) h.Authorization = "Bearer " + token();
    let r;
    try { r = await fetch(API + path, { method, headers: h, body: body === undefined ? undefined : JSON.stringify(body), keepalive }); }
    catch { throw new ApiError(0, "Could not reach the BEDROCK server at " + API + ". Is the backend running?"); }
    let data = null; try { data = await r.json(); } catch {}
    if (r.status === 401 && auth) { clearToken(); toLogin(true); throw new ApiError(401, "Please sign in again."); }
    if (!r.ok) throw new ApiError(r.status, data && data.detail);
    return data;
  }
  async function requireAuth() { if (!token()) { toLogin(false); return new Promise(() => {}); } return api("/me"); }
  async function signOut() { try { await api("/auth/logout", { method: "POST" }); } catch {} clearToken(); localStorage.removeItem(PK); location.href = "login.html"; }

  // ---- appearance: theme, accent, density, motion. Cached copy only; the database is the source of truth.
  const ACC = { turquoise: "#2EC4B6", gold: "#F5B82E", orange: "#E8751A", blue: "#4C8DF6", violet: "#8B6CF0" };
  function applyPrefs(p) {
    if (!p) return; const r = document.documentElement;
    p.theme === "light" || p.theme === "dark" ? r.setAttribute("data-theme", p.theme) : r.removeAttribute("data-theme");
    r.setAttribute("data-accent", p.accent || "turquoise"); r.style.setProperty("--accent", ACC[p.accent] || ACC.turquoise);
    r.setAttribute("data-density", p.density || "comfortable");
    p.reduced_motion ? r.setAttribute("data-motion", "reduced") : r.removeAttribute("data-motion");
    try { localStorage.setItem(PK, JSON.stringify({ theme: p.theme, accent: p.accent, density: p.density, reduced_motion: p.reduced_motion })); } catch {}
  }
  async function loadPrefs() { const p = await api("/users/preferences"); applyPrefs(p); return p; }
  try { applyPrefs(JSON.parse(localStorage.getItem(PK))); } catch {}   // instant, flash-free first paint

  return { API, api, ApiError, token, setToken, clearToken, remembered, requireAuth, signOut, applyPrefs, loadPrefs, safeNext, toLogin };
})();
