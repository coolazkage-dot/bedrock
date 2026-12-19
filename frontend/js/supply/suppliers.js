// Supplier discovery, supplier profile pages and the supplier portal (profile, catalogue, CSV import, offers).
import { TOWN_NAMES } from "../shared/towns.js";
import { api, errorText, isSignedIn, query } from "./api.js";
import { $, el, notice, productCard, contactLinks, money, toast, dateText } from "./ui.js";

const KINDS = [
  ["", "Any supplier type"], ["hardware_store", "Hardware store"], ["cement_supplier", "Cement supplier"],
  ["steel_supplier", "Steel supplier"], ["roofing_company", "Roofing company"], ["electrical_supplier", "Electrical supplier"],
  ["plumbing_supplier", "Plumbing supplier"], ["tile_flooring_supplier", "Tile and flooring supplier"],
  ["timber_merchant", "Timber merchant"], ["equipment_supplier", "Construction equipment supplier"],
  ["building_material_wholesaler", "Building material wholesaler"], ["other", "Other"],
];
const UNITS = ["bag", "brick", "block", "sheet", "tonne", "m3", "m2", "m", "unit", "litre", "roll", "pack", "length", "set"];

function ratingBadge(rating) {
  if (!rating) return null;
  if (!rating.count) return el("span", { class: "badge unverified" }, "No completed-order ratings yet");
  return el("span", { class: "badge verified" }, `Rating ${rating.average}/5 from ${rating.count} completed order(s)`);
}

/** Verification record: what was checked, by whom, when, against which evidence, plus the timeline. */
function verificationBlock(v) {
  const box = el("div", { class: "card tight" });
  box.append(el("h4", {}, "Verification record"), el("span", { class: "badge " + (v.verified ? "verified" : "unverified") }, "Status: " + v.status));
  if (v.verified) {
    const dl = el("dl", { class: "kv" });
    dl.append(el("dt", {}, "What was checked"), el("dd", {}, v.what_checked || "not recorded"));
    dl.append(el("dt", {}, "Evidence"), el("dd", {}, v.evidence || "not recorded"));
    dl.append(el("dt", {}, "Checked by"), el("dd", {}, v.checked_by || "administrator"));
    dl.append(el("dt", {}, "Checked at"), el("dd", {}, dateText(v.checked_at)));
    box.append(dl);
  } else {
    box.append(el("p", { class: "mut small" }, "No administrator verification step is recorded for this status. Being registered is not the same as being verified."));
  }
  if (v.note) box.append(el("p", { class: "mut small" }, "Note: " + v.note));
  if (v.timeline && v.timeline.length) {
    const details = el("details");
    details.append(el("summary", {}, `Verification history (${v.timeline.length} step(s))`));
    const ul = el("ul", { class: "small" });
    v.timeline.slice().reverse().forEach((e) => ul.append(el("li", {}, `${e.status} — ${dateText(e.checked_at)} — checked: ${e.what_checked || "not stated"} — evidence: ${e.evidence || "not stated"} — by: ${e.checked_by || "administrator"}`)));
    details.append(ul);
    box.append(details);
  }
  if (v.note_text) box.append(el("p", { class: "mut small" }, v.note_text));
  return box;
}

function options(select, pairs, current) {
  pairs.forEach(([value, label]) => {
    const option = el("option", { value }, label);
    if (value === current) option.selected = true;
    select.append(option);
  });
  return select;
}

export async function renderSuppliers(root) {
  root.replaceChildren(el("h2", {}, "Suppliers in Zimbabwe"));
  root.append(el("p", { class: "mut" }, "Business details are supplied by each business. A supplier shows as verified only after a BEDROCK administrator checks evidence. DEMO suppliers are clearly labelled."));

  const form = el("form", { class: "filters card" });
  const q = el("input", { type: "search", placeholder: "Search supplier name or description", "aria-label": "Search suppliers" });
  const kind = options(el("select", { "aria-label": "Supplier type" }), KINDS);
  const town = options(el("select", { "aria-label": "Town" }), [["", "All towns"], ...TOWN_NAMES.map((t) => [t, t])]);
  const verified = el("input", { type: "checkbox" });
  form.append(
    el("label", { class: "filter-field" }, el("span", {}, "Search"), q),
    el("label", { class: "filter-field" }, el("span", {}, "Supplier type"), kind),
    el("label", { class: "filter-field" }, el("span", {}, "Town"), town),
    el("label", { class: "check" }, verified, " Verified businesses only"),
    el("div", { class: "filter-actions" }, el("button", { class: "btn primary", type: "submit" }, "Find suppliers")),
  );
  const results = el("div");
  form.onsubmit = async (event) => {
    event.preventDefault();
    results.replaceChildren(el("p", { class: "mut" }, "Loading suppliers…"));
    try {
      const response = await api("/supply/suppliers" + query({ q: q.value.trim(), kind: kind.value, town: town.value, verified_only: verified.checked ? "true" : "" }), { auth: false });
      if (!response.ok) { results.replaceChildren(notice("Could not load suppliers.", "bad")); return; }
      drawSupplierList(results, response.data);
    } catch (error) { results.replaceChildren(notice(error.message, "bad")); }
  };
  root.append(form, results);
  form.dispatchEvent(new Event("submit"));
}

