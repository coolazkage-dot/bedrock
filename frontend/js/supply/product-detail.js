// Product detail view: specifications, price source and date, price history, alternatives, substitutions.
import { TOWN_NAMES } from "../shared/towns.js";
import { api, errorText, query } from "./api.js";
import { el, notice, productCard, productImage, priceBlock, contactLinks, availabilityLabel, money, dateText, toast } from "./ui.js";

export async function renderProductDetail(root, productId) {
  root.replaceChildren(el("p", { class: "mut" }, "Loading product…"));
  try {
    const response = await api("/supply/products/" + productId, { auth: false });
    if (!response.ok) { root.replaceChildren(notice("Product not found.", "bad")); return; }
    const p = response.data;
    root.replaceChildren();

    const back = el("a", { href: "#marketplace", class: "back" }, "← Back to marketplace");
    root.append(back);

    const card = el("article", { class: "card detail" });
    const head = el("div", { class: "detail-head" });
    head.append(productImage(p));
    const info = el("div");
    info.append(
      el("h2", {}, p.name),
      el("div", { class: "mut" }, [p.brand, p.category_group, p.category_name].filter(Boolean).join(" · ")),
      el("p", {}, p.description || "No description supplied."),
      priceBlock(p),
      el("div", { class: "pmeta" },
        el("span", {}, "Unit of measurement: " + p.unit),
        el("span", {}, "Package size: " + (p.package_size || "not stated")),
        el("span", {}, "Availability: " + availabilityLabel(p.availability)),
        el("span", {}, "Last updated: " + dateText(p.last_updated)),
        el("span", {}, "Price source: " + (p.source || "not stated")),
        el("span", {}, "Retrieved: " + dateText(p.retrieved_at)),
        el("span", {}, "Warranty: " + (p.warranty || "not stated")),
        el("span", {}, "Delivery options: " + (p.delivery_options || "not stated")),
        el("span", {}, "Minimum order quantity: " + (p.min_order_qty != null ? p.min_order_qty + " " + p.unit + " (supplier stated)" : "not stated")),
      ),
    );
    if (p.warnings && p.warnings.length) info.append(el("div", { class: "warnings" }, p.warnings.join(" ")));
    head.append(info);
    card.append(head);

    if (p.specs && Object.keys(p.specs).length) {
      card.append(el("h3", {}, "Specifications"));
      const table = el("table", { class: "spec-table" });
      Object.entries(p.specs).forEach(([key, value]) => table.append(el("tr", {}, el("th", {}, key), el("td", {}, typeof value === "object" ? JSON.stringify(value) : String(value)))));
      card.append(table);
    }

    const actions = el("div", { class: "pcard-actions" });
    actions.append(
      el("button", { class: "btn primary", onclick: () => import("./ui.js").then((ui) => ui.addToProject(p)) }, "Add to project"),
      el("button", { class: "btn ghost", onclick: async () => {
        const r = await api("/supply/saved/" + p.id, { method: "POST" });
        alert(r.ok ? "Saved to your products." : "Sign in to save products.");
      } }, "Save product"),
      el("a", { class: "btn ghost", href: "#compare=" + p.id }, "Open compare"),
    );
    card.append(actions);
    root.append(card);

    if (p.supplier) {
      const supplierCard = el("article", { class: "card" });
      supplierCard.append(el("h3", {}, "Supplier"));
      const line = el("div", { class: "supplier-line" });
      line.append(el("a", { href: "#supplier=" + p.supplier.id }, p.supplier.business_name), ` · ${p.supplier.town} · `);
      line.append(el("span", { class: "badge " + (p.supplier.verification_status === "verified" ? "verified" : "unverified") },
        "Verification: " + p.supplier.verification_status));
      if (p.supplier.rating && p.supplier.rating.count > 0) {
        line.append(el("span", { class: "badge" }, `Rating ${p.supplier.rating.average}/5 from ${p.supplier.rating.count} completed order(s)`));
      }
      supplierCard.append(line, contactLinks(p.supplier));
      if (p.supplier.is_demo) supplierCard.append(notice("This supplier is demonstration data, not a real business.", "warn"));
      root.append(supplierCard);
    }

    // Product enquiry to the supplier (quantity, min order, availability, delivery)
    root.append(enquiryForm(p));

    // Recommendation engine for this product
    const recCard = el("article", { class: "card" });
    recCard.append(el("h3", {}, "Recommended alternatives"), el("p", { class: "mut" }, "Scored on price, tier, availability, location, delivery information, specifications and price freshness. Reasons and warnings are shown."));
    const recControls = el("div", { class: "form-grid" });
    const recTown = el("select", { "aria-label": "Delivery town for recommendations" });
    recTown.append(el("option", { value: "" }, "No town preference"));
    TOWN_NAMES.forEach((t) => recTown.append(el("option", { value: t }, t)));
    const recQuality = el("select", { "aria-label": "Quality tier for recommendations" });
    [["basic", "Economy / basic"], ["standard", "Standard"], ["premium", "Premium"]].forEach(([v, l]) => recQuality.append(el("option", { value: v }, l)));
    recQuality.value = "standard";
    const recApp = el("input", { type: "text", placeholder: "Intended use e.g. roof sheeting", "aria-label": "Intended application for recommendations" });
    const recDelivery = el("input", { type: "checkbox" });
    const recOut = el("div");
    recControls.append(
      el("label", { class: "filter-field" }, el("span", {}, "Town"), recTown),
      el("label", { class: "filter-field" }, el("span", {}, "Quality tier"), recQuality),
      el("label", { class: "filter-field" }, el("span", {}, "Intended application"), recApp),
      el("label", { class: "check" }, recDelivery, " Delivery required"),
      el("div", { class: "filter-actions" }, el("button", { class: "btn ghost", type: "button", onclick: loadRecs }, "Show recommendations")),
    );
    async function loadRecs() {
      recOut.replaceChildren(el("p", { class: "mut" }, "Scoring products…"));
      try {
        const r = await api("/supply/products/" + p.id + "/recommendations" + query({
          town: recTown.value, quality: recQuality.value, application: recApp.value.trim(),
          delivery_required: recDelivery.checked ? "true" : "",
        }), { auth: false });
        if (!r.ok) { recOut.replaceChildren(notice(errorText(r.data, "Could not load recommendations."), "bad")); return; }
        const data = r.data;
        recOut.replaceChildren(el("p", { class: "mut small" }, data.note));
        if (!data.count) { recOut.append(notice("No alternatives in the same category and unit yet.", "warn")); return; }
        data.recommendations.forEach((item) => {
          if (item.id === p.id) return;
          const rec = item.recommendation;
          const box = el("div", { class: "card tight" });
          box.append(el("div", { class: "supplier-line" },
            el("strong", {}, `#${rec.rank} ${item.name}`),
            el("span", { class: "badge verified" }, `Score ${rec.score}/100`),
            el("span", {}, item.price_display || "Price unavailable"),
            el("a", { href: "#product=" + item.id }, "View"),
          ));
          box.append(el("div", { class: "pmeta" },
            item.supplier ? el("span", {}, `${item.supplier.business_name} · ${item.supplier.town} · verification: ${item.supplier.verification_status}`) : null,
            el("span", {}, "Availability: " + availabilityLabel(item.availability)),
            el("span", {}, "Minimum order: " + (item.min_order_qty != null ? item.min_order_qty + " " + item.unit : "not stated")),
          ));
          const ul = el("ul", { class: "small" });
          rec.reasons.forEach((reason) => ul.append(el("li", {}, "+ " + reason)));
          rec.warnings.forEach((warning) => ul.append(el("li", { class: "warnings" }, "! " + warning)));
          box.append(ul);
          recOut.append(box);
        });
      } catch (error) { recOut.replaceChildren(notice(error.message, "bad")); }
    }
    recCard.append(recControls, recOut);
    root.append(recCard);

    // Price history
    const historyCard = el("article", { class: "card" });
    historyCard.append(el("h3", {}, "Price history"));
    if (!p.price_history || !p.price_history.length) {
      historyCard.append(el("p", { class: "mut" }, "No historical observations recorded for this product yet."));
    } else {
      const table = el("table", {}, el("tr", {}, el("th", {}, "Observed"), el("th", {}, "Price"), el("th", {}, "Status"), el("th", {}, "Source"), el("th", {}, "Note")));
      p.price_history.forEach((h) => table.append(el("tr", {}, el("td", {}, dateText(h.observed_at)), el("td", {}, money(h.price, h.currency)), el("td", {}, h.price_status), el("td", {}, h.source || "—"), el("td", {}, h.note || ""))));
      historyCard.append(table);
    }
    root.append(historyCard);

    // Alternatives
    const altResponse = await api(`/supply/products/${p.id}/alternatives`, { auth: false });
    if (altResponse.ok) {
      const alt = altResponse.data;
      const altCard = el("article", { class: "card" });
      altCard.append(el("h3", {}, "Product alternatives (same category and unit)"));
      ["economy", "standard", "premium"].forEach((tier) => {
        altCard.append(el("h4", {}, tier.toUpperCase()));
        const list = alt.tiers[tier] || [];
        if (!list.length) { altCard.append(el("p", { class: "mut" }, "No " + tier + " products listed in this unit.")); return; }
        const grid = el("div", { class: "pgrid" });
        list.slice(0, 4).forEach((item) => grid.append(productCard(item, { compact: true })));
        altCard.append(grid);
      });
      alt.notes.forEach((n) => altCard.append(el("p", { class: "mut" }, n)));
      if (alt.substitutions && alt.substitutions.length) {
        altCard.append(el("h3", {}, "Smart material substitution"));
        alt.substitutions.forEach((s) => altCard.append(substitutionBlock(s)));
      }
      root.append(altCard);
    }
  } catch (error) {
    root.replaceChildren(notice(error.message, "bad"));
  }
}

