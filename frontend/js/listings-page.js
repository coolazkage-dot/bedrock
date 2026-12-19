// BEDROCK Land Intelligence page: OpenStreetMap + Leaflet, filters, listing detail,
// verification workflow display, documents, agent listing form and "Use this plot in Architect".
import { $, el, api, errorText, isSignedIn, toast, money, dateText, notice, renderAccountLinks } from "./platform/core.js";
import { buildListingCard, statusBadge } from "./listings/listing-card.js";
import { createMap, focusMarker, isMapReady, showMarkers, invalidate } from "./listings/map-view.js";

let meta = { provinces: [], towns_by_province: {}, categories: [], road_access: [], infrastructure_status: [], note: "" };
const townMeta = {}; // town -> { town, province, lat, lng }
let items = [];
let allItems = []; // unfiltered-by-keyword set for the local keyword filter
let selectedId = null;

const INFRA_LABEL = { available: "Available", nearby: "Nearby", not_available: "Not available", unknown: "Unknown", not_applicable: "Not applicable" };
const DOC_KINDS = [
  ["title_deed", "Title deed"], ["survey_diagram", "Survey diagram"], ["zoning_certificate", "Zoning certificate"],
  ["rates_clearance", "Rates clearance"], ["agent_mandate", "Agent mandate"], ["other", "Other"],
];

function safeUrl(url) {
  return typeof url === "string" && /^https?:\/\//i.test(url) ? url : null;
}