function drawSupplierList(box, suppliers) {
  box.replaceChildren();
  if (!suppliers.length) {
    box.append(notice("No suppliers match yet. Suppliers can register in the Supplier portal.", "warn"));
    return;
  }
  const grid = el("div", { class: "sgrid" });
  suppliers.forEach((s) => {
    const card = el("article", { class: "card scard" });
    card.append(el("h3", {}, el("a", { href: "#supplier=" + s.id }, s.business_name)));
    const badge = el("span", { class: "badge " + (s.verification_status === "verified" ? "verified" : "unverified") }, "Verification: " + s.verification_status);
    card.append(badge);
    if (s.is_demo) card.append(el("span", { class: "badge demo" }, "DEMO DATA"));
    const rb = ratingBadge(s.rating);
    if (rb) card.append(rb);
    card.append(el("div", { class: "mut" }, (KINDS.find(([v]) => v === s.kind)?.[1] || s.kind) + " · " + s.town));
    if (s.description) card.append(el("p", {}, s.description));
    card.append(el("div", { class: "mut" }, "Service areas: " + ((s.service_areas || []).join(", ") || s.town)));
    card.append(el("div", { class: "mut" }, "Products listed: " + s.products_count));
    card.append(contactLinks(s));
    grid.append(card);
  });
  box.append(grid);
}

export async function renderSupplierProfile(root, supplierId) {
  root.replaceChildren(el("p", { class: "mut" }, "Loading supplier…"));
  try {
    const response = await api("/supply/suppliers/" + supplierId, { auth: false });
    if (!response.ok) { root.replaceChildren(notice("Supplier not found.", "bad")); return; }
    const s = response.data;
    root.replaceChildren();
    root.append(el("a", { href: "#suppliers", class: "back" }, "← Back to suppliers"));
    const card = el("article", { class: "card" });
    card.append(el("h2", {}, s.business_name),
      el("span", { class: "badge " + (s.verification_status === "verified" ? "verified" : "unverified") }, "Verification: " + s.verification_status),
    );
    if (s.is_demo) card.append(el("span", { class: "badge demo" }, "DEMO DATA"));
    card.append(
      el("p", {}, s.description || "No description supplied."),
      el("div", { class: "pmeta" },
        el("span", {}, "Type: " + (KINDS.find(([v]) => v === s.kind)?.[1] || s.kind)),
        el("span", {}, "Location: " + s.town + (s.address ? ", " + s.address : "")),
        el("span", {}, "Service areas: " + ((s.service_areas || []).join(", ") || s.town)),
        el("span", {}, "Delivery: " + (s.delivery_services || "not stated") + ((s.delivery_options || []).length ? " (" + s.delivery_options.join(", ") + ")" : "")),
      ),
      contactLinks(s),
    );
    const rb = ratingBadge(s.rating);
    if (rb) card.append(el("div", { class: "actions", style: { marginTop: "6px" } }, rb));
    root.append(card);
    if (s.verification) root.append(verificationBlock(s.verification));

    // Completed-transaction reviews
    const reviewCard = el("article", { class: "card" });
    reviewCard.append(el("h3", {}, "Ratings and reviews"));
    const reviewResponse = await api(`/supply/suppliers/${s.id}/reviews`, { auth: false });
    if (reviewResponse.ok) {
      const rv = reviewResponse.data;
      reviewCard.append(el("p", {}, el("strong", {}, rv.rating.count ? `${rv.rating.average} / 5 from ${rv.rating.count} completed order(s)` : "No ratings yet")), el("p", { class: "mut small" }, rv.note));
      rv.reviews.forEach((r) => reviewCard.append(el("div", { class: "structured-box" }, el("strong", {}, `${r.rating} / 5`), el("span", { class: "mut small" }, " · " + dateText(r.created_at)), el("div", {}, r.comment || "No comment"))));
    } else {
      reviewCard.append(el("p", { class: "mut" }, "Could not load reviews."));
    }
    root.append(reviewCard);
    root.append(el("h3", {}, `Product catalogue (${s.catalogue.length})`));
    if (!s.catalogue.length) root.append(notice("This supplier has not listed any products yet.", "warn"));
    const grid = el("div", { class: "pgrid" });
    s.catalogue.forEach((p) => grid.append(productCard(p)));
    root.append(grid);
  } catch (error) { root.replaceChildren(notice(error.message, "bad")); }
}

