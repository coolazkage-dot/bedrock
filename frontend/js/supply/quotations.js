// Supplier quotation requests: customer side. Requests are sent to suppliers of the selected products.
// Offers appear only when a real supplier submits one through the Supplier portal.
import { TOWN_NAMES } from "../shared/towns.js";
import { api, errorText, isSignedIn } from "./api.js";
import { el, notice, money, toast, dateText } from "./ui.js";
import { state } from "./state.js";

const field = (label, input) => el("label", { class: "filter-field" }, el("span", {}, label), input);

export async function renderQuotations(root) {
  root.replaceChildren(el("h2", {}, "Quotation requests"));
  if (!isSignedIn()) {
    root.append(notice("Sign in as a customer to request quotations from suppliers.", "warn"));
    root.append(el("a", { class: "btn primary", href: "login.html?next=supply.html" }, "Sign in"));
    return;
  }
  root.append(el("p", { class: "mut" }, "Select products, specify quantities and a delivery location. Suppliers submit their own offers; BEDROCK never creates fake quote responses."));

  const projects = (await api("/projects")).data || [];
  const form = el("form", { class: "card form-grid" });
  const title = el("input", { required: true, placeholder: "Request title e.g. Cement and roofing for my house" });
  const project = el("select", { "aria-label": "Project" });
  project.append(el("option", { value: "" }, "No project (standalone request)"));
  projects.forEach((p) => project.append(el("option", { value: p.id, selected: p.id === state.projectId }, `${p.name} (${p.town})`)));
  const town = el("select", { "aria-label": "Delivery town" });
  TOWN_NAMES.forEach((t) => town.append(el("option", { value: t }, t)));
  const location = el("input", { placeholder: "Delivery location or address" });
  const needed = el("input", { placeholder: "Needed by e.g. 2027-01-20" });
  const notes = el("textarea", { placeholder: "Notes for suppliers" });
  const itemBox = el("div", { class: "item-picker" });
  const msg = el("div", { class: "mut" });
  let selectedItems = [];

  const loadItems = async () => {
    itemBox.replaceChildren();
    selectedItems = [];
    if (!project.value) { itemBox.append(el("p", { class: "mut" }, "Choose a project to pick materials that already have a selected product, or add products from the marketplace to a project.")); return; }
    const response = await api(`/projects/${project.value}/materials`);
    if (!response.ok) { itemBox.append(el("p", { class: "mut" }, "Could not load project materials.")); return; }
    const lines = response.data.materials.filter((m) => m.product_id);
    if (!lines.length) { itemBox.append(el("p", { class: "mut" }, "This project has no products selected yet. Open Project materials and select products.")); return; }
    lines.forEach((line) => {
      const check = el("input", { type: "checkbox" });
      check.checked = true;
      const entry = { product_id: line.product_id, quantity: Math.ceil(line.quantity_with_waste * 100) / 100, line };
      selectedItems.push(entry);
      check.onchange = () => { entry.selected = check.checked; };
      entry.selected = true;
      itemBox.append(el("label", { class: "check" }, check, ` ${line.name} — ${entry.quantity} ${line.unit} (${line.price_display})`));
    });
  };
  project.onchange = loadItems;

  form.append(el("h3", {}, "New quotation request"), field("Title", title), field("Project", project),
    field("Delivery town", town), field("Delivery location", location), field("Needed by", needed),
    field("Notes", notes), el("h4", {}, "Products and quantities"), itemBox,
    el("div", { class: "filter-actions" }, el("button", { class: "btn primary", type: "submit" }, "Send quotation request")), msg);
  form.onsubmit = async (event) => {
    event.preventDefault();
    const items = selectedItems.filter((i) => i.selected).map((i) => ({ product_id: i.product_id, quantity: i.quantity }));
    if (!items.length) { msg.textContent = "Select at least one product."; return; }
    const body = {
      title: title.value.trim(), project_id: project.value ? Number(project.value) : null,
      delivery_town: town.value, delivery_location: location.value.trim(),
      notes: notes.value.trim(), needed_by: needed.value.trim(), items,
    };
    const response = await api("/supply/quotations", { method: "POST", body });
    if (!response.ok) { msg.textContent = errorText(response.data, "Could not send the request."); return; }
    toast("Quotation request sent. Suppliers will see it in their portal.");
    form.reset();
    loadRequests();
  };
  root.append(form);
  await loadItems();

  const list = el("div");
  root.append(el("h3", {}, "My quotation requests"), list);

  const loadRequests = async () => {
    const response = await api("/supply/quotations/mine");
    if (!response.ok) { list.replaceChildren(notice(errorText(response.data, "Could not load requests."), "bad")); return; }
    list.replaceChildren();
    if (!response.data.length) list.append(el("p", { class: "mut" }, "No quotation requests yet."));
    response.data.forEach((req) => {
      const card = el("article", { class: "card" });
      card.append(el("h4", {}, `#${req.id} ${req.title}`),
        el("div", { class: "mut" }, `Delivery: ${req.delivery_town}${req.delivery_location ? " — " + req.delivery_location : ""} · needed by ${req.needed_by || "not stated"} · status: ${req.status}`));
      const table = el("table", {}, el("tr", {}, el("th", {}, "Product"), el("th", {}, "Supplier"), el("th", {}, "Quantity"), el("th", {}, "Listed price")));
      req.items.forEach((i) => table.append(el("tr", {}, el("td", {}, i.product_name), el("td", {}, i.supplier_name), el("td", {}, `${i.quantity} ${i.unit}`), el("td", {}, i.listed_price_display))));
      card.append(table);
      if (!req.responses.length) {
        card.append(notice("No supplier offers yet. Offers appear here only after a real supplier submits one.", "warn"));
      } else {
        card.append(el("h4", {}, `Supplier offers (${req.responses.length})`));
        req.responses.forEach((offer) => {
          const box = el("div", { class: "offer" });
          box.append(el("strong", {}, money(offer.total_amount, offer.currency)),
            ` · delivery ${offer.delivery_cost_display} · lead time ${offer.lead_time_days ?? "not stated"} day(s) · valid until ${offer.valid_until || "not stated"}`,
            el("div", { class: "mut" }, `Supplier: ${offer.supplier.business_name} (${offer.supplier.town}, verification: ${offer.supplier.verification_status}) · status: ${offer.status} · submitted ${dateText(offer.created_at)}${offer.completed_at ? " · completed " + dateText(offer.completed_at) : ""}`),
          );
          if (offer.supplier.rating) {
            box.append(el("div", { class: "mut" }, offer.supplier.rating.count
              ? `Supplier rating: ${offer.supplier.rating.average}/5 from ${offer.supplier.rating.count} completed order(s)`
              : "Supplier rating: no completed-transaction reviews yet"));
          }
          if (offer.notes) box.append(el("p", {}, offer.notes));
          if (offer.supplier.contact_email || offer.supplier.contact_phone) {
            box.append(el("div", { class: "mut" }, [offer.supplier.contact_email, offer.supplier.contact_phone, offer.supplier.whatsapp].filter(Boolean).join(" · ")));
          }
          if (req.status === "open") {
            box.append(el("button", { class: "btn small primary", onclick: async () => {
              if (!confirm(`Select ${offer.supplier.business_name} for this request? Other offers will be marked declined.`)) return;
              const r = await api(`/supply/quotations/${req.id}/select/${offer.id}`, { method: "POST" });
              if (!r.ok) { toast(errorText(r.data, "Could not select offer."), true); return; }
              toast("Supplier selected.");
              loadRequests();
            } }, "Select this supplier"));
          }
          const chosen = req.selected_response_id === offer.id || offer.status === "selected" || offer.status === "completed";
          if (chosen && offer.status === "selected") {
            box.append(el("button", { class: "btn small primary", onclick: async () => {
              if (!confirm(`Mark the order with ${offer.supplier.business_name} as completed? This closes the request and lets you review the supplier.`)) return;
              const r = await api(`/supply/quotations/${req.id}/responses/${offer.id}/complete`, { method: "POST" });
              if (!r.ok) { toast(errorText(r.data, "Could not mark the order completed."), true); return; }
              toast("Order marked completed. You can now review the supplier.");
              loadRequests();
            } }, "Mark order completed"));
          }
          if (chosen && offer.status === "completed") {
            const reviewForm = el("div", { class: "form-grid" });
            const rating = el("select", { "aria-label": "Rating for " + offer.supplier.business_name });
            [[5, "5 — excellent"], [4, "4 — good"], [3, "3 — acceptable"], [2, "2 — poor"], [1, "1 — very poor"]].forEach(([v, l]) => rating.append(el("option", { value: v }, l)));
            const comment = el("input", { placeholder: "Comment about the completed order (optional)", maxlength: "1000" });
            const msg = el("div", { class: "mut" });
            reviewForm.append(
              el("label", { class: "filter-field" }, el("span", {}, "Rating"), rating),
              el("label", { class: "filter-field" }, el("span", {}, "Comment"), comment),
              el("div", { class: "filter-actions" }, el("button", { class: "btn small ghost", onclick: async () => {
                const r = await api(`/supply/quotations/${req.id}/responses/${offer.id}/review`, { method: "POST", body: { rating: Number(rating.value), comment: comment.value.trim() } });
                if (!r.ok) { msg.textContent = errorText(r.data, "Could not save the review. You can review a completed order once."); return; }
                toast("Review saved. Thank you.");
                loadRequests();
              } }, "Submit review")), msg,
            );
            box.append(el("div", { class: "mut" }, "Completed order: you can review this supplier once. Reviews appear only from completed selected offers."), reviewForm);
          }
          card.append(box);
        });
        if (req.offer_comparison && req.offer_comparison.subtotals) {
          const subtotals = Object.entries(req.offer_comparison.subtotals).map(([c, v]) => money(v, c)).join(", ");
          card.append(el("p", { class: "mut" }, `Offers by currency: ${subtotals}. ${req.offer_note}`));
        }
      }
      list.append(card);
    });
  };
  await loadRequests();
}
