// BEDROCK Intelligence answer interface: answer text + grouped product recommendations, costs and alternatives.
import { api, errorText, isSignedIn } from "./api.js";
import { el, notice, productCard, contactLinks, priceStatusLabel, availabilityLabel, dateText, money, toast } from "./ui.js";
import { state } from "./state.js";
import { substitutionBlock } from "./product-detail.js";

export async function renderAsk(root) {
  root.replaceChildren();
  root.append(el("h2", {}, "Ask BEDROCK"));
  root.append(el("p", { class: "mut" }, "Ask about materials, products, prices or suppliers. Answers use a rule-based reader (DEMO MODE, not a language model). Prices come from BEDROCK SUPPLY product records only."));

  const form = el("form", { class: "card" });
  const question = el("textarea", { rows: "3", "aria-label": "Your construction question" });
  question.value = "What materials do I need to build a three-bedroom house?";
  const examples = [
    "What materials do I need to build a three-bedroom house?",
    "Find affordable roofing sheets in Gweru",
    "Show me cement suppliers near Bulawayo",
    "Find solar systems for a three-bedroom house",
  ];
  const chips = el("div", { class: "chips" });
  examples.forEach((text) => chips.append(el("button", { type: "button", class: "chip-btn", onclick: () => { question.value = text; question.focus(); } }, text)));
  const askButton = el("button", { class: "btn primary", type: "submit" }, "Ask BEDROCK");
  form.append(question, chips, el("div", { class: "filter-actions" }, askButton));
  root.append(form);

  const output = el("div");
  root.append(output);

  form.onsubmit = async (event) => {
    event.preventDefault();
    const text = question.value.trim();
    if (text.length < 3) return;
    output.replaceChildren(el("p", { class: "mut" }, "Thinking…"));
    try {
      const response = await api("/intelligence/ask", { method: "POST", body: { question: text } });
      if (!response.ok) { output.replaceChildren(notice(errorText(response.data, "Could not answer."), "bad")); return; }
      drawAnswer(output, response.data, text);
    } catch (error) {
      output.replaceChildren(notice(error.message, "bad"));
    }
  };
}