function productForm(categories, onCreated) {
  const form = el("form", { class: "card form-grid" });
  const name = el("input", { required: true, placeholder: "Product name" });
  const brand = el("input", { placeholder: "Brand" });
  const category = options(el("select", {}, categories.map((c) => [c.slug, `${c.group} — ${c.name}`])));
  const unit = options(el("select", {}, UNITS.map((u) => [u, u])));
  const packageSize = el("input", { placeholder: "Package size e.g. 50 kg bag" });
  const price = el("input", { type: "number", step: "0.01", min: "0", placeholder: "Leave empty if price unavailable" });
  const currency = options(el("select", {}, [["USD", "USD"], ["ZWG", "ZWG"]]));
  const availability = options(el("select", {}, [["unknown", "Not confirmed"], ["in_stock", "In stock"], ["low_stock", "Low stock"], ["out_of_stock", "Out of stock"], ["on_order", "On order"]]));
  const tier = options(el("select", {}, [["", "No tier (rank by price)"], ["economy", "Economy"], ["standard", "Standard"], ["premium", "Premium"]]));
  const priceStatus = options(el("select", {}, [["supplier_confirmed", "Confirmed supplier price"], ["quoted", "Quoted"], ["indicative", "Indicative"], ["demo", "Demo/sample"]]), "supplier_confirmed");
  const minOrder = el("input", { type: "number", min: "0", step: "any", placeholder: "Leave empty if no minimum" });
  const warranty = el("input", { placeholder: "Warranty (if any)" });
  const delivery = el("input", { placeholder: "Delivery options" });
  const specs = el("textarea", { placeholder: "Specifications, one per line: key=value\ne.g. thickness_mm=0.4" });
  const message = el("div", { class: "mut" });
  form.append(
    el("h3", {}, "Add a product"),
    field("Product name", name), field("Brand", brand), field("Category", category), field("Unit of measurement", unit),
    field("Package size", packageSize), field("Price (optional)", price), field("Currency", currency),
    field("Availability", availability), field("Cost tier", tier), field("Price status", priceStatus),
    field("Minimum order quantity (in the product unit)", minOrder),
    field("Warranty", warranty), field("Delivery options", delivery), field("Specifications", specs),
    el("div", { class: "filter-actions" }, el("button", { class: "btn primary", type: "submit" }, "Save product")),
    message,
  );
  form.onsubmit = async (event) => {
    event.preventDefault();
    const specObj = {};
    specs.value.split(/\n/).forEach((line) => {
      const [k, ...rest] = line.split("=");
      if (k && k.trim() && rest.length) specObj[k.trim()] = rest.join("=").trim();
    });
    const body = {
      name: name.value.trim(), brand: brand.value.trim(), category_slug: category.value, unit: unit.value,
      package_size: packageSize.value.trim(), price: price.value === "" ? null : Number(price.value),
      currency: currency.value, availability: availability.value, price_status: priceStatus.value,
      warranty: warranty.value.trim(), delivery_options: delivery.value.trim(), specs: specObj,
      tier: tier.value || null, source: "supplier_submitted",
      min_order_qty: minOrder.value === "" ? null : Number(minOrder.value),
    };
    const response = await api("/supply/suppliers/mine/products", { method: "POST", body });
    if (!response.ok) { message.textContent = errorText(response.data, "Could not save the product."); return; }
    toast("Product saved.");
    form.reset();
    onCreated();
  };
  return form;
}

function field(label, input) {
  return el("label", { class: "filter-field" }, el("span", {}, label), input);
}

