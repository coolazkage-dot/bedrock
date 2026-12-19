// BEDROCK SUPPLY marketplace: search, filters, product cards, compare bar.
import { TOWN_NAMES } from "../shared/towns.js";
import { api, errorText, query } from "./api.js";
import { $, el, notice, productCard, toast, availabilityLabel, dateText } from "./ui.js";
import { state } from "./state.js";

let categoriesCache = null;

async function getCategories() {
  if (categoriesCache) return categoriesCache;
  const response = await api("/supply/categories", { auth: false });
  categoriesCache = response.ok ? response.data : [];
  return categoriesCache;
}

export function compareBar() {
  const bar = el("div", { class: "compare-bar" });
  if (!state.compare.length) {
    bar.append(el("span", { class: "mut" }, "Compare list is empty. Use Compare on up to 4 products."));
    return bar;
  }
  bar.append(el("strong", {}, `Compare (${state.compare.length}/4): `), state.compare.map((id) => " #" + id).join(""));
  bar.append(el("a", { class: "btn small primary", href: "#compare=" + state.compare.join(",") }, "Compare products"));
  bar.append(el("button", { class: "btn small ghost", onclick: () => { state.compare.length = 0; localStorage.removeItem("bedrock.supply.compare"); document.dispatchEvent(new CustomEvent("supply:compare-changed")); } }, "Clear"));
  return bar;
}