function enquiryForm(p) {
  const card = el("article", { class: "card" });
  card.append(el("h3", {}, "Enquire about this product"),
    el("p", { class: "mut" }, "Ask the supplier about stock, minimum order quantity, delivery or a current price. BEDROCK does not create automatic replies. The reply appears in your enquiries when the supplier answers."));
  const form = el("form", { class: "form-grid" });
  const name = el("input", { placeholder: "Your name", maxlength: "100", autocomplete: "name" });
  const email = el("input", { type: "email", placeholder: "Email for the reply", maxlength: "120", autocomplete: "email" });
  const phone = el("input", { placeholder: "Phone number (if no email)", maxlength: "40", autocomplete: "tel" });
  const quantity = el("input", { type: "text", placeholder: p.min_order_qty != null ? `Quantity e.g. ${p.min_order_qty} ${p.unit} (minimum ${p.min_order_qty})` : "Quantity needed e.g. 20 bags", maxlength: "60" });
  const message = el("textarea", { placeholder: "Message e.g. Is this in stock? What is the delivery cost to Gweru?", required: true, minlength: "5", maxlength: "2000" });
  const msg = el("div", { class: "mut", style: { flexBasis: "100%" } });
  form.append(
    el("label", { class: "filter-field" }, el("span", {}, "Name"), name),
    el("label", { class: "filter-field" }, el("span", {}, "Email"), email),
    el("label", { class: "filter-field" }, el("span", {}, "Phone"), phone),
    el("label", { class: "filter-field" }, el("span", {}, "Quantity needed"), quantity),
    el("label", { class: "filter-field", style: { flexBasis: "100%" } }, el("span", {}, "Message"), message),
    el("div", { class: "filter-actions" }, el("button", { class: "btn primary", type: "submit" }, "Send enquiry")),
    msg,
  );
  form.onsubmit = async (event) => {
    event.preventDefault();
    if (!email.value.trim() && !phone.value.trim()) { msg.textContent = "Give an email address or phone number so the supplier can reply."; return; }
    msg.textContent = "Sending…";
    try {
      const r = await api("/supply/enquiries", { method: "POST", body: {
        product_id: p.id, supplier_id: p.supplier ? p.supplier.id : null,
        name: name.value.trim(), email: email.value.trim(), phone: phone.value.trim(),
        quantity: quantity.value.trim(), message: message.value.trim(),
      } });
      if (!r.ok) { msg.textContent = errorText(r.data, "Could not send the enquiry."); return; }
      msg.textContent = `Enquiry #${r.data.id} sent to ${r.data.supplier_name}. Status: ${r.data.status}.`;
      message.value = "";
      toast("Enquiry sent to the supplier.");
    } catch (error) { msg.textContent = error.message; }
  };
  card.append(form);
  return card;
}

export function substitutionBlock(s) {
  const box = el("div", { class: "substitution" });
  box.append(el("h4", {}, s.title), el("div", { class: "mut" }, `${s.option_a} versus ${s.option_b}`));
  [["Cost", s.cost], ["Performance", s.performance], ["Installation", s.installation], ["Maintenance", s.maintenance], ["Suitability", s.suitability]]
    .forEach(([label, text]) => box.append(el("p", {}, el("strong", {}, label + ": "), text)));
  if (s.structural_review) box.append(el("span", { class: "badge warn" }, "Structural change: needs professional review"));
  return box;
}
