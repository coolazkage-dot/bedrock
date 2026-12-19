// The text panels: "what BEDROCK understood" chips, concept tabs, floor buttons and the
// details card (rooms, cost breakdown, budget advice, materials).
import { $ } from "../shared/dom.js";
import { formatUsd as fmt } from "../shared/format.js";
import { COST_FACTOR, EXTRA_COST, RATE_PER_M2 } from "./costing.js";

const esc = (value) => String(value).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");

export function renderChips(brief) {
  const chips = [
    brief.beds + " bedrooms",
    brief.baths + " bathrooms",
    brief.garage ? (brief.garage == 2 ? "double garage" : "single garage") : "no garage",
    brief.pool ? "pool" : "no pool",
    brief.solar ? "solar" : "",
    brief.closet ? "walk-in closet" : "",
    brief.entertain ? "outdoor entertainment" : "",
    brief.style ? brief.style + " style" : "",
    brief.roofPreference ? brief.roofPreference + " roof" : "",
    brief.wallsPreference ? brief.wallsPreference + " walls" : "",
    brief.accessibility && brief.accessibility.stepFreeAccess ? "step-free access" : "",
    brief.energy && brief.energy.backupPower ? "backup power" : "",
    brief.energy && brief.energy.rainwaterHarvesting ? "rainwater harvesting" : "",
    brief.loc,
    brief.budget ? "budget " + fmt(brief.budget) : "no budget given",
    brief.quality + " finish",
  ];
  $("#chips").innerHTML = chips
    .filter(Boolean)
    .map((text) => `<span class="chip">${esc(text)}</span>`)
    .join("");
  const notes = $("#briefnotes");
  if (notes) {
    const list = brief.assumptions || [];
    notes.innerHTML = list.length
      ? `<p class="note"><b>Assumptions (not stated in the brief):</b> ${list.map(esc).join("; ")}.</p>`
      : `<p class="note">All main values came from your brief. DEMO MODE: keyword matching only, not a language model.</p>`;
  }
}

/** One tab per concept. The figure shown on a tab is the subtotal, before contingency. */
export function renderConceptTabs(designs, costs, selected, onSelect) {
  $("#tabs").innerHTML = designs
    .map((design, i) => {
      const cost = costs[i];
      return `<button class="tab ${i == selected ? "on" : ""}" data-i="${i}"><b>${design.concept.id}. ${design.concept.name}</b><span>${design.concept.tag}</span><br><span>${Math.round(cost.area)} m² · ${fmt(cost.subtotal)}</span></button>`;
    })
    .join("");
  document.querySelectorAll(".tab").forEach((button) => (button.onclick = () => onSelect(+button.dataset.i)));
}

/** Ground/Upper floor buttons, only for two-storey concepts. */
export function renderFloorButtons(layout, selectedFloor, onSelect) {
  $("#fb").innerHTML =
    layout.floors > 1
      ? [0, 1]
          .map(
            (f) =>
              `<button data-f="${f}" class="${f == selectedFloor ? "on" : ""}">${f ? "Upper floor" : "Ground floor"}</button>`,
          )
          .join("")
      : "";
  document.querySelectorAll("[data-f]").forEach((button) => (button.onclick = () => onSelect(+button.dataset.f)));
}

/** Compare the estimate with the stated budget and suggest savings if it is over. */
function budgetAdvice(design, cost) {
  const budget = design.brief.budget;
  if (!budget) return "";

  if (cost.total > budget) {
    const savings = [];
    const { quality, pool, solar, garage, loc } = design.brief;
    if (quality != "basic")
      savings.push(["Switch to basic finishes", cost.base * (1 - RATE_PER_M2.basic / RATE_PER_M2[quality])]);
    if (pool) savings.push(["Remove the pool", EXTRA_COST.pool]);
    if (solar) savings.push(["Defer solar", EXTRA_COST.solar]);
    if (garage == 2) savings.push(["Use a single garage", 3.0 * 6.5 * RATE_PER_M2[quality] * COST_FACTOR[loc] * 0.9]);
    return (
      `<p class="note">This concept is estimated at ${fmt(cost.total)} including contingency, which is ${fmt(cost.total - budget)} over the ${fmt(budget)} budget.</p>` +
      `<ul>${savings.map(([what, saved]) => `<li>${what}: saves about ${fmt(saved)}</li>`).join("")}</ul>`
    );
  }
  return `<p>On this conceptual estimate the concept is ${fmt(budget - cost.subtotal - cost.contingency)} under the stated budget. That is not a guarantee: real costs depend on site, quotations and a professional Bill of Quantities.</p>`;
}

const listItems = (items) => items.map((text) => `<li>${text}</li>`).join("");
const tableRows = (rows) => rows.map(([name, value]) => `<tr><td>${name}</td><td>${value}</td></tr>`).join("");

export function renderInfoPanel(design, cost) {
  const { concept, brief } = design;
  const layout = cost.layout;

  const roomRows = layout.rooms
    .map(
      (r) =>
        `<tr><td>${r.name}${layout.floors > 1 ? " (" + (r.floor ? "upper" : "ground") + ")" : ""}</td><td>${r.w.toFixed(1)} × ${r.d.toFixed(1)} m</td></tr>`,
    )
    .join("");

  $("#info").innerHTML = `<h2>${concept.id}. ${concept.name}</h2><p class="note">Preliminary concept from rule-based templates (DEMO MODE). Not a construction drawing. Not structurally checked. No regulatory approval. A registered professional must review it before building.${design.customLayout ? " Custom room dimensions are active for this concept." : ""}</p><p>${concept.why}</p>
<div class="g2"><div><h3>Advantages</h3><ul>${listItems(concept.advantages)}</ul><h3>Trade-offs</h3><ul>${listItems(concept.tradeoffs)}</ul>
<h3>Rooms</h3><table>${roomRows}</table><p class="note">Indicative doors: ${layout.rooms.length} (one per room). Indicative windows: ${layout.rooms.length} (one per room, on the outer template wall). Door and window sizes are not engineered; the 2D plan shows their approximate positions.</p></div>
<div><h3>Conceptual cost estimate (sample data)</h3><table>${tableRows(cost.parts.map(([name, value]) => [name, fmt(value)]))}
${cost.extras ? `<tr><td>Extras (pool, solar, balcony)</td><td>${fmt(cost.extras)}</td></tr>` : ""}<tr><td>Contingency 10%</td><td>${fmt(cost.contingency)}</td></tr><tr><th>Total, ${Math.round(cost.area)} m² at ${RATE_PER_M2[brief.quality]} $/m²</th><th>${fmt(cost.total)}</th></tr></table>
${budgetAdvice(design, cost)}<h3>Indicative materials</h3><table>${tableRows(cost.materials)}</table>
<p class="note">Sample rates for demonstration only, not verified market prices. This is a conceptual estimate, not a professional Bill of Quantities.</p></div></div>`;
}
