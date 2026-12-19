// Shared helpers for the platform pages: API access, DOM building, money formatting and account links.
// Uses the same token keys as the other BEDROCK pages (bedrock.token).
const TK = "bedrock.token";
export const base = () => ((window.BEDROCK || {}).API_BASE || "http://localhost:8000").replace(/\/$/, "");
export const $ = (selector, root = document) => root.querySelector(selector);
export const token = () => localStorage.getItem(TK) || sessionStorage.getItem(TK);
export const isSignedIn = () => !!token();

/** Create an element. User text is inserted as text, never as HTML. */
export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  if (typeof attrs === "string") { node.className = attrs; attrs = {}; }
  Object.entries(attrs || {}).forEach(([key, value]) => {
    if (value === null || value === undefined || value === false) return;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (value === true) node.setAttribute(key, "");
    else if (key === "style" && typeof value === "object") Object.assign(node.style, value);
    else node.setAttribute(key, value);
  });
  children.flat().forEach((child) => {
    if (child === null || child === undefined || child === false) return;
    node.append(child.nodeType ? child : document.createTextNode(String(child)));
  });
  return node;
}

export function errorText(data, fallback) {
  const detail = data && data.detail;
  if (typeof detail === "string") return detail;
  if (detail && detail.message) return detail.message;
  if (Array.isArray(detail) && detail.length) return (detail[0].loc ? detail[0].loc.slice(-1)[0] + ": " : "") + (detail[0].msg || fallback);
  return fallback;
}

/** Fetch JSON from the API. Returns {ok, status, data}; rejects only when the server cannot be reached. */
export async function api(path, { method = "GET", body, auth = true, headers = {} } = {}) {
  const h = { Accept: "application/json", ...headers };
  if (body !== undefined) h["Content-Type"] = "application/json";
  if (auth && token()) h.Authorization = "Bearer " + token();
  let response;
  try {
    response = await fetch(base() + path, { method, headers: h, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new Error("Could not reach the BEDROCK server at " + base() + ". Is the backend running?");
  }
  let data = null;
  const type = response.headers.get("content-type") || "";
  try { data = type.includes("application/json") ? await response.json() : await response.text(); } catch { data = null; }
  return { ok: response.ok, status: response.status, data };
}

export function toast(message, bad = false) {
  let node = $(".toast");
  if (node) node.remove();
  node = el("div", { class: "toast" + (bad ? " bad" : ""), role: "status" }, message);
  document.body.append(node);
  setTimeout(() => node.remove(), 4200);
}

export function money(amount, currency) {
  if (amount === null || amount === undefined) return "Price unavailable";
  return `${currency || "USD"} ${Number(amount).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function dateText(iso) {
  if (!iso) return "date unknown";
  return String(iso).slice(0, 10);
}

export function notice(text, kind = "") {
  return el("div", { class: "notice " + kind }, text);
}

export function select(options, current, ariaLabel) {
  const node = el("select", { "aria-label": ariaLabel || "" });
  options.forEach(([value, label]) => {
    const option = el("option", { value }, label);
    if (String(value) === String(current ?? "")) option.selected = true;
    node.append(option);
  });
  return node;
}

export const sourceLabels = {
  verified_database: "Verified database information",
  calculated_estimate: "Calculated estimate",
  ai_generated: "AI-generated suggestion",
  external_information: "External information",
  unverified_assumption: "Unverified assumption",
};

/** Header account links. `next` is the page to return to after login. */
export function renderAccountLinks(container) {
  if (!container) return;
  const next = encodeURIComponent(location.pathname.split("/").pop() + location.search + location.hash);
  if (isSignedIn()) {
    container.replaceChildren(
      el("a", { href: "dashboards.html" }, "Dashboard"),
      el("a", { href: "profile.html" }, "Profile"),
      el("a", { href: "settings.html" }, "Settings"),
      el("button", { class: "link-btn", onclick: async () => {
        await api("/auth/logout", { method: "POST", auth: false }).catch(() => {});
        localStorage.removeItem(TK); sessionStorage.removeItem(TK);
        location.href = "login.html";
      } }, "Sign out"),
    );
  } else {
    container.replaceChildren(
      el("a", { class: "btn small ghost", href: "login.html?next=" + next }, "Log in"),
      el("a", { class: "btn small primary", href: "signup.html" }, "Sign up"),
    );
  }
}