function drawAnswer(output, data, questionText) {
  output.replaceChildren();
  output.append(el("div", { class: "notice" }, data.answer || ""));
  output.append(el("p", { class: "mut" }, data.label || ""));

  if (data.intent === "general") {
    if (data.suggestions) {
      const list = el("ul");
      data.suggestions.forEach((s) => list.append(el("li", {}, s)));
      output.append(list);
    }
    return;
  }

  if (data.intent === "products") {
    if (!data.products.length) { output.append(notice("No matching product records yet. Price unavailable until a supplier publishes a product.", "warn")); return; }
    const grid = el("div", { class: "pgrid" });
    data.products.forEach((p) => grid.append(productCard(p)));
    output.append(grid);
    if (data.notes) data.notes.forEach((n) => output.append(el("p", { class: "mut" }, n)));
    return;
  }

  if (data.intent === "suppliers") {
    const grid = el("div", { class: "sgrid" });
    data.suppliers.forEach((s) => {
      const card = el("article", { class: "card scard" });
      card.append(el("h3", {}, el("a", { href: "#supplier=" + s.id }, s.business_name)),
        el("span", { class: "badge " + (s.verification_status === "verified" ? "verified" : "unverified") }, "Verification: " + s.verification_status));
      if (s.is_demo) card.append(el("span", { class: "badge demo" }, "DEMO DATA"));
      card.append(el("div", { class: "mut" }, `${s.town} · ${s.kind}`), contactLinks(s.supplier, s.contact_options));
      (s.products || []).forEach((p) => card.append(el("div", { class: "mini-product" }, `${p.name} — ${p.price_display} / ${p.unit} — ${availabilityLabel(p.availability)}`)));
      grid.append(card);
    });
    output.append(grid);
    return;
  }

  // Materials / design answer
  const project = data.project || {};
  const summary = el("div", { class: "card" });
  summary.append(el("h3", {}, `PROJECT: ${project.bedrooms || 3}-bedroom house in ${project.town || "Harare"}`),
    el("div", { class: "mut" }, `Floor area ${project.floor_area_m2} m² · footprint ${project.footprint_area_m2} m² · wall area ${project.wall_area_m2} m² · roof: ${project.roof_type}, ${project.roof_material} (${project.roof_area_m2} m²) · ${project.quality} finish`));

  if (isSignedIn()) {
    const addButton = el("button", { class: "btn primary", onclick: async () => {
      let projectId = state.projectId;
      if (!projectId) {
        const projects = await api("/projects");
        if (!projects.ok || !projects.data.length) {
          const name = prompt("Enter a project name (created in " + (project.town || "Harare") + "):");
          if (!name) return;
          const created = await api("/projects", { method: "POST", body: { name, town: project.town || "Harare" } });
          if (!created.ok) { toast(errorText(created.data, "Could not create a project."), true); return; }
          projectId = created.data.id;
        } else {
          projectId = projects.data[0].id;
        }
      }
      const response = await api(`/projects/${projectId}/materials/from-ask`, { method: "POST", body: { question: questionText } });
      if (response.ok) { state.projectId = projectId; toast(`Added ${response.data.added_to_project} product line(s) to the project materials list.`); }
      else toast(errorText(response.data, "Could not add to the project."), true);
    } }, "Add matched products to project");
    summary.append(addButton);
  } else {
    summary.append(el("p", { class: "mut" }, "Sign in to add these recommendations to a project materials list."));
  }
  output.append(summary);

  // Materials table
  const table = el("table", { class: "materials-table" });
  table.append(el("tr", {}, ["Material", "Quantity (incl. waste)", "Unit price", "Estimated total", "Price status", "Last updated", "Availability"].map((h) => el("th", {}, h))));
  data.materials.forEach((m) => {
    const req = m.requirement;
    const tr = el("tr");
    const product = m.recommended_product;
    tr.append(
      el("td", {}, el("strong", {}, req.name), el("div", { class: "mut" }, `Net ${req.quantity} + waste ${req.waste_quantity} (${req.waste_pct}%)`)),
      el("td", {}, `${req.quantity_with_waste} ${req.unit}`),
      el("td", {}, m.unit_price_display),
      el("td", {}, el("strong", {}, m.estimated_total_display)),
      el("td", {}, m.price_status ? priceStatusLabel(m.price_status) : "—", el("div", { class: "mut" }, m.price_source || "")),
      el("td", {}, dateText(m.price_updated_at)),
      el("td", {}, product ? availabilityLabel(product.availability) : "—"),
    );
    table.append(tr);
  });
  output.append(el("h3", {}, "Materials list and estimated costs"), table);

  // Totals
  const totals = data.totals;
  if (totals) {
    const t = totals.total;
    const card = el("div", { class: "card cost-summary" });
    card.append(el("h3", {}, "Estimated total material cost"),
      el("div", { class: "big" }, t.total === null ? "Not combined (see notes)" : money(t.total, t.currency)));
    card.append(el("p", { class: "mut" }, "Subtotals by currency: " + (Object.entries(t.subtotals).map(([c, v]) => money(v, c)).join(", ") || "none")));
    card.append(el("p", { class: "mut" }, `Includes waste allowance: ${Object.entries(totals.waste_allowance.subtotals).map(([c, v]) => money(v, c)).join(", ") || "—"}`));
    t.notes.forEach((n) => card.append(el("p", { class: "mut" }, n)));
    card.append(el("p", { class: "mut" }, totals.note));
    output.append(card);
  }

  // Grouped product recommendations
  output.append(el("h3", {}, "Available matching products"));
  data.materials.forEach((m) => {
    const group = el("div", { class: "rec-group" });
    const req = m.requirement;
    group.append(el("h4", {}, `${req.name} — ${req.quantity_with_waste} ${req.unit}`));
    if (m.note) group.append(el("p", { class: "mut" }, m.note));
    if (m.recommended_product) {
      group.append(productCard(m.recommended_product));
      if (m.supplier_contact && m.supplier_contact.length) {
        const box = el("div", { class: "card" });
        box.append(el("strong", {}, "Supplier contact"), contactLinks(m.supplier, m.supplier_contact));
        group.append(box);
      }
      const alt = m.alternatives || {};
      const hasAlt = ["economy", "standard", "premium"].some((tier) => (alt[tier] || []).length);
      if (hasAlt) {
        const details = el("details", { class: "alternatives" });
        details.append(el("summary", {}, "Alternative products (economy / standard / premium)"));
        ["economy", "standard", "premium"].forEach((tier) => {
          const list = alt[tier] || [];
          if (!list.length) return;
          details.append(el("h5", {}, tier.toUpperCase()));
          const grid = el("div", { class: "pgrid" });
          list.slice(0, 3).forEach((item) => grid.append(productCard(item, { compact: true })));
          details.append(grid);
        });
        details.append(el("p", { class: "mut" }, "Price tiers are not quality rankings. Compare specifications, warranty and durability."));
        group.append(details);
      }
    }
    output.append(group);
  });

  if (data.suppliers && data.suppliers.length) {
    output.append(el("h3", {}, "Suppliers for these materials"));
    const grid = el("div", { class: "sgrid" });
    data.suppliers.forEach((entry) => {
      const s = entry.supplier;
      const card = el("article", { class: "card scard" });
      card.append(el("h3", {}, el("a", { href: "#supplier=" + s.id }, s.business_name)),
        el("span", { class: "badge " + (s.verification_status === "verified" ? "verified" : "unverified") }, "Verification: " + s.verification_status));
      if (s.is_demo) card.append(el("span", { class: "badge demo" }, "DEMO DATA"));
      card.append(el("div", { class: "mut" }, s.town), contactLinks(s, entry.contact_options));
      entry.products.forEach((p) => card.append(el("div", { class: "mini-product" }, `${p.name} — ${p.price_display} / ${p.unit}`)));
      grid.append(card);
    });
    output.append(grid);
  }

  if (data.substitutions && data.substitutions.length) {
    output.append(el("h3", {}, "Smart material substitution"));
    data.substitutions.forEach((s) => output.append(substitutionBlock(s)));
  }

  const notes = el("details", { class: "card" });
  notes.append(el("summary", {}, "Assumptions and notes"));
  (data.notes || []).forEach((n) => notes.append(el("p", { class: "mut" }, n)));
  Object.entries(data.assumptions || {}).forEach(([key, value]) => notes.append(el("p", { class: "mut" }, `${key.replace(/_/g, " ")}: ${value}`)));
  output.append(notes);
}
