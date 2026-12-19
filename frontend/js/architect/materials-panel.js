// Connects BEDROCK ARCHITECT to BEDROCK SUPPLY product intelligence.
// The structured building model (floor area, footprint, wall area, roof type, rooms)
// is sent to POST /intelligence/design-materials. The answer shows matching products
// and real prices from the database, or "Price unavailable" when no price exists.
import { $, el } from "../shared/dom.js";
import { api, errorText } from "../supply/api.js";
import { addToProject } from "../supply/ui.js";

let sequence = 0;
let timer = null;
let roofMaterialChoice = "metal_sheets";

function roofTypeOf(roofValue) {
  return { flat: "flat", mono: "mono", gable: "gable", hip: "hip" }[roofValue] || "gable";
}

function money(value, currency) {
  if (value === null || value === undefined) return "Price unavailable";
  return `${currency || "USD"} ${Number(value).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function modelFromDesign(design, cost) {
  const layout = cost.layout;
  const wallArea = layout.rooms.reduce((sum, r) => sum + (r.w + r.d), 0) * 2.8;
  const footprint = layout.rooms.filter((r) => r.floor === 0).reduce((sum, r) => sum + r.w * r.d, 0);
  return {
    town: design.brief.loc,
    bedrooms: design.brief.beds,
    bathrooms: design.brief.baths,
    floor_area_m2: Math.round(cost.area * 100) / 100,
    footprint_area_m2: Math.round(footprint * 100) / 100,
    wall_area_m2: Math.round(wallArea * 100) / 100,
    roof_type: roofTypeOf(design.roof || design.concept.roof),
    roof_material: roofMaterialChoice,
    quality: design.brief.quality,
    solar: !!design.brief.solar,
  };
}

export function renderProductRecommendations(design, cost) {
  const holder = $("#matprods");
  if (!holder) return;
  clearTimeout(timer);
  timer = setTimeout(() => loadRecommendations(holder, design, cost), 350);
}

async function loadRecommendations(holder, design, cost) {
  const ticket = ++sequence;
  holder.replaceChildren(el("h2", "Materials & product costs (BEDROCK SUPPLY)"));

  const controls = el("div", "row");
  const label = el("label", "Roof material");
  label.style.fontSize = "13px";
  label.style.display = "flex";
  label.style.gap = "6px";
  label.style.alignItems = "center";
  const select = el("select");
  select.setAttribute("aria-label", "Roof material");
  [["metal_sheets", "Metal roofing sheets"], ["concrete_tiles", "Concrete roof tiles"], ["clay_tiles", "Clay roof tiles"]]
    .forEach(([value, text]) => {
      const option = el("option", text);
      option.value = value;
      if (value === roofMaterialChoice) option.selected = true;
      select.append(option);
    });
  select.onchange = () => {
    roofMaterialChoice = select.value;
    renderProductRecommendations(design, cost);
  };
  label.append("Roof covering:", select);
  controls.append(label);
  holder.append(controls);

  const note = el("p", "Contacts BEDROCK SUPPLY product records…", "note");
  holder.append(note);

  try {
    const response = await api("/intelligence/design-materials", { method: "POST", body: modelFromDesign(design, cost), auth: false });
    if (ticket !== sequence) return;
    if (!response.ok) {
      note.textContent = errorText(response.data, "Could not load product recommendations.");
      return;
    }
    const data = response.data;
    note.textContent = data.label + " Prices come from supplier product records only; missing prices show as Price unavailable.";
    holder.replaceChildren(holder.querySelector("h2"), controls, note);

    // Cost summary
    const summary = el("div");
    const total = data.totals.total;
    const totalText = total.total === null
      ? "Not combined (subtotals: " + Object.entries(total.subtotals).map(([c, v]) => money(v, c)).join(", ") + ")"
      : money(total.total, total.currency);
    const p = el("p");
    p.append(el("strong", "Estimated material cost: "), totalText);
    summary.append(p);
    const p2 = el("p", "Includes waste allowance shown separately per line. Delivery, labour and professional fees are not included.", "note");
    summary.append(p2);
    holder.append(summary);

    // Materials table
    const table = el("table");
    const head = el("tr");
    ["Material", "Quantity incl. waste", "Unit price", "Estimated total", "Price status", "Last updated"].forEach((text) => {
      const th = el("th", text);
      head.append(th);
    });
    table.append(head);
    data.materials.forEach((entry) => {
      const req = entry.requirement;
      const tr = el("tr");
      tr.append(
        el("td", req.name + " (" + req.quantity + " net + " + req.waste_quantity + " waste)"),
        el("td", req.quantity_with_waste + " " + req.unit),
        el("td", entry.unit_price_display),
        el("td", entry.estimated_total_display),
        el("td", entry.price_status || "—"),
        el("td", entry.price_updated_at ? String(entry.price_updated_at).slice(0, 10) : "unknown"),
      );
      table.append(tr);
    });
    holder.append(table);

    // Product cards for materials that have a matching product
    const groups = data.materials.filter((m) => m.recommended_product);
    const matchedNote = el("p", matchedCount(data, groups.length), "note");
    holder.append(matchedNote);

    const grid = el("div", "prod-grid");
    groups.slice(0, 8).forEach((entry) => grid.append(productCard(entry)));
    if (groups.length) holder.append(grid);

    const links = el("div", "row");
    links.append(
      el("a", "Open project materials dashboard", "link-btn"),
      el("a", "Search BEDROCK SUPPLY", "link-btn"),
    );
    const [materialsLink, supplyLink] = links.querySelectorAll("a");
    materialsLink.href = "supply.html#materials";
    supplyLink.href = "supply.html#marketplace";
    holder.append(links);
  } catch (error) {
    if (ticket !== sequence) return;
    note.textContent = "Product intelligence is offline: " + error.message + " Start the BEDROCK backend to see live products and prices.";
  }
}

function matchedCount(data, matched) {
  const missing = data.materials.length - matched;
  if (!data.materials.length) return "No materials returned.";
  return `${matched} of ${data.materials.length} material lines have a matching product in BEDROCK SUPPLY.` + (missing ? ` ${missing} line(s) show Price unavailable until a supplier lists a matching product.` : "");
}

function productCard(entry) {
  const product = entry.recommended_product;
  const card = el("div", "prod-card");
  const title = el("a", product.name, "prod-title");
  title.href = "supply.html#product=" + product.id;
  card.append(title);
  card.append(el("div", [product.brand, product.category_name].filter(Boolean).join(" · "), "prod-mut"));
  const supplier = product.supplier;
  if (supplier) {
    const line = el("div", "prod-mut");
    const link = el("a", supplier.business_name);
    link.href = "supply.html#supplier=" + supplier.id;
    line.append(link, ` · ${supplier.town} · `, supplier.verification_status === "verified" ? "Verified business" : "Verification: " + supplier.verification_status);
    card.append(line);
  }
  const price = el("div", product.price === null ? "prod-price unavailable" : "prod-price");
  price.textContent = product.price === null ? "Price unavailable" : `${money(product.price, product.currency)} / ${product.unit}`;
  card.append(price);
  if (product.package_size) card.append(el("div", product.package_size + " · Last updated " + (product.last_updated ? String(product.last_updated).slice(0, 10) : "date unknown"), "prod-mut"));
  if (product.is_demo) card.append(el("div", "DEMO DATA (sample, not verified market data)", "prod-warn"));
  if (product.warnings && product.warnings.length) {
    card.append(el("div", product.warnings.join(" "), "prod-warn"));
  }
  card.append(el("div", "For " + entry.requirement.name + ": " + entry.requirement.quantity_with_waste + " " + entry.requirement.unit, "prod-mut"));

  const actions = el("div", "row");
  const view = el("a", "View product", "link-btn");
  view.href = "supply.html#product=" + product.id;
  const add = el("button", "Add to project");
  add.onclick = () => addToProject(product, add);
  actions.append(view, add);
  card.append(actions);
  return card;
}