function safeImage(url) {
  return typeof url === "string" && (/^https?:\/\//i.test(url) || /^data:image\/(png|jpeg|webp);/i.test(url)) ? url : null;
}

function options(selectNode, pairs) {
  selectNode.replaceChildren();
  pairs.forEach(([value, label]) => {
    const option = el("option", { value }, label);
    selectNode.append(option);
  });
}

function fillMetaSelects() {
  const provinces = meta.provinces || [];
  options($("#f-province"), [["", "Any province"], ...provinces.map((p) => [p, p])]);
  options($("#f-category"), [["", "Any category"], ...meta.categories.map((c) => [c.value, c.label])]);
  options($("#f-road"), [["", "Any"], ...meta.road_access.map((r) => [r, r])]);
  const infraPairs = [["", "Any"], ...meta.infrastructure_status.map((s) => [s, INFRA_LABEL[s] || s.replace(/_/g, " ")])];
  options($("#f-water"), infraPairs);
  options($("#f-elec"), infraPairs);
  options($("#a-category"), meta.categories.map((c) => [c.value, c.label]));
  options($("#a-road"), meta.road_access.map((r) => [r, r]));
  options($("#a-water"), meta.infrastructure_status.map((s) => [s, INFRA_LABEL[s] || s]));
  options($("#a-elec"), meta.infrastructure_status.map((s) => [s, INFRA_LABEL[s] || s]));
  options($("#a-sewer"), meta.infrastructure_status.map((s) => [s, INFRA_LABEL[s] || s]));
  fillTownSelect($("#f-town"), "Any town", "");
  fillTownSelect($("#a-town"), null, "Harare");
  fillTownSelect($("#s-town"), null, "Harare");
  $("#land-note").textContent = meta.note;
  const h = $("#a-town").value;
  if (townMeta[h]) { $("#a-lat").value = townMeta[h].lat; $("#a-lng").value = townMeta[h].lng; }
}

function fillTownSelect(selectNode, anyLabel, current) {
  const province = selectNode.id === "f-town" ? $("#f-province").value : "";
  const towns = [];
  Object.entries(meta.towns_by_province || {}).forEach(([prov, list]) => {
    if (province && prov !== province) return;
    list.forEach((t) => towns.push(t));
  });
  const pairs = anyLabel ? [["", anyLabel]] : [];
  towns.forEach((t) => pairs.push([t.town, `${t.town} (${t.province})`]));
  options(selectNode, pairs);
  if (current) selectNode.value = current;
}

function filtersQuery() {
  const params = new URLSearchParams();
  const map = { kind: "#f-kind", province: "#f-province", town: "#f-town", category: "#f-category", neighbourhood: "#f-neigh",
    min_price: "#f-minp", max_price: "#f-maxp", min_size: "#f-mins", max_size: "#f-maxs", road_access: "#f-road", water: "#f-water", electricity: "#f-elec" };
  Object.entries(map).forEach(([key, sel]) => { const v = $(sel).value.trim(); if (v) params.set(key, v); });
  if ($("#f-verified").checked) params.set("verified_only", "true");
  return params;
}

function applyKeyword(list) {
  const q = $("#f-q").value.trim().toLowerCase();
  if (!q) return list;
  return list.filter((l) => `${l.title} ${l.description || ""} ${l.town} ${l.neighbourhood || ""} ${l.address || ""}`.toLowerCase().includes(q));
}

function popupContent(listing) {
  const box = el("div", { class: "pop" });
  box.append(el("h4", {}, listing.title), el("div", {}, `${money(listing.price_usd, listing.currency || "USD")} · ${Math.round(listing.size_m2)} m² · ${listing.town}`));
  if (listing.is_demo) box.append(el("div", { class: "mut" }, "DEMO DATA"));
  box.append(el("div", { class: "mut" }, listing.verification_label || listing.status));
  box.append(el("button", { class: "btn small primary", type: "button", onclick: () => openListing(listing.id) }, "View details"));
  return box;
}

function drawResults() {
  items = applyKeyword(allItems);
  const list = $("#list");
  const cards = items.map((l) => buildListingCard(l, (listing) => focusListing(listing), { onUsePlot: usePlot }));
  if (!cards.length) {
    list.replaceChildren(notice(allItems.length ? "No listings match the keyword." : "No listings match these filters. Remove a filter or search a wider area. Only verified listings and labelled demo records appear in public search.", "warn"));
  } else {
    list.replaceChildren(...cards);
  }
  $("#list-note").textContent = items.length
    ? `${items.length} listing(s). Asking prices are not checked by BEDROCK unless the listing shows a verified scope. DEMO DATA rows are samples, not real property.`
    : "";
  showMarkers(items, (listing) => focusListing(listing), (listing) => popupContent(listing));
  if (selectedId) $("#c" + selectedId)?.classList.add("sel");
}

function focusListing(listing) {
  selectedId = listing.id;
  document.querySelectorAll(".land-card").forEach((c) => c.classList.remove("sel"));
  $("#c" + listing.id)?.classList.add("sel");
  if (isMapReady()) focusMarker(listing, popupContent(listing));
}

async function search(event) {
  if (event) event.preventDefault();
  $("#status").textContent = "Searching…";
  try {
    const r = await api("/listings?" + filtersQuery(), { auth: false });
    if (!r.ok) { $("#status").textContent = errorText(r.data, "Could not search listings."); return; }
    allItems = r.data;
    $("#status").textContent = `${allItems.length} result(s) from BEDROCK.`;
    drawResults();
  } catch (error) {
    $("#status").textContent = error.message;
    $("#list").replaceChildren(notice(error.message, "bad"));
  }
}

// ---------------------------------------------------------------- listing detail
function usePlot(listing) {
  sessionStorage.setItem("bedrock.plot", JSON.stringify({ id: listing.id, town: listing.town, size_m2: listing.size_m2, title: listing.title }));
  location.href = "index.html";
}

function verificationBlock(d) {
  const v = d.verification || { status: d.status, label: d.verification_label, note_text: meta.note, timeline: [] };
  const box = el("div", { class: "structured-box" });
  box.append(el("h4", {}, "Verification record"), el("div", {}, statusBadge(d)));
  if (v.verified_within_scope) {
    const dl = el("dl", { class: "kv" });
    dl.append(el("dt", {}, "What was checked"), el("dd", {}, v.what_checked || "not recorded"));
    dl.append(el("dt", {}, "Stated scope"), el("dd", {}, v.scope || v.what_checked || "not recorded"));
    dl.append(el("dt", {}, "Evidence"), el("dd", {}, v.evidence || "not recorded"));
    dl.append(el("dt", {}, "Checked by"), el("dd", {}, v.checked_by || "administrator"));
    dl.append(el("dt", {}, "Checked at"), el("dd", {}, dateText(v.checked_at)));
    box.append(dl);
  } else {
    box.append(el("p", { class: "mut small" }, `Current status: ${v.label || v.status}. This listing is not presented as verified. A document upload alone does not verify a listing.`));
    if (v.what_checked) box.append(el("p", { class: "mut small" }, `Last recorded step: ${v.what_checked}${v.scope ? " — " + v.scope : ""}${v.evidence ? " — evidence: " + v.evidence : ""}`));
  }
  if (v.note) box.append(el("p", { class: "mut small" }, "Note: " + v.note));
  if (v.timeline && v.timeline.length) {
    const details = el("details");
    details.append(el("summary", {}, `Verification history (${v.timeline.length} step(s))`));
    const ul = el("ul", { class: "small" });
    v.timeline.slice().reverse().forEach((e) => {
      ul.append(el("li", {}, `${e.status_label || e.status} — ${dateText(e.checked_at)} — by ${e.checked_by_name || "unknown"} — checked: ${e.what_checked || "not stated"}${e.scope ? " — scope: " + e.scope : ""}${e.evidence ? " — evidence: " + e.evidence : ""}${e.note ? " — note: " + e.note : ""}`));
    });
    details.append(ul);
    box.append(details);
  }
  box.append(el("p", { class: "mut small" }, v.note_text || meta.note));
  return box;
}

function detailActions(d, reload) {
  const wrap = el("div");
  const actions = el("div", { class: "actions" });
  if (d.kind === "land") actions.append(el("button", { class: "btn primary", type: "button", onclick: () => usePlot(d) }, "Use this plot in Architect"));
  actions.append(el("a", { class: "btn ghost", href: `https://www.openstreetmap.org/?mlat=${d.lat}&mlon=${d.lng}#map=16/${d.lat}/${d.lng}`, target: "_blank", rel: "noopener" }, "Open in OpenStreetMap"));
  wrap.append(actions);

  if (!isSignedIn()) {
    wrap.append(el("p", { class: "mut small" }, "Listing owners (estate agents or administrators) can sign in to submit a listing for verification and attach documents."));
    return wrap;
  }
  const ownerBox = el("div", { class: "card tight" });
  ownerBox.append(el("h4", {}, "Owner actions: verification workflow"));
  const ownerMsg = el("div", { class: "mut small", role: "status" });
  ownerBox.append(el("p", { class: "mut small" }, "Submitting or uploading a document does not verify the listing. An administrator must record what was checked and the evidence before the status becomes verified within stated scope."));
  const submitBtn = el("button", { class: "btn small ghost", type: "button", onclick: async () => {
    ownerMsg.textContent = "Submitting…";
    const r = await api(`/land/listings/${d.id}/submit`, { method: "POST" });
    if (!r.ok) { ownerMsg.textContent = errorText(r.data, "Only the listing owner or an administrator can submit this listing."); return; }
    toast("Listing submitted for verification.");
    reload();
  } }, "Submit listing for verification");
  const docForm = el("div", { class: "form-grid", style: { marginTop: "8px" } });
  const title = el("input", { placeholder: "Document title e.g. Survey diagram", maxlength: "140" });
  const kind = el("select", { "aria-label": "Document kind" });
  DOC_KINDS.forEach(([v, l]) => kind.append(el("option", { value: v }, l)));
  const url = el("input", { type: "url", placeholder: "https:// link to the document (optional)", maxlength: "500" });
  const note = el("input", { placeholder: "Note (e.g. reference number)", maxlength: "300" });
  docForm.append(
    el("label", { class: "field" }, el("span", {}, "Document title"), title),
    el("label", { class: "field" }, el("span", {}, "Kind"), kind),
    el("label", { class: "field" }, el("span", {}, "Document link"), url),
    el("label", { class: "field" }, el("span", {}, "Note"), note),
  );
  ownerBox.append(ownerMsg, submitBtn, docForm, el("div", { class: "actions" }, el("button", { class: "btn small ghost", type: "button", onclick: async () => {
    if (title.value.trim().length < 2) { ownerMsg.textContent = "Give the document a title."; return; }
    const r = await api(`/land/listings/${d.id}/documents`, { method: "POST", body: { title: title.value.trim(), kind: kind.value, url: url.value.trim(), note: note.value.trim() } });
    if (!r.ok) { ownerMsg.textContent = errorText(r.data, "Could not attach the document. Only the listing owner or an administrator can add documents."); return; }
    toast("Document attached. Status changed to documents received only — not verified.");
    reload();
  } }, "Attach document")));
  wrap.append(ownerBox);
  return wrap;
}

async function openListing(id) {
  const holder = $("#detail");
  holder.replaceChildren(el("div", { class: "card" }, el("p", { class: "mut" }, "Loading listing…")));
  try {
    const r = await api("/listings/" + id, { auth: isSignedIn() });
    if (!r.ok) { holder.replaceChildren(el("div", { class: "card" }, notice(r.status === 404 ? "Listing not found or not yet verified. Unverified listings are visible only to their owner and administrators." : errorText(r.data, "Could not load the listing."), "bad"))); return; }
    const d = r.data;
    selectedId = d.id;
    const card = el("article", { class: "card" });
    card.append(el("div", { class: "actions", style: { marginTop: "0" } },
      el("a", { class: "btn small ghost", href: "#list" }, "← Back to results"),
      statusBadge(d),
      el("span", { class: "badge" }, d.kind === "house" ? "House" : "Land"),
      el("span", { class: "badge" }, d.category),
      d.is_demo ? el("span", { class: "badge demo" }, "DEMO DATA") : null,
    ));
    card.append(el("h2", {}, d.title));
    card.append(el("div", { class: "big" }, d.price_usd === null ? "Price unavailable / on application" : money(d.price_usd, d.currency || "USD")));
    if (d.price_per_m2 != null) card.append(el("div", { class: "mut" }, `${money(d.price_per_m2, d.currency || "USD")} per m²`));

    const location = [
      d.address, d.neighbourhood, d.town, d.province, d.country || "Zimbabwe",
    ].filter(Boolean).join(", ");
    const dl = el("dl", { class: "kv" });
    dl.append(el("dt", {}, "Location"), el("dd", {}, location || "not given"));
    dl.append(el("dt", {}, "Coordinates"), el("dd", {}, `${d.lat}, ${d.lng} (given by the seller or agent)`));
    dl.append(el("dt", {}, "Size"), el("dd", {}, `${Number(d.size_m2).toLocaleString("en-US")} m²`));
    if (d.kind === "house") dl.append(el("dt", {}, "Bedrooms"), el("dd", {}, d.bedrooms != null ? String(d.bedrooms) : "not stated"));
    dl.append(el("dt", {}, "Road access"), el("dd", {}, d.road_access ? `${d.road_access}${d.road_notes ? " — " + d.road_notes : ""}` : "not stated"));
    dl.append(el("dt", {}, "Water"), el("dd", {}, d.water ? `${INFRA_LABEL[d.water] || d.water}${d.water_notes ? " — " + d.water_notes : ""}` : "not stated"));
    dl.append(el("dt", {}, "Electricity"), el("dd", {}, d.electricity ? `${INFRA_LABEL[d.electricity] || d.electricity}${d.electricity_notes ? " — " + d.electricity_notes : ""}` : "not stated"));
    dl.append(el("dt", {}, "Sewer / drainage"), el("dd", {}, d.sewer ? `${INFRA_LABEL[d.sewer] || d.sewer}${d.drainage_notes ? " — " + d.drainage_notes : ""}` : "not stated"));
    dl.append(el("dt", {}, "Zoning"), el("dd", {}, d.zoning ? `${d.zoning}${d.zoning_source ? " (source: " + d.zoning_source + ")" : " (source not stated)"}` : "not stated"));
    if (d.environmental_notes) dl.append(el("dt", {}, "Drainage / environment"), el("dd", {}, d.environmental_notes));
    if (d.nearby_infrastructure && d.nearby_infrastructure.length) {
      dl.append(el("dt", {}, "Nearby infrastructure"), el("dd", {}, d.nearby_infrastructure.map((x) => typeof x === "string" ? x : JSON.stringify(x)).join("; ")));
    }
    dl.append(el("dt", {}, "Seller / agent"), el("dd", {}, `${d.seller_name || "not stated"}${d.seller_type ? " (" + d.seller_type + ")" : ""}`));
    dl.append(el("dt", {}, "Contact"), el("dd", {}, d.contact || "not given"));
    card.append(dl);
    if (d.description) { card.append(el("h3", {}, "Description")); card.append(el("p", {}, d.description)); }

    if (d.photos && d.photos.length) {
      const urls = d.photos.map((p) => typeof p === "string" ? p : (p && p.url)).map(safeImage).filter(Boolean);
      if (urls.length) {
        const gallery = el("div", { class: "chip-row" });
        urls.slice(0, 8).forEach((src) => gallery.append(el("img", { src, alt: "Listing photo for " + d.title, style: { maxWidth: "220px", width: "100%", borderRadius: "8px", border: "1px solid var(--ln)" } })));
        card.append(el("h3", {}, "Photographs (supplied by seller)"), gallery);
      }
    }

    card.append(el("h3", {}, "Verification"));
    card.append(verificationBlock(d));

    card.append(el("h3", {}, "Documents"));
    const docs = d.documents || [];
    if (!docs.length) card.append(el("p", { class: "mut" }, "No public documents are attached. Having a document does not by itself make a listing verified."));
    docs.forEach((doc) => {
      const link = safeUrl(doc.url);
      const row = el("div", { class: "structured-box" },
        el("strong", {}, doc.title), ` — ${String(doc.kind).replace(/_/g, " ")}`,
        el("div", { class: "mut small" }, doc.note || ""),
        el("div", { class: "mut small" }, "Uploaded " + dateText(doc.uploaded_at)),
      );
      if (link) row.append(el("a", { href: link, target: "_blank", rel: "noopener" }, "Open document link"));
      card.append(row);
    });

    card.append(detailActions(d, () => openListing(d.id)));
    holder.replaceChildren(card);
    holder.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    holder.replaceChildren(el("div", { class: "card" }, notice(error.message, "bad")));
  }
}

// ---------------------------------------------------------------- agent and legacy forms
function agentBody() {
  const body = {
    title: $("#a-title").value.trim(), kind: $("#a-kind").value, category: $("#a-category").value,
    town: $("#a-town").value, neighbourhood: $("#a-neigh").value.trim(), address: $("#a-addr").value.trim(),
    lat: Number($("#a-lat").value), lng: Number($("#a-lng").value),
    price_usd: Number($("#a-price").value), currency: $("#a-currency").value,
    size_m2: Number($("#a-size").value), description: $("#a-desc").value.trim(),
    contact: $("#a-contact").value.trim(), seller_name: $("#a-seller").value.trim() || null,
    seller_type: $("#a-sellertype").value, road_access: $("#a-road").value, water: $("#a-water").value,
    electricity: $("#a-elec").value, sewer: $("#a-sewer").value,
    zoning: $("#a-zoning").value.trim() || null, zoning_source: $("#a-zsrc").value.trim() || null,
    environmental_notes: $("#a-env").value.trim() || null,
  };
  if ($("#a-beds").value !== "") body.bedrooms = Number($("#a-beds").value);
  return body;
}

async function createAgentListing(event) {
  event.preventDefault();
  const msg = $("#a-msg");
  if (!isSignedIn()) { msg.replaceChildren("Sign in with an agent account to create a listing. ", el("a", { href: "login.html?next=listings.html" }, "Log in")); return; }
  msg.textContent = "Creating…";
  try {
    const r = await api("/listings", { method: "POST", body: agentBody() });
    if (!r.ok) { msg.textContent = errorText(r.data, "Could not create the listing. An estate agent or administrator role is needed.") + " "; return; }
    msg.textContent = `Listing #${r.data.id} created with status: ${r.data.verification_label || r.data.status}. It is not public until verified.`;
    toast("Listing created (submitted, not verified).");
    openListing(r.data.id);
  } catch (error) { msg.textContent = error.message; }
}

async function createLegacyListing(event) {
  event.preventDefault();
  const msg = $("#s-msg");
  if (!isSignedIn()) { msg.replaceChildren("Sign in to submit a listing. ", el("a", { href: "login.html?next=listings.html" }, "Log in")); return; }
  const town = $("#s-town").value;
  const point = townMeta[town];
  if (!point) { msg.textContent = "Choose a town."; return; }
  const body = {
    title: $("#s-title").value.trim(), kind: $("#s-kind").value, town,
    address: "", lat: point.lat, lng: point.lng, price_usd: Number($("#s-price").value), currency: "USD",
    size_m2: Number($("#s-size").value), description: $("#s-desc").value.trim(), contact: $("#s-contact").value.trim(),
    category: $("#s-kind").value === "house" ? "residential" : "residential",
  };
  msg.textContent = "Submitting…";
  try {
    const r = await api("/listings", { method: "POST", body });
    if (!r.ok) { msg.textContent = errorText(r.data, "Could not submit the listing."); return; }
    msg.textContent = `Listing #${r.data.id} submitted. Status: ${r.data.verification_label || r.data.status}. It stays hidden until an administrator verifies it.`;
    $("#seller-form").reset();
    openListing(r.data.id);
  } catch (error) { msg.textContent = error.message; }
}

async function init() {
  renderAccountLinks($("#account"));
  try {
    const r = await api("/land/meta", { auth: false });
    if (r.ok) meta = r.data;
  } catch { /* fall back to empty lists */ }
  Object.values(meta.towns_by_province || {}).forEach((list) => list.forEach((t) => { townMeta[t.town] = t; }));
  fillMetaSelects();

  const mapBox = $("#map");
  if (!createMap(mapBox)) {
    mapBox.replaceChildren(el("div", { class: "map-fallback" }, "The OpenStreetMap library did not load (check your internet connection). The listing list, detail view and OpenStreetMap links still work."));
  }
  $("#filters").addEventListener("submit", search);
  $("#f-clear").addEventListener("click", () => { $("#filters").reset(); fillTownSelect($("#f-town"), "Any town", ""); search(); });
  $("#f-province").addEventListener("change", () => { fillTownSelect($("#f-town"), "Any town", ""); $("#f-town").value = ""; });
  $("#f-q").addEventListener("input", drawResults);
  $("#a-town").addEventListener("change", () => { const p = townMeta[$("#a-town").value]; if (p) { $("#a-lat").value = p.lat; $("#a-lng").value = p.lng; } });
  $("#agent-form").addEventListener("submit", createAgentListing);
  $("#seller-form").addEventListener("submit", createLegacyListing);
  window.addEventListener("resize", invalidate);

  await search();
  const open = new URLSearchParams(location.search).get("open");
  if (open) openListing(Number(open));
}

init();
