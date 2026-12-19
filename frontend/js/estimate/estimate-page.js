// BEDROCK Estimate page: preliminary estimate calculator with editable assumptions, scenarios and saving.
import { $, el, api, errorText, isSignedIn, toast, money, notice, select, renderAccountLinks } from "../platform/core.js";
import { TOWNS } from "../shared/towns.js";

const GROUPS = {
  materials: "Materials", labour: "Labour", extras: "Extras (pool / garage)", transport: "Transport",
  equipment: "Equipment and plant", professional_fees: "Professional fees", contingency: "Contingency",
};
let lastInputs = null;
let lastProjectId = null;

function fillTowns() {
  const town = $("#town");
  TOWNS.forEach((t) => town.append(el("option", { value: t.name }, t.name)));
  town.value = "Harare";
}

function numberOrNull(value) {
  return value === "" || value === null || value === undefined ? null : Number(value);
}

function collectInputs() {
  const body = {
    name: $("#name").value.trim() || "Preliminary estimate",
    town: $("#town").value,
    floor_area_m2: Number($("#floor_area_m2").value),
    bedrooms: Number($("#bedrooms").value),
    bathrooms: Number($("#bathrooms").value),
    quality: $("#quality").value,
    roof_type: $("#roof_type").value,
    roof_material: $("#roof_material").value,
    walls: $("#walls").value,
    garage: Number($("#garage").value),
    pool: $("#pool").checked,
    solar: $("#solar").checked,
    use_supply_prices: $("#use_supply_prices").checked,
    include_labour: $("#include_labour").checked,
    include_transport: $("#include_transport").checked,
    include_equipment: $("#include_equipment").checked,
    include_professional_fees: $("#include_professional_fees").checked,
    contingency_pct: Number($("#contingency_pct").value),
    transport_pct: Number($("#transport_pct").value),
    equipment_pct: Number($("#equipment_pct").value),
    professional_fee_pct: Number($("#professional_fee_pct").value),
  };
  const optional = {
    budget: numberOrNull($("#budget").value), target_currency: $("#target_currency").value || null,
    labour_rate_per_m2: numberOrNull($("#labour_rate_per_m2").value),
    transport_cost: numberOrNull($("#transport_cost").value), waste_pct: numberOrNull($("#waste_pct").value),
  };
  Object.entries(optional).forEach(([key, value]) => { if (value !== null && value !== "") body[key] = value; });
  body.budget_currency = $("#budget_currency").value;
  return body;
}

function prefillFromQuery() {
  const q = new URLSearchParams(location.search);
  const map = { town: "town", floor_area_m2: "floor_area_m2", bedrooms: "bedrooms", bathrooms: "bathrooms", quality: "quality",
    roof_type: "roof_type", roof_material: "roof_material", walls: "walls", garage: "garage", budget: "budget", name: "name" };
  Object.entries(map).forEach(([param, id]) => {
    const value = q.get(param);
    if (value !== null && value !== "" && $(`#${id}`)) $(`#${id}`).value = value;
  });
  if (q.get("pool") === "true" || q.get("pool") === "1") $("#pool").checked = true;
  if (q.get("solar") === "true" || q.get("solar") === "1") $("#solar").checked = true;
  lastProjectId = q.get("project_id") ? Number(q.get("project_id")) : null;
}

