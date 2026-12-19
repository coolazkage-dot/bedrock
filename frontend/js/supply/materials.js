// Project materials dashboard: lines, quantities, product selection, costs, shopping list and report export.
import { TOWN_NAMES } from "../shared/towns.js";
import { api, errorText, isSignedIn, token } from "./api.js";
import { el, notice, money, priceStatusLabel, dateText, toast } from "./ui.js";
import { state, setProject } from "./state.js";

const UNITS = ["bag", "brick", "block", "sheet", "tonne", "m3", "m2", "m", "unit", "litre", "roll", "pack", "length", "set"];

function options(select, pairs, current) {
  pairs.forEach(([value, label]) => {
    const option = el("option", { value }, label);
    if (value === current) option.selected = true;
    select.append(option);
  });
  return select;
}
const field = (label, input) => el("label", { class: "filter-field" }, el("span", {}, label), input);

async function downloadExport(projectId, format) {
  const base = ((window.BEDROCK || {}).API_BASE || "http://localhost:8000").replace(/\/$/, "");
  const response = await fetch(`${base}/projects/${projectId}/materials/export?format=${format}`, {
    headers: token() ? { Authorization: "Bearer " + token() } : {},
  });
  if (!response.ok) { toast("Could not export the report.", true); return; }
  const blob = await response.blob();
  const link = el("a", { href: URL.createObjectURL(blob), download: `materials-project-${projectId}.${format === "csv" ? "csv" : "md"}` });
  document.body.append(link);
  link.click();
  link.remove();
}

