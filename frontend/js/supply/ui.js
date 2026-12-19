// Shared UI helpers for the SUPPLY page. Text is always inserted with textContent (no HTML injection).
import { api, errorText, isSignedIn } from "./api.js";
import { state, setProject, toggleCompare } from "./state.js";

export const $ = (selector, root = document) => root.querySelector(selector);

export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  Object.entries(attrs || {}).forEach(([key, value]) => {
    if (value === null || value === undefined || value === false) return;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (value === true) node.setAttribute(key, "");
    else node.setAttribute(key, value);
  });
  children.flat().forEach((child) => {
    if (child === null || child === undefined || child === false) return;
    node.append(child.nodeType ? child : document.createTextNode(String(child)));
  });
  return node;
}

export function toast(message, bad = false) {
  let node = $(".toast");
  if (node) node.remove();
  node = el("div", { class: "toast" + (bad ? " bad" : ""), role: "status" }, message);
  document.body.append(node);
  setTimeout(() => node.remove(), 4200);
}

export function availabilityLabel(value) {
  return {
    in_stock: "In stock (supplier reported)",
    low_stock: "Low stock (supplier reported)",
    out_of_stock: "Out of stock",
    on_order: "On order",
    unknown: "Availability not confirmed",
  }[value] || value || "Availability not confirmed";
}

export function priceStatusLabel(value) {
  return {
    supplier_confirmed: "Confirmed supplier price",
    quoted: "Quoted by supplier",
    indicative: "Indicative price",
    historical: "Historical price",
    user_entered: "User-entered price",
    demo: "Sample demonstration data",
  }[value] || value || "Price status unknown";
}