export async function renderSupplierPortal(root) {
  root.replaceChildren(el("h2", {}, "Supplier portal"));
  if (!isSignedIn()) {
    root.append(notice("Sign in with a supplier account to register your business and manage your catalogue.", "warn"));
    root.append(el("a", { class: "btn primary", href: "login.html?next=supply.html" }, "Sign in"));
    return;
  }
  const mine = await api("/supply/suppliers/mine");
  if (!mine.ok && mine.status === 404) {
    root.append(el("p", { class: "mut" }, "You do not have a supplier profile yet. Register your business below. New profiles start as “unverified”."));
    const categories = (await api("/supply/categories", { auth: false })).data || [];
    const form = el("form", { class: "card form-grid" });
    const business = el("input", { required: true, placeholder: "Business name" });
    const kind = options(el("select", {}), KINDS.slice(1));
    const town = options(el("select", {}), TOWN_NAMES.map((t) => [t, t]));
    const description = el("textarea", { placeholder: "Business description" });
    const address = el("input", { placeholder: "Physical address" });
    const areas = el("input", { placeholder: "Service areas, comma separated (e.g. Harare, Marondera)" });
    const email = el("input", { type: "email", placeholder: "Contact email" });
    const phone = el("input", { placeholder: "Contact phone" });
    const whatsapp = el("input", { placeholder: "WhatsApp number" });
    const website = el("input", { placeholder: "Website (https://…)" });
    const deliveryServices = el("input", { placeholder: "Delivery services" });
    const message = el("div", { class: "mut" });
    form.append(
      field("Business name", business), field("Supplier type", kind), field("Town", town),
      field("Description", description), field("Physical address", address), field("Service areas", areas),
      field("Contact email", email), field("Contact phone", phone), field("WhatsApp", whatsapp),
      field("Website", website), field("Delivery services", deliveryServices),
      el("div", { class: "filter-actions" }, el("button", { class: "btn primary", type: "submit" }, "Register supplier")),
      message,
    );
    form.onsubmit = async (event) => {
      event.preventDefault();
      const body = {
        business_name: business.value.trim(), kind: kind.value, town: town.value,
        description: description.value, address: address.value, service_areas: areas.value.split(",").map((x) => x.trim()).filter(Boolean),
        contact_email: email.value.trim(), contact_phone: phone.value.trim(), whatsapp: whatsapp.value.trim(),
        website: website.value.trim(), delivery_services: deliveryServices.value,
      };
      const response = await api("/supply/suppliers", { method: "POST", body });
      if (!response.ok) { message.textContent = errorText(response.data, "Could not register supplier."); return; }
      toast("Supplier registered. You can now add products.");
      renderSupplierPortal(root);
    };
    root.append(form);
    return;
  }
  if (!mine.ok) {
    root.append(notice(mine.status === 403 ? "This account does not have the supplier role. Add “Construction Supplier” in Settings → Account roles, or contact support." : errorText(mine.data, "Could not load supplier profile."), "bad"));
    return;
  }
  const supplier = mine.data;
  const categories = (await api("/supply/categories", { auth: false })).data || [];
  const card = el("article", { class: "card" });
  card.append(el("h3", {}, supplier.business_name),
    el("span", { class: "badge " + (supplier.verification_status === "verified" ? "verified" : "unverified") }, "Verification: " + supplier.verification_status),
    el("div", { class: "mut" }, `${supplier.town} · ${supplier.kind} · ${supplier.products_count} product(s)`),
    contactLinks(supplier),
    notice("Supplier details and prices are published as submitted. Verification is done only by a BEDROCK administrator.", "warn"));
  root.append(card);
  if (supplier.verification) root.append(verificationBlock(supplier.verification));

  // Customer enquiries
  root.append(el("h3", {}, "Customer enquiries"));
  const enquiriesResponse = await api("/supply/supplier/enquiries");
  const enquiriesBox = el("div");
  if (!enquiriesResponse.ok) enquiriesBox.append(el("p", { class: "mut" }, "Could not load enquiries."));
  else if (!enquiriesResponse.data.length) enquiriesBox.append(el("p", { class: "mut" }, "No customer enquiries yet."));
  else enquiriesResponse.data.forEach((enq) => {
    const box = el("article", { class: "card" });
    box.append(el("h4", {}, `Enquiry #${enq.id}${enq.product_name ? " — " + enq.product_name : ""}`),
      el("div", { class: "mut" }, `From: ${enq.name || "not given"} · ${enq.email || "no email"} · ${enq.phone || "no phone"} · quantity: ${enq.quantity || "not stated"} · received ${dateText(enq.created_at)} · status: ${enq.status}`),
      el("p", {}, enq.message));
    if (enq.reply) box.append(notice("Your reply: " + enq.reply + " (" + dateText(enq.replied_at) + ")"));
    if (enq.status !== "closed") {
      const reply = el("textarea", { placeholder: "Reply to the customer (stock, price, minimum order, delivery…)", rows: "2" });
      reply.value = enq.reply || "";
      const send = el("button", { class: "btn small primary", onclick: async () => {
        const r = await api(`/supply/supplier/enquiries/${enq.id}/reply`, { method: "POST", body: { reply: reply.value.trim() } });
        if (!r.ok) { toast(errorText(r.data, "Could not send the reply."), true); return; }
        toast("Reply sent.");
        renderSupplierPortal(root);
      } }, "Send reply");
      const close = el("button", { class: "btn small ghost", onclick: async () => {
        const r = await api(`/supply/enquiries/${enq.id}/close`, { method: "POST" });
        if (!r.ok) { toast(errorText(r.data, "Could not close the enquiry."), true); return; }
        renderSupplierPortal(root);
      } }, "Close enquiry");
      box.append(reply, el("div", { class: "pcard-actions" }, send, close));
    }
    enquiriesBox.append(box);
  });
  root.append(enquiriesBox);

  // Catalogue
  root.append(el("h3", {}, "My catalogue"));
  if (!mine.data.catalogue.length) root.append(el("p", { class: "mut" }, "No products yet. Add one below or import a CSV."));
  const list = el("div", { class: "pcard-list" });
  mine.data.catalogue.forEach((p) => {
    const row = el("div", { class: "row-card" });
    row.append(el("div", {}, el("strong", {}, p.name), el("div", { class: "mut" }, `${p.category_name} · ${p.price_display} / ${p.unit} · ${p.package_size || "no package size"} · ${p.availability} · minimum order: ${p.min_order_qty != null ? p.min_order_qty + " " + p.unit : "not stated"}`)));
    const status = options(el("select", { "aria-label": "Availability for " + p.name }), [["in_stock", "In stock"], ["low_stock", "Low stock"], ["out_of_stock", "Out of stock"], ["on_order", "On order"], ["unknown", "Not confirmed"]], p.availability);
    const qty = el("input", { type: "number", min: "0", placeholder: "Qty", "aria-label": "Quantity available" });
    row.append(
      status, qty,
      el("button", { class: "btn small ghost", onclick: async () => {
        const response = await api(`/supply/products/${p.id}/inventory`, { method: "PUT", body: {
          status: status.value, quantity_available: qty.value === "" ? null : Number(qty.value),
        } });
        toast(response.ok ? "Availability updated." : errorText(response.data, "Could not update availability."), !response.ok);
      } }, "Update stock"),
      el("button", { class: "btn small ghost", onclick: async () => {
        const value = prompt("New price for " + p.name + " (leave empty for Price unavailable):", p.price ?? "");
        if (value === null) return;
        const response = await api(`/supply/products/${p.id}`, { method: "PATCH", body: {
          price: value.trim() === "" ? null : Number(value), price_status: "supplier_confirmed",
        } });
        if (response.ok) { toast("Price updated."); renderSupplierPortal(root); }
        else toast(errorText(response.data, "Could not update price."), true);
      } }, "Update price"),
    );
    list.append(row);
  });
  root.append(list);

  root.append(productForm(categories, () => renderSupplierPortal(root)));

  // CSV import
  const csvCard = el("form", { class: "card form-grid" });
  const csvText = el("textarea", { placeholder: "name,brand,category_slug,unit,package_size,price,currency,availability,price_status,specs,warranty\n…", rows: "5" });
  const sourceName = el("input", { placeholder: "Source name e.g. December price list" });
  const sourceUrl = el("input", { placeholder: "Source URL (optional)" });
  const csvMsg = el("div", { class: "mut" });
  csvCard.append(el("h3", {}, "Import catalogue from CSV / spreadsheet"),
    el("p", { class: "mut" }, "Export your spreadsheet as CSV and paste it here. Required columns: name, category_slug, unit. Each row keeps its source and retrieval date."),
    field("CSV text", csvText), field("Source name", sourceName), field("Source URL", sourceUrl),
    el("div", { class: "filter-actions" }, el("button", { class: "btn primary", type: "submit" }, "Import CSV")), csvMsg);
  csvCard.onsubmit = async (event) => {
    event.preventDefault();
    const response = await api("/supply/suppliers/mine/import-csv", { method: "POST", body: {
      csv_text: csvText.value, source_name: sourceName.value.trim(), source_url: sourceUrl.value.trim(),
    } });
    if (!response.ok) { csvMsg.textContent = errorText(response.data, "Import failed."); return; }
    csvMsg.textContent = `Created ${response.data.created} product(s). ${response.data.errors.length} row(s) had errors: ` +
      response.data.errors.map((e) => `row ${e.row}: ${e.error}`).join("; ");
    if (response.data.created) renderSupplierPortal(root);
  };
  root.append(csvCard);

  // Incoming quotation requests
  root.append(el("h3", {}, "Quotation requests for my products"));
  const quoteResponse = await api("/supply/supplier/quotations");
  if (!quoteResponse.ok) { root.append(el("p", { class: "mut" }, "Could not load quotation requests.")); return; }
  if (!quoteResponse.data.length) root.append(el("p", { class: "mut" }, "No customer requests include your products yet."));
  quoteResponse.data.forEach((req) => root.append(supplierQuoteCard(req, () => renderSupplierPortal(root))));
}