function lineTable(lines) {
  const table = el("table");
  table.append(el("tr", {}, ["Group", "Item description", "Qty", "Unit", "Unit price", "Total price", "Currency", "Source", "Source date", "Assumptions", "Confidence / verification"].map((h) => el("th", {}, h))));
  let currentGroup = null;
  lines.forEach((l) => {
    if (l.group !== currentGroup) {
      currentGroup = l.group;
      const groupRows = lines.filter((x) => x.group === currentGroup);
      const totals = {};
      groupRows.forEach((x) => { totals[x.currency] = (totals[x.currency] || 0) + (x.total_price || 0); });
      const label = Object.entries(totals).map(([c, v]) => money(v, c)).join(" · ");
      const tr = el("tr", { class: "group-row" }, el("td", { colspan: "11" }, `${GROUPS[l.group] || l.group} — ${label}`));
      table.append(tr);
    }
    const tr = el("tr");
    tr.append(
      el("td", {}, GROUPS[l.group] || l.group),
      el("td", {}, l.item_description),
      el("td", {}, String(l.quantity)),
      el("td", {}, l.unit),
      el("td", {}, l.unit_price === null ? "Price unavailable" : money(l.unit_price, l.currency)),
      el("td", {}, l.total_price === null ? "Price unavailable" : money(l.total_price, l.currency)),
      el("td", {}, l.currency),
      el("td", {}, l.source),
      el("td", {}, l.source_date),
      el("td", {}, l.assumptions),
      el("td", {}, el("span", { class: "badge " + (l.confidence === "high" ? "ok" : l.confidence === "medium" ? "warn" : "orange") }, l.confidence), el("div", { class: "mut small" }, l.verification_status)),
    );
    table.append(tr);
  });
  const wrap = el("div", { class: "table-wrap" });
  wrap.append(table);
  return wrap;
}

function totalsBlock(totals) {
  const box = el("div");
  if (totals.total === null) {
    box.append(el("div", { class: "big" }, "Not combined"));
    box.append(el("p", { class: "mut" }, "Subtotals by currency: " + (Object.entries(totals.subtotals).map(([c, v]) => money(v, c)).join(" · ") || "none")));
  } else {
    box.append(el("div", { class: "big" }, money(totals.total, totals.currency)));
    if (Object.keys(totals.subtotals).length > 1 || totals.converted) {
      box.append(el("p", { class: "mut" }, "Subtotals by currency: " + Object.entries(totals.subtotals).map(([c, v]) => money(v, c)).join(" · ")));
    }
  }
  (totals.rates_used || []).forEach((r) => box.append(el("p", { class: "mut small" }, `Conversion: 1 ${r.base} = ${r.rate} ${r.quote} (source: ${r.source}; retrieved ${String(r.fetched_at).slice(0, 16).replace("T", " ")}).`)));
  if (totals.converted) box.append(el("p", { class: "mut small" }, "Converted using the stored rate above. The rate date matters: a newer rate changes the result."));
  (totals.notes || []).forEach((n) => box.append(el("p", { class: "mut small" }, n)));
  return box;
}

