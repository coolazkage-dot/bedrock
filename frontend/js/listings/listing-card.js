// Listing card for the Land Intelligence page. Text is inserted with textContent (no HTML injection).
import { el, money } from "../platform/core.js";

export function statusBadge(listing) {
  const status = listing.status || listing.verification_status || "unverified";
  if (status === "verified_within_scope") return el("span", { class: "badge verified" }, "Verified within stated scope");
  if (status === "rejected") return el("span", { class: "badge bad" }, "Rejected");
  if (status === "expired") return el("span", { class: "badge bad" }, "Expired or outdated");
  if (status === "unverified") return el("span", { class: "badge unverified" }, "Unverified");
  return el("span", { class: "badge warn" }, listing.verification_label || status.replace(/_/g, " "));
}

function osmLink(listing) {
  return `https://www.openstreetmap.org/?mlat=${listing.lat}&mlon=${listing.lng}#map=16/${listing.lat}/${listing.lng}`;
}

const INFRA = { available: "available", nearby: "nearby", not_available: "not available", unknown: "unknown", not_applicable: "not applicable" };

/** @param onSelect called when the card (not one of its buttons or links) is clicked */
export function buildListingCard(listing, onSelect, { onUsePlot } = {}) {
  const card = el("article", { class: "land-card", id: "c" + listing.id, tabindex: "0", role: "button", "aria-label": "View listing: " + listing.title });
  const tags = el("div", { class: "chip-row" });
  tags.append(el("span", { class: "badge" }, listing.kind === "house" ? "House" : "Land"));
  if (listing.category) tags.append(el("span", { class: "badge" }, listing.category));
  if (listing.is_demo) tags.append(el("span", { class: "badge demo" }, "DEMO DATA"));
  tags.append(statusBadge(listing));
  card.append(tags);
  card.append(el("h3", {}, listing.title));
  const place = [listing.town, listing.province, listing.neighbourhood].filter(Boolean).join(", ");
  card.append(el("div", { class: "facts" },
    `${money(listing.price_usd, listing.currency || "USD")} · ${Math.round(listing.size_m2).toLocaleString("en-US")} m²` +
    (listing.bedrooms != null ? ` · ${listing.bedrooms} bed` : "") + ` · ${place}`));
  if (listing.price_per_m2 != null) card.append(el("div", { class: "facts small" }, `Asking price per m²: ${money(listing.price_per_m2, listing.currency || "USD")}`));
  const infra = [
    listing.road_access && listing.road_access !== "unknown" ? `Road: ${listing.road_access}` : null,
    listing.water && listing.water !== "unknown" ? `Water: ${INFRA[listing.water] || listing.water}` : null,
    listing.electricity && listing.electricity !== "unknown" ? `Electricity: ${INFRA[listing.electricity] || listing.electricity}` : null,
  ].filter(Boolean);
  if (infra.length) card.append(el("div", { class: "facts small" }, infra.join(" · ")));
  if (listing.verified_within_scope && listing.verified_scope) {
    card.append(el("div", { class: "facts small" }, "Verified scope: " + listing.verified_scope));
  }
  const actions = el("div", { class: "actions" });
  actions.append(
    el("button", { class: "btn small primary", type: "button", onclick: (event) => { event.stopPropagation(); onSelect(listing); } }, "View details"),
    el("a", { class: "btn small ghost", href: osmLink(listing), target: "_blank", rel: "noopener", onclick: (event) => event.stopPropagation() }, "Open map"),
  );
  if (onUsePlot && listing.kind === "land") {
    actions.append(el("button", { class: "btn small ghost", type: "button", onclick: (event) => { event.stopPropagation(); onUsePlot(listing); } }, "Use this plot in Architect"));
  }
  card.append(actions);
  card.onclick = () => onSelect(listing);
  card.onkeydown = (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onSelect(listing); } };
  return card;
}