export async function renderMaterials(root) {
  root.replaceChildren(el("h2", {}, "Project materials"));
  if (!isSignedIn()) {
    root.append(notice("Sign in to view and manage your project materials list.", "warn"));
    root.append(el("a", { class: "btn primary", href: "login.html?next=supply.html" }, "Sign in"));
    return;
  }
  const projectsResponse = await api("/projects");
  if (!projectsResponse.ok) { root.replaceChildren(notice("Could not load projects.", "bad")); return; }
  const projects = projectsResponse.data;

  if (!state.projectId || !projects.some((p) => p.id === state.projectId)) setProject(projects.length ? projects[0].id : null);

  const top = el("div", { class: "card toolbar" });
  const select = options(el("select", { "aria-label": "Project" }), projects.map((p) => [p.id, `${p.name} (${p.town})`]), state.projectId);
  select.onchange = () => { setProject(Number(select.value)); renderMaterials(root); };
  const newName = el("input", { placeholder: "New project name" });
  const newTown = options(el("select", { "aria-label": "Town" }), TOWN_NAMES.map((t) => [t, t]));
  const create = el("button", { class: "btn ghost", onclick: async () => {
    if (newName.value.trim().length < 1) return;
    const response = await api("/projects", { method: "POST", body: { name: newName.value.trim(), town: newTown.value } });
    if (!response.ok) { toast(errorText(response.data, "Could not create project (homeowner accounts only)."), true); return; }
    setProject(response.data.id);
    renderMaterials(root);
  } }, "Create project");
  top.append(el("label", { class: "filter-field" }, el("span", {}, "Project"), select), field("New project", newName), field("Town", newTown), create);
  root.append(top);

  if (!state.projectId) { root.append(notice("Create a project first, or design a building in BEDROCK Architect.", "warn")); return; }
  const projectId = state.projectId;

  const load = async () => {
    const response = await api(`/projects/${projectId}/materials`);
    if (!response.ok) { root.append(notice(errorText(response.data, "Could not load materials."), "bad")); return; }
    drawMaterials(root, projectId, response.data);
  };
  const holder = el("div", { id: "materialsBody" });
  root.append(holder);

  const draw = async () => {
    const response = await api(`/projects/${projectId}/materials`);
    if (!response.ok) { holder.replaceChildren(notice(errorText(response.data, "Could not load materials."), "bad")); return; }
    holder.replaceChildren();
    const data = response.data;
    const cost = data.cost;

    // Cost summary
    const summary = el("div", { class: "card cost-summary" });
    const totals = cost.total;
    summary.append(el("h3", {}, "Estimated material cost"));
    summary.append(el("div", { class: "cost-grid" },
      el("div", {}, el("span", { class: "mut" }, "Materials subtotal"), el("strong", {}, totals.total === null && Object.keys(totals.subtotals).length > 1 ? "Shown per currency" : Object.entries(totals.subtotals).map(([c, v]) => money(v, c)).join(" + ") || "Price unavailable")),
      el("div", {}, el("span", { class: "mut" }, "Waste allowance"), el("strong", {}, Object.entries(cost.waste_allowance.subtotals).map(([c, v]) => money(v, c)).join(" + ") || "—")),
      el("div", {}, el("span", { class: "mut" }, "Total estimated material cost"), el("strong", { class: "big" }, totals.total === null ? "Not combined (see notes)" : money(totals.total, totals.currency))),
    ));
    if (totals.total === null) {
      summary.append(el("p", { class: "mut" }, "Subtotals by currency: " + (Object.entries(totals.subtotals).map(([c, v]) => money(v, c)).join(", ") || "none")));
    }
    totals.notes.forEach((n) => summary.append(el("p", { class: "mut" }, n)));
    if (totals.rates_used && totals.rates_used.length) {
      totals.rates_used.forEach((r) => summary.append(el("p", { class: "mut" }, `Conversion: 1 ${r.base} = ${r.rate.toFixed(4)} ${r.quote} · source: ${r.source} · retrieved ${dateText(r.fetched_at)}`)));
    }
    summary.append(el("p", { class: "mut" }, "Estimated material cost only. Delivery, labour, professional fees and contingency are separate. Not a professional Bill of Quantities."));
    holder.append(summary);

    // Actions
    const actions = el("div", { class: "row-actions" });
    actions.append(
      el("button", { class: "btn ghost", onclick: async () => {
        const r = await api(`/projects/${projectId}/materials/refresh-prices`, { method: "POST" });
        toast(r.ok ? `Prices refreshed: ${r.data.updated} updated, ${r.data.price_unavailable} without a price.` : errorText(r.data, "Could not refresh."), !r.ok);
        if (r.ok) draw();
      } }, "Refresh prices from catalogue"),
      el("button", { class: "btn ghost", onclick: () => downloadExport(projectId, "markdown") }, "Export report (Markdown)"),
      el("button", { class: "btn ghost", onclick: () => downloadExport(projectId, "csv") }, "Export report (CSV)"),
      el("button", { class: "btn ghost", onclick: async () => {
        const r = await api(`/projects/${projectId}/materials/shopping-list`);
        if (!r.ok) { toast("Could not build the shopping list.", true); return; }
        const modal = el("div", { class: "card shopping-list" });
        modal.append(el("h3", {}, "Shopping list by supplier"));
        r.data.groups.forEach((group) => {
          const g = el("div", { class: "shopping-group" });
          g.append(el("h4", {}, group.supplier ? `${group.supplier.business_name} · ${group.supplier.town} (${group.supplier.verification_status})` : "Supplier unknown"));
          if (group.supplier) g.append(el("div", { class: "mut" }, [group.supplier.contact_email, group.supplier.contact_phone, group.supplier.whatsapp].filter(Boolean).join(" · ") || "No contact details"));
          group.lines.forEach((line) => g.append(el("div", {}, `${line.name} — ${line.quantity_with_waste} ${line.unit} — ${line.line_total_display} (${line.product_name || "product"})`)));
          modal.append(g);
        });
        if (r.data.lines_without_product.length) {
          modal.append(el("h4", {}, "Lines without a selected product"));
          r.data.lines_without_product.forEach((line) => modal.append(el("div", { class: "mut" }, `${line.name} — ${line.quantity_with_waste} ${line.unit}`)));
        }
        modal.append(el("p", { class: "mut" }, r.data.note));
        holder.append(modal);
        modal.scrollIntoView({ behavior: "smooth" });
      } }, "Build shopping list"),
    );
    holder.append(actions);

    // From design
    const designForm = el("form", { class: "card form-grid" });
    const floor = el("input", { type: "number", min: "0", placeholder: "Floor area m² (optional)" });
    const beds = el("input", { type: "number", min: "1", max: "12", value: "3" });
    const baths = el("input", { type: "number", min: "1", max: "10", value: "2" });
    const roofType = options(el("select", {}), [["gable", "Gable"], ["mono", "Mono-pitch"], ["flat", "Flat"], ["hip", "Hip"]]);
    const roofMat = options(el("select", {}), [["metal_sheets", "Metal roofing sheets"], ["concrete_tiles", "Concrete roof tiles"], ["clay_tiles", "Clay roof tiles"]]);
    const quality = options(el("select", {}), [["basic", "Basic"], ["standard", "Standard"], ["premium", "Premium"]], "standard");
    const walls = options(el("select", {}), [["bricks", "Bricks"], ["blocks", "Concrete blocks"]]);
    const solar = el("input", { type: "checkbox" });
    const designMsg = el("div", { class: "mut" });
    designForm.append(el("h3", {}, "Generate materials from a building design"),
      el("p", { class: "mut" }, "Uses documented assumptions and waste allowances. This replaces earlier generated design lines; manual lines stay."),
      field("Floor area m²", floor), field("Bedrooms", beds), field("Bathrooms", baths), field("Roof type", roofType),
      field("Roof material", roofMat), field("Wall type", walls), field("Quality", quality),
      el("label", { class: "check" }, solar, " Solar system"),
      el("div", { class: "filter-actions" }, el("button", { class: "btn primary", type: "submit" }, "Generate materials")), designMsg);
    designForm.onsubmit = async (event) => {
      event.preventDefault();
      designMsg.textContent = "Calculating…";
      const r = await api(`/projects/${projectId}/materials/from-design-with-products`, { method: "POST", body: {
        town: projects.find((p) => p.id === projectId)?.town || "Harare",
        floor_area_m2: Number(floor.value) || 0, bedrooms: Number(beds.value) || 3, bathrooms: Number(baths.value) || 2,
        roof_type: roofType.value, roof_material: roofMat.value, walls: walls.value, quality: quality.value, solar: solar.checked,
      } });
      if (!r.ok) { designMsg.textContent = errorText(r.data, "Could not generate materials."); return; }
      toast(`Created ${r.data.created} material line(s); ${r.data.selected_products} matched to products.`);
      draw();
    };
    holder.append(designForm);

    // Add manual material
    const addForm = el("form", { class: "card form-grid" });
    const name = el("input", { required: true, placeholder: "Material name" });
    const qty = el("input", { type: "number", min: "0.01", step: "0.01", required: true, placeholder: "Quantity" });
    const unit = options(el("select", {}), UNITS.map((u) => [u, u]));
    const waste = el("input", { type: "number", min: "0", max: "50", value: "0", placeholder: "Waste %" });
    const price = el("input", { type: "number", min: "0", step: "0.01", placeholder: "Unit price (optional)" });
    const currency = options(el("select", {}), [["USD", "USD"], ["ZWG", "ZWG"]]);
    const productId = el("input", { type: "number", min: "1", placeholder: "Product ID from marketplace (optional)" });
    const addMsg = el("div", { class: "mut" });
    addForm.append(el("h3", {}, "Add a material line"), field("Material", name), field("Quantity", qty), field("Unit", unit),
      field("Waste %", waste), field("Unit price (user-entered)", price), field("Currency", currency),
      field("Product ID (optional)", productId),
      el("div", { class: "filter-actions" }, el("button", { class: "btn primary", type: "submit" }, "Add material")), addMsg);
    addForm.onsubmit = async (event) => {
      event.preventDefault();
      const body = {
        name: name.value.trim(), quantity: Number(qty.value), unit: unit.value, waste_pct: Number(waste.value) || 0,
        product_id: productId.value === "" ? null : Number(productId.value),
        unit_price: price.value === "" ? null : Number(price.value), currency: currency.value,
      };
      const r = await api(`/projects/${projectId}/materials`, { method: "POST", body });
      if (!r.ok) { addMsg.textContent = errorText(r.data, "Could not add material."); return; }
      draw();
    };
    holder.append(addForm);

    // Lines table
    const table = el("table", { class: "materials-table" });
    table.append(el("tr", {}, ["Material", "Quantity", "Waste %", "Product / supplier", "Price", "Price status / updated", "Status", "Delivery", "Actions"].map((h) => el("th", {}, h))));
    data.materials.forEach((line) => {
      const tr = el("tr");
      const qtyInput = el("input", { type: "number", min: "0.01", step: "0.01", value: line.quantity, "aria-label": "Quantity for " + line.name });
      const wasteInput = el("input", { type: "number", min: "0", max: "50", value: line.waste_pct, "aria-label": "Waste % for " + line.name });
      const status = options(el("select", { "aria-label": "Status" }), [["required", "Required"], ["selected", "Selected"], ["purchased", "Purchased"], ["delivered", "Delivered"]], line.status);
      const delivery = options(el("select", { "aria-label": "Delivery status" }), [["not_ordered", "Not ordered"], ["ordered", "Ordered"], ["in_transit", "In transit"], ["delivered", "Delivered"], ["delayed", "Delayed"]], line.delivery_status);
      const productCell = el("td");
      if (line.product_id) {
        productCell.append(el("a", { href: "#product=" + line.product_id }, "Product #" + line.product_id), el("div", { class: "mut" }, `${line.currency} unit price from catalogue`));
      } else {
        productCell.append(el("a", { href: "#marketplace" }, "Select a product"), el("div", { class: "mut" }, "No product selected"));
      }
      const priceCell = el("td", {}, line.price_display, el("div", { class: "mut" }, "Line: " + line.line_total_display));
      const statusCell = el("td", {}, priceStatusLabel(line.price_status), el("div", { class: "mut" }, "Updated: " + dateText(line.price_updated_at)));
      if (line.warnings && line.warnings.length) statusCell.append(el("div", { class: "warnings" }, line.warnings.join(" ")));
      const actionsCell = el("td");
      actionsCell.append(
        el("button", { class: "btn small primary", onclick: async () => {
          const r = await api(`/projects/${projectId}/materials/${line.id}`, { method: "PATCH", body: {
            quantity: Number(qtyInput.value), waste_pct: Number(wasteInput.value),
            status: status.value, delivery_status: delivery.value,
          } });
          if (!r.ok) { toast(errorText(r.data, "Could not update line."), true); return; }
          draw();
        } }, "Save"),
        el("button", { class: "btn small ghost", onclick: async () => {
          const r = await api(`/projects/${projectId}/materials/${line.id}`, { method: "DELETE" });
          if (r.ok) draw(); else toast(errorText(r.data, "Could not remove line."), true);
        } }, "Remove"),
      );
      tr.append(el("td", {}, el("strong", {}, line.name), el("div", { class: "mut" }, line.unit)), el("td", {}, qtyInput), el("td", {}, wasteInput),
        productCell, priceCell, statusCell, el("td", {}, status), el("td", {}, delivery), actionsCell);
      table.append(tr);
    });
    holder.append(table);
    if (!data.materials.length) holder.append(notice("No materials yet. Generate them from a design or add a line.", "warn"));
  };

  await draw();
}