export async function renderMarketplace(root) {
  const categories = await getCategories();
  root.replaceChildren();
  root.append(el("h2", {}, "BEDROCK SUPPLY marketplace"));
  root.append(el("p", { class: "mut" }, "Discover construction products listed by suppliers in Zimbabwe. Prices come from product records only. A missing price is shown as Price unavailable."));

  // Natural language search
  const natural = el("form", { class: "natural-search" });
  const naturalInput = el("input", { type: "search", placeholder: "Try: Find affordable roofing sheets in Gweru", "aria-label": "Natural language search", value: state.filters.q || "" });
  const naturalButton = el("button", { class: "btn primary", type: "submit" }, "Ask BEDROCK");
  natural.append(naturalInput, naturalButton);
  const naturalInfo = el("div", { class: "mut" });
  natural.onsubmit = async (event) => {
    event.preventDefault();
    const text = naturalInput.value.trim();
    if (!text) return;
    naturalInfo.textContent = "Searching…";
    try {
      const response = await api("/supply/natural-search" + query({ q: text }), { auth: false });
      if (!response.ok) { naturalInfo.textContent = errorText(response.data, "Search failed."); return; }
      const { understood, result } = response.data;
      if (result.intent === "suppliers") {
        naturalInfo.textContent = "We understood a supplier search. Opening supplier results…";
        location.hash = "#suppliers";
        sessionStorage.setItem("bedrock.supply.supplierSearch", JSON.stringify({ q: text, town: understood.town }));
        document.dispatchEvent(new CustomEvent("supply:tab", { detail: "suppliers" }));
        return;
      }
      const products = result.products || [];
      naturalInfo.textContent = `${result.answer || ""} Understood: ${understood.categories.join(", ") || "all categories"}${understood.town ? " · " + understood.town : ""}${understood.max_price ? " · max " + understood.max_price : ""}`;
      drawResults(resultsBox, products, `Results for “${text}”`);
    } catch (error) {
      naturalInfo.textContent = error.message;
    }
  };
  root.append(natural, naturalInfo);
  root.append(recommendationPanel(categories));

  // Filter form
  const form = el("form", { class: "filters card" });
  const search = el("input", { type: "search", placeholder: "Keyword (name, brand, description)", "aria-label": "Keyword", value: state.filters.text || "" });
  const category = el("select", { "aria-label": "Category" });
  category.append(el("option", { value: "" }, "All categories"));
  const groups = {};
  categories.forEach((c) => {
    (groups[c.group] = groups[c.group] || []).push(c);
  });
  Object.entries(groups).forEach(([group, list]) => {
    const optgroup = el("optgroup", { label: group });
    list.forEach((c) => optgroup.append(el("option", { value: c.slug }, c.name)));
    category.append(optgroup);
  });
  category.value = state.filters.category || "";
  const brand = el("input", { type: "text", placeholder: "Brand", "aria-label": "Brand", value: state.filters.brand || "" });
  const town = el("select", { "aria-label": "Supplier location" });
  town.append(el("option", { value: "" }, "All locations"));
  TOWN_NAMES.forEach((name) => town.append(el("option", { value: name }, name)));
  town.value = state.filters.town || "";
  const availability = el("select", { "aria-label": "Availability" });
  [["", "Any availability"], ["in_stock", "In stock (supplier reported)"], ["low_stock", "Low stock"], ["out_of_stock", "Out of stock"], ["on_order", "On order"], ["unknown", "Not confirmed"]]
    .forEach(([value, label]) => availability.append(el("option", { value }, label)));
  availability.value = state.filters.availability || "";
  const unit = el("select", { "aria-label": "Unit" });
  [["", "Any unit"], ["bag", "bag"], ["brick", "brick"], ["block", "block"], ["sheet", "sheet"], ["tonne", "tonne"], ["m3", "m³"], ["m2", "m²"], ["m", "m"], ["litre", "litre"], ["roll", "roll"], ["unit", "unit"], ["set", "set"], ["pack", "pack"]]
    .forEach(([value, label]) => unit.append(el("option", { value }, label)));
  unit.value = state.filters.unit || "";
  const minPrice = el("input", { type: "number", min: "0", placeholder: "Min price", "aria-label": "Minimum price", value: state.filters.min_price || "" });
  const maxPrice = el("input", { type: "number", min: "0", placeholder: "Max price", "aria-label": "Maximum price", value: state.filters.max_price || "" });
  const spec = el("input", { type: "text", placeholder: "Spec filter e.g. profile=IBR", "aria-label": "Specification filter", value: state.filters.spec || "" });
  const sort = el("select", { "aria-label": "Sort" });
  [["relevance", "Sort: relevance"], ["price_asc", "Price: low to high"], ["price_desc", "Price: high to low"], ["newest", "Newest price update"]]
    .forEach(([value, label]) => sort.append(el("option", { value }, label)));
  sort.value = state.filters.sort || "relevance";
  const inStock = el("input", { type: "checkbox", checked: !!state.filters.in_stock_only });

  form.append(
    field("Keyword", search), field("Category", category), field("Brand", brand), field("Supplier location", town),
    field("Availability", availability), field("Unit of measurement", unit), field("Min price", minPrice),
    field("Max price", maxPrice), field("Specification (key=value)", spec), field("Sort", sort),
    el("label", { class: "check" }, inStock, " In stock only"),
  );
  const actions = el("div", { class: "filter-actions" });
  actions.append(
    el("button", { class: "btn primary", type: "submit" }, "Search"),
    el("button", { class: "btn ghost", type: "button", onclick: () => { state.filters = {}; renderMarketplace(root); } }, "Clear filters"),
  );
  form.append(actions);

  const resultsBox = el("div");
  const barHolder = el("div");
  barHolder.append(compareBar());

  form.onsubmit = async (event) => {
    event.preventDefault();
    state.filters = {
      text: search.value.trim(), category: category.value, brand: brand.value.trim(), town: town.value,
      availability: availability.value, unit: unit.value, min_price: minPrice.value, max_price: maxPrice.value,
      spec: spec.value.trim(), sort: sort.value, in_stock_only: inStock.checked,
    };
    resultsBox.replaceChildren(el("p", { class: "mut" }, "Loading products…"));
    try {
      const params = {
        q: state.filters.text, category: state.filters.category, brand: state.filters.brand,
        town: state.filters.town, availability: state.filters.availability, unit: state.filters.unit,
        min_price: state.filters.min_price, max_price: state.filters.max_price, spec: state.filters.spec,
        sort: state.filters.sort, in_stock_only: state.filters.in_stock_only ? "true" : "",
      };
      const response = await api("/supply/products" + query(params), { auth: false });
      if (!response.ok) { resultsBox.replaceChildren(notice(errorText(response.data, "Search failed."), "bad")); return; }
      state.results = response.data.products;
      drawResults(resultsBox, response.data.products, `${response.data.count} product(s) found`);
    } catch (error) {
      resultsBox.replaceChildren(notice(error.message, "bad"));
    }
  };

  root.append(form, barHolder, resultsBox);
  document.addEventListener("supply:compare-changed", () => { barHolder.replaceChildren(compareBar()); }, { once: true });

  // Initial load with saved filters
  if (Object.keys(state.filters).length) {
    const params = {
      q: state.filters.text, category: state.filters.category, brand: state.filters.brand,
      town: state.filters.town, availability: state.filters.availability, unit: state.filters.unit,
      min_price: state.filters.min_price, max_price: state.filters.max_price, spec: state.filters.spec,
      sort: state.filters.sort, in_stock_only: state.filters.in_stock_only ? "true" : "",
    };
    const response = await api("/supply/products" + query(params), { auth: false });
    if (response.ok) drawResults(resultsBox, response.data.products, `${response.data.count} product(s) found`);
  } else {
    resultsBox.replaceChildren(el("p", { class: "mut" }, "Use the filters above, or type a plain-language request such as “Show me cement suppliers near Bulawayo”."));
  }
}

function field(label, input) {
  return el("label", { class: "filter-field" }, el("span", {}, label), input);
}

