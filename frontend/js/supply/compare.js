// Product comparison interface: side-by-side table with warnings about units and package sizes.
import { api, query } from "./api.js";
import { el, notice, money, availabilityLabel, dateText, priceStatusLabel } from "./ui.js";

export async function renderCompare(root, idsCsv) {
  root.replaceChildren(el("p", { class: "mut" }, "Loading comparison…"));
  const ids = idsCsv.split(",").map((x) => x.trim()).filter(Boolean);
  if (ids.length < 2) {
    root.replaceChildren(notice("Choose at least two products to compare. Use Compare on product cards in the marketplace.", "warn"));
    return;
  }
  try {
    const response = await api("/supply/products/compare" + query({ ids: ids.join(",") }), { auth: false });
    if (!response.ok) { root.replaceChildren(notice("Could not load the comparison.", "bad")); return; }
    const data = response.data;
    root.replaceChildren(el("h2", {}, "Compare products"));
    data.warnings.forEach((warning) => root.append(notice(warning, "warn")));
    root.append(el("p", { class: "mut" }, data.note));

    const table = el("table", { class: "compare-table" });
    const head = el("tr", {}, el("th", {}, "Attribute"));
    data.rows.forEach((row) => head.append(el("th", {}, el("a", { href: "#product=" + row.product_id }, row.name))));
    table.append(head);
    const addRow = (label, value) => {
      const tr = el("tr", {}, el("th", {}, label));
      data.rows.forEach((row) => tr.append(el("td", {}, value(row))));
      table.append(tr);
    };
    addRow("Brand", (r) => r.brand || "—");
    addRow("Supplier", (r) => r.supplier || "—");
    addRow("Price", (r) => r.price_display);
    addRow("Unit", (r) => r.unit);
    addRow("Package size", (r) => r.package_size || "not stated");
    addRow("Price status", (r) => priceStatusLabel(r.price_status));
    addRow("Last updated", (r) => dateText(r.last_updated) + (r.stale ? " (stale / unknown)" : ""));
    addRow("Availability", (r) => availabilityLabel(r.availability));
    addRow("Warranty", (r) => r.warranty || "not stated");
    data.spec_keys.forEach((key) => addRow("Spec: " + key, (r) => r.specs[key] === "" || r.specs[key] === undefined ? "—" : String(r.specs[key])));
    root.append(table);
    root.append(el("p", { class: "mut" }, "A higher price does not by itself mean better quality. Check the specifications, warranty and supplier terms."));
  } catch (error) {
    root.replaceChildren(notice(error.message, "bad"));
  }
}
