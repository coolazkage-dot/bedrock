// The Land tab: filters, SVG map, listing cards and the compare table.
// Every record is DEMO DATA or typed in this session. Nothing here is verified.
import { $, el, esc } from "../shared/dom.js";
import { formatUsd as fmt } from "../shared/format.js";
import { TOWNS } from "../shared/towns.js";
import { MAP_FRAME, MAP_HEIGHT, MAP_WIDTH, mapX, mapY } from "../shared/zimbabwe-map.js";
import { landState } from "./store.js";

const MAX_COMPARE = 3;
let onUsePlot = () => {}; // set by initLandView: the Land tab does not know about the Architect

const UNVERIFIED_NOTE =
  "Title deed: not checked. Zoning, road, water, power, sewer: unknown. Verification: identity no, seller/agent no, ownership documents no, independent ownership check no, location check no, details confirmed no.";

export function initLandView(handlers) {
  onUsePlot = handlers.onUsePlot;
}

// ---------------------------------------------------------------- filters
function matchingListings() {
  const type = $("#lk").value;
  const serviced = $("#ls").value;
  const town = $("#lt").value;
  const maxPrice = +$("#lp").value;
  const minSize = +$("#lz").value;
  return landState.listings.filter(
    (l) =>
      (!type || l.cat == type) &&
      (serviced === "" || l.svc == (serviced == "1")) &&
      (!town || l.town == town) &&
      (!maxPrice || l.price <= maxPrice) &&
      (!minSize || l.size >= minSize),
  );
}

// ---------------------------------------------------------------- one listing card
function listingCard(listing) {
  const { saved, compare } = landState;
  const card = el("div", null, "c");
  card.id = "L" + listing.id;

  const tags = el("div");
  tags.append(
    el("span", listing.cat, "tag"),
    listing.demo
      ? el("span", "DEMO DATA", "tag dm")
      : el("span", "User-submitted, unverified, this session only", "tag us"),
  );
  card.append(
    tags,
    el("b", listing.title),
    el(
      "div",
      fmt(listing.price) +
        " · " +
        Math.round(listing.size).toLocaleString("en-US") +
        " m² · " +
        (listing.svc ? "serviced" : "unserviced") +
        " · " +
        listing.town,
    ),
    el("div", fmt(listing.price / listing.size) + " per m². Location approximate (town area).", "note"),
    el("div", UNVERIFIED_NOTE, "note"),
  );
  if (!listing.demo) card.append(el("div", "Contact: " + listing.contact, "note"));

  const buttons = el("div", null, "row");
  const message = el("div", null, "note");
  const addButton = (label, onClick) => {
    const button = el("button", label);
    button.onclick = onClick;
    buttons.append(button);
  };

  addButton(saved.has(listing.id) ? "Saved ♥" : "Save ♡", () => {
    saved.has(listing.id) ? saved.delete(listing.id) : saved.add(listing.id);
    renderLand();
  });
  addButton(compare.includes(listing.id) ? "Remove from compare" : "Compare", () => {
    const current = landState.compare;
    landState.compare = current.includes(listing.id)
      ? current.filter((id) => id != listing.id)
      : current.length < MAX_COMPARE
        ? [...current, listing.id]
        : current;
    renderLand();
  });
  addButton("Request information", () => {
    message.textContent = "Demo only: no message was sent. On a real listing this would go to the seller or agent.";
  });
  addButton("Arrange viewing", () => {
    message.textContent = "Demo only: viewings are not built yet.";
  });
  addButton("Use this plot in Architect", () => onUsePlot(listing));

  card.append(buttons, message);
  return card;
}

// ---------------------------------------------------------------- map and compare table
function mapSvg(listings) {
  let svg = `<svg viewBox="0 0 ${MAP_WIDTH} ${MAP_HEIGHT}" role="group" aria-label="Map of listings">` + MAP_FRAME;
  TOWNS.forEach((town) => {
    svg += `<text x="${mapX(town.lon) + 6}" y="${mapY(town.lat) - 6}" font-size="8" fill="var(--mut)">${town.name}</text>`;
  });
  listings.forEach((l) => {
    const x = mapX(l.lon);
    const y = mapY(l.lat);
    svg +=
      `<g class="pt" tabindex="0" role="button" aria-label="${esc(l.title)}" data-l="${esc(l.id)}">` +
      `<circle cx="${x}" cy="${y}" r="12" fill="transparent"/>` +
      `<circle cx="${x}" cy="${y}" r="4.5" fill="${l.demo ? "#E8751A" : "#0B7F7A"}" stroke="#fff"/></g>`;
  });
  return svg;
}

const COMPARE_ROWS = [
  ["Price", (l) => fmt(l.price)],
  ["Size", (l) => Math.round(l.size) + " m²"],
  ["Per m²", (l) => fmt(l.price / l.size)],
  ["Type", (l) => l.cat],
  ["Serviced", (l) => (l.svc ? "yes" : "no")],
];

function compareTable(listings) {
  if (listings.length < 2) return '<b>Compare</b><p class="note">Choose Compare on two or three listings.</p>';
  const header = listings.map((l) => "<th>" + (l.demo ? "Demo " : "") + l.town + "</th>").join("");
  const rows = COMPARE_ROWS.map(
    ([label, value]) =>
      "<tr><td>" + label + "</td>" + listings.map((l) => "<td>" + value(l) + "</td>").join("") + "</tr>",
  ).join("");
  return "<b>Compare</b><table><tr><th></th>" + header + "</tr>" + rows + "</table>";
}

// ---------------------------------------------------------------- redraw
export function renderLand() {
  const listings = matchingListings();

  $("#lmap").innerHTML =
    mapSvg(listings) +
    '</svg><p class="note">' +
    listings.length +
    " listing(s). Orange dots are demo data, teal dots were typed in this session. Positions are approximate.</p>";

  $("#ll").replaceChildren(
    ...(listings.length ? listings.map(listingCard) : [el("p", "No land matches these filters.", "note")]),
  );

  const picked = landState.compare.map((id) => landState.listings.find((l) => l.id == id)).filter(Boolean);
  $("#lcmp").innerHTML = compareTable(picked);
}