/** Explainable recommendation engine: shows the reasons and warnings for every recommended product. */
function recommendationPanel(categories) {
  const card = el("form", { class: "card form-grid" });
  card.append(el("h3", {}, "Get a product recommendation"),
    el("p", { class: "mut" }, "BEDROCK scores listed products on price, quality tier, availability, location, delivery information, intended application and price freshness. Reasons and warnings are shown for each result. Scores are a buying aid, not a quality guarantee."));
  const category = el("select", { "aria-label": "Recommended category" });
  category.append(el("option", { value: "" }, "Any category"));
  categories.forEach((c) => category.append(el("option", { value: c.slug }, `${c.group} — ${c.name}`)));
  const town = el("select", { "aria-label": "Delivery town" });
  town.append(el("option", { value: "" }, "No town preference"));
  TOWN_NAMES.forEach((t) => town.append(el("option", { value: t }, t)));
  const quality = el("select", { "aria-label": "Quality tier" });
  [["basic", "Economy / basic"], ["standard", "Standard"], ["premium", "Premium"]].forEach(([v, l]) => quality.append(el("option", { value: v }, l)));
  const application = el("input", { type: "text", placeholder: "Intended use e.g. roof sheeting, wall plaster, slab", "aria-label": "Intended application" });
  const unit = el("select", { "aria-label": "Unit" });
  [["", "Any unit"], ["bag", "bag"], ["brick", "brick"], ["block", "block"], ["sheet", "sheet"], ["tonne", "tonne"], ["m3", "m³"], ["m2", "m²"], ["m", "m"], ["litre", "litre"], ["roll", "roll"], ["unit", "unit"], ["set", "set"], ["pack", "pack"]]
    .forEach(([v, l]) => unit.append(el("option", { value: v }, l)));
  const delivery = el("input", { type: "checkbox" });
  const inStock = el("input", { type: "checkbox" });
  const results = el("div");
  card.append(
    field("Category", category), field("Town", town), field("Quality tier", quality), field("Unit", unit),
    field("Intended application", application),
    el("label", { class: "check" }, delivery, " Delivery required"),
    el("label", { class: "check" }, inStock, " In stock only"),
    el("div", { class: "filter-actions" }, el("button", { class: "btn primary", type: "submit" }, "Recommend products")),
    el("div", { style: { flexBasis: "100%" } }, results),
  );
  card.onsubmit = async (event) => {
    event.preventDefault();
    results.replaceChildren(el("p", { class: "mut" }, "Scoring products…"));
    try {
      const response = await api("/supply/recommendations" + query({
        category: category.value, town: town.value, quality: quality.value, application: application.value.trim(), unit: unit.value,
        delivery_required: delivery.checked ? "true" : "", in_stock_only: inStock.checked ? "true" : "", limit: 8,
      }), { auth: false });
      if (!response.ok) { results.replaceChildren(notice(errorText(response.data, "Could not get recommendations."), "bad")); return; }
      const data = response.data;
      results.replaceChildren(el("h4", {}, `Recommendations (${data.count})`), el("p", { class: "mut small" }, data.note));
      if (!data.count) { results.append(notice("No products match these requirements yet.", "warn")); return; }
      const list = el("div", { class: "pcard-list" });
      data.recommendations.forEach((item) => {
        const rec = item.recommendation;
        const box = el("div", { class: "card tight" });
        box.append(el("div", { class: "supplier-line" },
          el("strong", {}, `#${rec.rank} ${item.name}`),
          el("span", { class: "badge verified" }, `Score ${rec.score}/100`),
          el("span", { class: "badge " + (item.price === null ? "unverified" : "") }, item.price_display || "Price unavailable"),
        ));
        const meta = el("div", { class: "pmeta" },
          el("span", {}, [item.brand, item.category_name].filter(Boolean).join(" · ")),
          item.supplier ? el("span", {}, `Supplier: ${item.supplier.business_name} · ${item.supplier.town} · verification: ${item.supplier.verification_status}`) : null,
          el("span", {}, "Availability: " + availabilityLabel(item.availability)),
          el("span", {}, "Price date: " + dateText(item.last_updated)),
          el("span", {}, "Minimum order: " + (item.min_order_qty != null ? item.min_order_qty + " " + item.unit : "not stated")),
        );
        box.append(meta);
        if (rec.reasons.length) { const ul = el("ul", { class: "small" }); rec.reasons.forEach((r) => ul.append(el("li", {}, "+ " + r))); box.append(ul); }
        if (rec.warnings.length) { const ul = el("ul", { class: "small warnings" }); rec.warnings.forEach((w) => ul.append(el("li", {}, "! " + w))); box.append(ul); }
        box.append(el("div", { class: "pcard-actions" }, el("a", { class: "btn small ghost", href: "#product=" + item.id }, "View product")));
        list.append(box);
      });
      results.append(list);
    } catch (error) { results.replaceChildren(notice(error.message, "bad")); }
  };
  return card;
}

function drawResults(box, products, heading) {
  box.replaceChildren();
  box.append(el("h3", {}, heading));
  if (!products.length) {
    box.append(notice("No products match yet. Suppliers can register and add their catalogue in the Supplier portal. An administrator can load a clearly labelled demonstration catalogue with POST /supply/admin/seed-demo (DEMO DATA).", "warn"));
    return;
  }
  const grid = el("div", { class: "pgrid" });
  products.forEach((product) => grid.append(productCard(product)));
  box.append(grid);
}

export function showProduct(productId) {
  location.hash = "#product=" + productId;
  document.dispatchEvent(new CustomEvent("supply:tab", { detail: "marketplace" }));
}