export function money(amount, currency) {
  if (amount === null || amount === undefined) return "Price unavailable";
  return `${currency || "USD"} ${Number(amount).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function dateText(iso) {
  if (!iso) return "date unknown";
  return String(iso).slice(0, 10);
}

export function productImage(product) {
  if (product.image_url) {
    return el("img", { class: "pimg", src: product.image_url, alt: product.name, loading: "lazy" });
  }
  const initials = (product.category_name || product.category_slug || "B").split(/\s+/).map((w) => w[0]).slice(0, 2).join("").toUpperCase();
  return el("div", { class: "pimg placeholder", "aria-hidden": "true" }, initials);
}

export function priceBlock(product) {
  const box = el("div", { class: "price-block" });
  const price = el("div", { class: "price" + (product.price === null ? " unavailable" : "") },
    product.price === null ? "Price unavailable" : `${money(product.price, product.currency)} / ${product.unit}`);
  box.append(price);
  if (product.package_size) box.append(el("div", { class: "pkg" }, product.package_size));
  if (product.price_status) {
    const tag = el("span", { class: "badge status-" + product.price_status }, priceStatusLabel(product.price_status));
    box.append(tag);
  }
  if (product.is_demo) box.append(el("span", { class: "badge demo" }, "DEMO DATA"));
  if (product.stale) box.append(el("span", { class: "badge warn" }, "Stale / date unknown"));
  return box;
}

export function contactLinks(supplier, contactOptions) {
  const wrap = el("div", { class: "contacts" });
  if (contactOptions && contactOptions.length) {
    contactOptions.forEach((c) => wrap.append(el("a", { class: "contact", href: c.href, target: c.type === "website" ? "_blank" : null, rel: "noopener" }, `${c.type}: ${c.label}`)));
  } else if (supplier) {
    if (supplier.contact_email) wrap.append(el("a", { class: "contact", href: "mailto:" + supplier.contact_email }, "email: " + supplier.contact_email));
    if (supplier.contact_phone) wrap.append(el("a", { class: "contact", href: "tel:" + supplier.contact_phone.replace(/[^0-9+]/g, "") }, "phone: " + supplier.contact_phone));
    if (supplier.whatsapp) wrap.append(el("a", { class: "contact", href: "https://wa.me/" + supplier.whatsapp.replace(/[^0-9]/g, ""), target: "_blank", rel: "noopener" }, "whatsapp: " + supplier.whatsapp));
    if (supplier.website) wrap.append(el("a", { class: "contact", href: supplier.website, target: "_blank", rel: "noopener" }, supplier.website));
  }
  if (!wrap.children.length) wrap.append(el("span", { class: "mut" }, "No contact details published"));
  return wrap;
}

export function loginHint() {
  if (isSignedIn()) return null;
  const box = el("div", { class: "note-box" });
  box.append("You are not signed in. ", el("a", { href: "login.html" }, "Sign in"), " or ",
    el("a", { href: "signup.html" }, "create an account"), " to save products, manage project materials and request quotations.");
  return box;
}

/** Interactive product card used in the marketplace, AI answers and alternatives. */
export function productCard(product, { onAdd, compact = false } = {}) {
  const card = el("article", { class: "pcard" + (compact ? " compact" : "") });
  const top = el("div", { class: "pcard-top" });
  top.append(productImage(product));
  const info = el("div", { class: "pcard-info" });
  info.append(
    el("h3", {}, product.name),
    el("div", { class: "mut" }, [product.brand, product.category_name].filter(Boolean).join(" · ")),
  );
  const supplier = product.supplier;
  if (supplier) {
    const line = el("div", { class: "supplier-line" });
    line.append(el("a", { href: "#supplier=" + supplier.id, onclick: () => location.reload() }, supplier.business_name),
      ` · ${supplier.town}`);
    if (supplier.verification_status === "verified") line.append(el("span", { class: "badge verified" }, "Verified business"));
    else line.append(el("span", { class: "badge unverified" }, "Verification: " + supplier.verification_status));
    if (supplier.rating && supplier.rating.count > 0) line.append(el("span", { class: "badge" }, `Rating ${supplier.rating.average}/5 (${supplier.rating.count})`));
    info.append(line);
  }
  info.append(priceBlock(product));
  const meta = el("div", { class: "pmeta" },
    el("span", {}, "Availability: " + availabilityLabel(product.availability)),
    el("span", {}, "Last updated: " + dateText(product.last_updated)),
    el("span", {}, "Unit: " + product.unit + (product.package_size ? " · " + product.package_size : "")),
    el("span", {}, "Minimum order: " + (product.min_order_qty != null ? product.min_order_qty + " " + product.unit + " (supplier stated)" : "not stated")),
  );
  info.append(meta);
  if (product.warnings && product.warnings.length) {
    info.append(el("div", { class: "warnings" }, product.warnings.join(" ")));
  }
  top.append(info);
  card.append(top);

  const actions = el("div", { class: "pcard-actions" });
  actions.append(el("a", { class: "btn small ghost", href: "#product=" + product.id }, "View product"));
  const compareOn = state.compare.includes(product.id);
  actions.append(el("button", {
    class: "btn small ghost" + (compareOn ? " on" : ""),
    onclick: (event) => {
      const on = toggleCompare(product.id);
      event.currentTarget.classList.toggle("on", on);
      document.dispatchEvent(new CustomEvent("supply:compare-changed"));
    },
  }, "Compare"));
  actions.append(el("button", {
    class: "btn small ghost",
    onclick: async (event) => {
      const button = event.currentTarget;
      if (onAdd) return onAdd(product);
      const response = await api("/supply/saved/" + product.id, { method: "POST" });
      if (response.ok) { toast("Saved to your products"); button.textContent = "Saved"; }
      else { toast(errorText(response.data, "Sign in to save products"), true); if (response.status === 401) setTimeout(() => (location.href = "login.html?next=supply.html"), 800); }
    },
  }, "Save"));
  actions.append(el("button", {
    class: "btn small primary",
    onclick: (event) => addToProject(product, event.currentTarget),
  }, "Add to project"));
  card.append(actions);
  return card;
}

export async function addToProject(product, button) {
  if (!isSignedIn()) { location.href = "login.html?next=supply.html"; return; }
  const projects = await api("/projects");
  if (!projects.ok) { toast(errorText(projects.data, "Could not load your projects"), true); return; }
  if (!projects.data.length) {
    const name = prompt("You have no project yet. Enter a name for a new project in Harare:");
    if (!name) return;
    const created = await api("/projects", { method: "POST", body: { name, town: "Harare" } });
    if (!created.ok) { toast(errorText(created.data, "Could not create a project"), true); return; }
    setProject(created.data.id);
  }
  if (!state.projectId || !projects.data.some((p) => p.id === state.projectId)) {
    setProject(projects.data[0].id);
  }
  const response = await api(`/projects/${state.projectId}/materials`, {
    method: "POST",
    body: {
      name: product.name, category_slug: product.category_slug, quantity: 1,
      unit: product.unit, product_id: product.id, waste_pct: 0, currency: product.currency,
    },
  });
  if (response.ok) {
    if (button) button.textContent = "Added";
    toast("Added to project materials list (quantity 1 " + product.unit + "). Adjust the quantity in Project materials.");
  } else {
    toast(errorText(response.data, "Could not add to project"), true);
  }
}

export function notice(text, kind = "") {
  return el("div", { class: "notice " + kind }, text);
}
