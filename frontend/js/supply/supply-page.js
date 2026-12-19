// Entry point for supply.html: tabs, deep links (#product=, #supplier=, #compare=) and account links.
import { $, el, loginHint } from "./ui.js";
import { isSignedIn } from "./api.js";
import { renderMarketplace, compareBar } from "./marketplace.js";
import { renderProductDetail } from "./product-detail.js";
import { renderCompare } from "./compare.js";
import { renderSuppliers, renderSupplierProfile, renderSupplierPortal } from "./suppliers.js";
import { renderMaterials } from "./materials.js";
import { renderQuotations } from "./quotations.js";
import { renderAsk } from "./ask.js";

const TABS = [
  ["marketplace", "Marketplace"],
  ["suppliers", "Suppliers"],
  ["ask", "Ask BEDROCK"],
  ["materials", "Project materials"],
  ["quotations", "Quotations"],
  ["supplier-portal", "Supplier portal"],
];

let renderToken = 0;

function setActiveTab(name) {
  document.querySelectorAll("[data-tab]").forEach((button) => button.classList.toggle("on", button.dataset.tab === name));
}

async function route() {
  const token = ++renderToken;
  const view = $("#view");
  const hash = location.hash.replace(/^#/, "");
  const [head, value] = hash.split("=");
  setActiveTab(head || "marketplace");
  const guard = () => { if (token !== renderToken) return false; return true; };

  if (head === "product" && value) {
    const holder = el("div");
    view.replaceChildren(holder);
    await renderProductDetail(holder, value);
    return;
  }
  if (head === "supplier" && value) {
    const holder = el("div");
    view.replaceChildren(holder);
    await renderSupplierProfile(holder, value);
    return;
  }
  if (head === "compare" && value) {
    const holder = el("div");
    view.replaceChildren(holder);
    await renderCompare(holder, value);
    return;
  }
  const holder = el("div");
  view.replaceChildren(holder);
  if (head === "suppliers") await renderSuppliers(holder);
  else if (head === "ask") await renderAsk(holder);
  else if (head === "materials") await renderMaterials(holder);
  else if (head === "quotations") await renderQuotations(holder);
  else if (head === "supplier-portal") await renderSupplierPortal(holder);
  else {
    await renderMarketplace(holder);
    holder.append(el("div", { class: "compare-holder" }));
    const holder2 = holder.lastChild;
    holder2.replaceChildren(compareBar());
    document.addEventListener("supply:compare-changed", () => holder2.replaceChildren(compareBar()));
  }
  if (!guard()) return;
}

function initHeader() {
  const account = $("#account");
  if (isSignedIn()) {
    account.replaceChildren(
      el("a", { href: "dashboards.html" }, "Dashboard"),
      el("a", { href: "profile.html" }, "Profile"),
      el("a", { href: "settings.html" }, "Settings"),
      el("button", { class: "link-btn", onclick: async () => {
        const { api } = await import("./api.js");
        try { await api("/auth/logout", { method: "POST" }); } catch { /* ignore */ }
        localStorage.removeItem("bedrock.token");
        sessionStorage.removeItem("bedrock.token");
        location.href = "login.html";
      } }, "Sign out"),
    );
  } else {
    account.replaceChildren(el("a", { class: "btn small ghost", href: "login.html?next=supply.html" }, "Log in"),
      el("a", { class: "btn small primary", href: "signup.html" }, "Sign up"));
  }
}

document.querySelectorAll("[data-tab]").forEach((button) => {
  button.onclick = () => { location.hash = "#" + button.dataset.tab; };
});
window.addEventListener("hashchange", route);
document.addEventListener("supply:tab", () => route());
initHeader();
route();