function supplierQuoteCard(req, refresh) {
  const card = el("article", { class: "card" });
  card.append(el("h4", {}, `Request #${req.id}: ${req.title}`),
    el("div", { class: "mut" }, `Deliver to ${req.delivery_town}${req.delivery_location ? " — " + req.delivery_location : ""} · needed by ${req.needed_by || "not stated"} · status: ${req.status}`));
  if (req.notes) card.append(el("p", {}, req.notes));
  const table = el("table", {}, el("tr", {}, el("th", {}, "Product"), el("th", {}, "Quantity"), el("th", {}, "Your listed price")));
  req.items.forEach((i) => table.append(el("tr", {}, el("td", {}, i.product_name), el("td", {}, `${i.quantity} ${i.unit}`), el("td", {}, i.listed_price_display))));
  card.append(table);
  if (req.my_response) {
    card.append(notice(`Your offer: ${money(req.my_response.total_amount, req.my_response.currency)} · delivery ${req.my_response.delivery_cost_display} · lead time ${req.my_response.lead_time_days ?? "not stated"} day(s) · status: ${req.my_response.status}`, "ok"));
    return card;
  }
  if (req.status !== "open") { card.append(el("p", { class: "mut" }, "This request is closed.")); return card; }
  const form = el("div", { class: "form-grid" });
  const amount = el("input", { type: "number", min: "0.01", step: "0.01", placeholder: "Total offer" });
  const currency = options(el("select", {}), [["USD", "USD"], ["ZWG", "ZWG"]]);
  const delivery = el("input", { type: "number", min: "0", step: "0.01", placeholder: "Delivery cost (optional)" });
  const lead = el("input", { type: "number", min: "0", placeholder: "Lead time (days)" });
  const valid = el("input", { placeholder: "Valid until e.g. 2027-01-15" });
  const notes = el("textarea", { placeholder: "Offer notes" });
  const msg = el("div", { class: "mut" });
  form.append(field("Total offer", amount), field("Currency", currency), field("Delivery cost", delivery),
    field("Lead time (days)", lead), field("Valid until", valid), field("Notes", notes),
    el("div", { class: "filter-actions" }, el("button", { class: "btn primary", onclick: async () => {
      if (!(Number(amount.value) > 0)) { msg.textContent = "Enter a total offer above 0."; return; }
      const response = await api(`/supply/quotations/${req.id}/responses`, { method: "POST", body: {
        total_amount: Number(amount.value), currency: currency.value,
        delivery_cost: delivery.value === "" ? null : Number(delivery.value),
        lead_time_days: lead.value === "" ? null : Number(lead.value),
        valid_until: valid.value.trim(), notes: notes.value.trim(),
      } });
      if (!response.ok) { msg.textContent = errorText(response.data, "Could not submit the offer."); return; }
      toast("Offer submitted.");
      refresh();
    } }, "Submit offer")), msg);
  card.append(form);
  return card;
}