function renderResult(data) {
  const root = $("#result");
  root.replaceChildren();
  const head = el("div", { class: "card" });
  const top = el("div", { class: "result-head" });
  const left = el("div");
  left.append(el("h2", {}, data.name || "Preliminary estimate"), el("p", { class: "mut" }, data.label), el("p", { class: "mut small" }, data.material_quantities_label || ""));
  const right = el("div");
  right.append(totalsBlock(data.totals));
  top.append(left, right);
  head.append(top);

  const meta = el("div", { class: "form-grid" });
  if (data.budget) {
    const b = el("div", { class: "card tight" });
    b.append(el("h4", {}, "Budget comparison"));
    if (b && data.budget.status !== "not_comparable") {
      b.append(el("div", { class: "big status-" + data.budget.status }, data.budget.status === "over_budget" ? "Over budget" : "Under budget"));
      b.append(el("p", {}, `Budget ${money(data.budget.budget, data.budget.currency)} · variance ${money(data.budget.variance, data.budget.currency)} (${data.budget.variance_pct}%)`));
    } else {
      b.append(el("p", { class: "mut" }, data.budget.note));
    }
    b.append(el("p", { class: "mut small" }, "Preliminary comparison only, not an audit of actual spending."));
    meta.append(b);
  }
  const conf = el("div", { class: "card tight" });
  conf.append(el("h4", {}, "Confidence"));
  conf.append(el("p", {}, el("span", { class: "badge " + (data.confidence.overall === "high" ? "ok" : data.confidence.overall === "medium" ? "warn" : "orange") }, data.confidence.overall), data.confidence.label));
  conf.append(el("p", { class: "mut small" }, `${data.confidence.priced_lines}/${data.confidence.total_lines} lines have a price. ${data.confidence.material_lines_from_suppliers}/${data.confidence.material_lines} material lines use supplier products.`));
  meta.append(conf);
  const time = el("div", { class: "card tight" });
  time.append(el("h4", {}, `Preliminary build period: about ${data.timeline.weeks} week(s)`), el("p", { class: "mut small" }, data.timeline.basis));
  const ul = el("ul", { class: "small" });
  data.timeline.phases.forEach((p) => ul.append(el("li", {}, p)));
  time.append(ul, el("p", { class: "mut small" }, data.timeline.note));
  meta.append(time);
  head.append(meta);
  root.append(head);

  // Group summary
  const groupsCard = el("div", { class: "card" });
  groupsCard.append(el("h3", {}, "Subtotals by group"));
  const gt = el("table");
  gt.append(el("tr", {}, ["Group", "Subtotals / total"].map((h) => el("th", {}, h))));
  Object.entries(data.by_group || {}).forEach(([group, totals]) => {
    const tr = el("tr");
    tr.append(el("td", {}, GROUPS[group] || group), el("td", {}, totals.total === null ? Object.entries(totals.subtotals).map(([c, v]) => money(v, c)).join(" · ") : money(totals.total, totals.currency)));
    gt.append(tr);
  });
  const gw = el("div", { class: "table-wrap" });
  gw.append(gt);
  groupsCard.append(gw);
  groupsCard.append(el("p", { class: "mut small" }, data.confidence.note));
  root.append(groupsCard);

  // Lines
  const linesCard = el("div", { class: "card" });
  linesCard.append(el("h3", {}, `Line-item breakdown (${data.lines.length} lines)`), lineTable(data.lines));
  root.append(linesCard);

  // Exclusions & assumptions
  const fine = el("div", { class: "card" });
  fine.append(el("h3", {}, "Exclusions and assumptions"));
  fine.append(el("p", {}, el("strong", {}, "Not included: "), (data.exclusions || []).join("; ") + "."));
  const details = el("details");
  details.append(el("summary", {}, "All documented assumptions used by the engine"));
  const dl = el("dl", { class: "kv" });
  Object.entries(data.assumptions || {}).forEach(([k, v]) => dl.append(el("dt", {}, k.replace(/_/g, " ")), el("dd", {}, v)));
  details.append(dl);
  fine.append(details);
  const sources = el("details", { style: { marginTop: "8px" } });
  sources.append(el("summary", {}, "Price sources used"));
  const sl = el("ul", { class: "small" });
  const seen = new Set();
  (data.sources || []).forEach((s) => {
    const key = s.source + "|" + s.source_date;
    if (seen.has(key)) return;
    seen.add(key);
    sl.append(el("li", {}, `${s.source} (${s.source_date})${s.type === "supplier_product" ? " — supplier price status: " + s.price_status : " — sample benchmark"}`));
  });
  sources.append(sl);
  fine.append(sources);
  root.append(fine);

  root.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function calculate(event) {
  if (event) event.preventDefault();
  const inputs = collectInputs();
  if (!(inputs.floor_area_m2 > 0)) { toast("Enter a floor area above 0 m².", true); return; }
  lastInputs = inputs;
  $("#calc-btn").disabled = true;
  $("#result").replaceChildren(el("div", { class: "card" }, el("p", { class: "mut" }, "Calculating…")));
  try {
    const r = await api("/estimates/calculate", { method: "POST", body: inputs, auth: false });
    if (!r.ok) { $("#result").replaceChildren(el("div", { class: "card" }, notice(errorText(r.data, "Could not calculate the estimate."), "bad"))); return; }
    renderResult(r.data);
  } catch (error) {
    $("#result").replaceChildren(el("div", { class: "card" }, notice(error.message, "bad")));
  } finally {
    $("#calc-btn").disabled = false;
  }
}

async function compare() {
  if (!lastInputs) lastInputs = collectInputs();
  const out = $("#scenario-result");
  out.replaceChildren(el("div", { class: "card" }, el("p", { class: "mut" }, "Comparing scenarios…")));
  try {
    const r = await api("/estimates/compare", { method: "POST", body: lastInputs, auth: false });
    if (!r.ok) { out.replaceChildren(el("div", { class: "card" }, notice(errorText(r.data, "Could not compare scenarios."), "bad"))); return; }
    const data = r.data;
    const card = el("div", { class: "card" });
    card.append(el("h2", {}, "Economy, standard and premium comparison"), el("p", { class: "mut" }, data.label));
    const table = el("table");
    table.append(el("tr", {}, ["Scenario", "Total", "Subtotals", "Build weeks", "Lines", "Materials lines"].map((h) => el("th", {}, h))));
    data.scenarios.forEach((s) => {
      const tr = el("tr");
      const t = s.totals;
      tr.append(
        el("td", {}, el("strong", {}, s.quality)),
        el("td", {}, t.total === null ? "Not combined" : money(t.total, t.currency)),
        el("td", {}, Object.entries(t.subtotals).map(([c, v]) => money(v, c)).join(" · ")),
        el("td", {}, String(s.timeline.weeks)),
        el("td", {}, String(s.line_count)),
        el("td", {}, String(s.material_lines)),
      );
      table.append(tr);
    });
    const wrap = el("div", { class: "table-wrap" });
    wrap.append(table);
    card.append(wrap, el("p", { class: "mut small" }, data.note));
    const actions = el("div", { class: "actions" });
    ["basic", "standard", "premium"].forEach((quality) => {
      actions.append(el("button", { class: "btn small ghost", type: "button", onclick: () => {
        $("#quality").value = quality;
        calculate();
        window.scrollTo({ top: 0, behavior: "smooth" });
      } }, `Calculate ${quality} line items`));
    });
    card.append(actions);
    out.replaceChildren(card);
    out.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    out.replaceChildren(el("div", { class: "card" }, notice(error.message, "bad")));
  }
}

async function loadProjects() {
  const sel = $("#save-project");
  if (!isSignedIn()) {
    sel.replaceChildren(el("option", { value: "" }, "Sign in to save estimates to a project"));
    $("#save-status").textContent = "Sign in (customer account) to save an estimate and let BEDROCK AI use it as project context.";
    return;
  }
  const r = await api("/projects");
  if (!r.ok) return;
  sel.replaceChildren(el("option", { value: "" }, r.data.length ? "Choose a project" : "No project yet (one will be created)"));
  r.data.forEach((p) => {
    const option = el("option", { value: p.id }, `${p.name} (${p.town})`);
    if (p.id === lastProjectId) option.selected = true;
    sel.append(option);
  });
}

async function saveEstimate() {
  if (!isSignedIn()) {
    $("#save-status").replaceChildren("Sign in to save an estimate. ", el("a", { href: "login.html?next=estimate.html" }, "Log in"));
    return;
  }
  const inputs = lastInputs || collectInputs();
  lastInputs = inputs;
  let projectId = $("#save-project").value ? Number($("#save-project").value) : null;
  const status = $("#save-status");
  status.textContent = "Saving…";
  try {
    if (!projectId) {
      const projects = await api("/projects");
      if (projects.ok && projects.data.length) projectId = projects.data[0].id;
      else {
        const name = prompt("Project name (created in " + inputs.town + "):", "My house project");
        if (!name) { status.textContent = ""; return; }
        const created = await api("/projects", { method: "POST", body: { name, town: inputs.town } });
        if (!created.ok) { status.textContent = errorText(created.data, "Could not create a project."); return; }
        projectId = created.data.id;
      }
    }
    const r = await api(`/projects/${projectId}/estimates`, { method: "POST", body: inputs });
    if (!r.ok) { status.textContent = errorText(r.data, "Could not save the estimate."); return; }
    status.replaceChildren(`Saved estimate #${r.data.id} to project. `, el("a", { href: "assistant.html?project_id=" + projectId }, "Ask BEDROCK about this project"));
    toast("Estimate saved.");
    await loadProjects();
    $("#save-project").value = String(projectId);
  } catch (error) {
    status.textContent = error.message;
  }
}

function init() {
  renderAccountLinks($("#account"));
  fillTowns();
  prefillFromQuery();
  $("#estimate-form").addEventListener("submit", calculate);
  $("#compare-btn").addEventListener("click", compare);
  $("#save-btn").addEventListener("click", saveEstimate);
  loadProjects();
  calculate();
}

init();
