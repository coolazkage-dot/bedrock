// Entry point for the Land tab.
import { $ } from "../shared/dom.js";
import { TOWN_NAMES } from "../shared/towns.js";
import { renderChecklist } from "./checklist.js";
import { buildDemoListings } from "./demo-listings.js";
import { initLandView, renderLand } from "./land-view.js";
import { initSellerForm } from "./seller-form.js";
import { LAND_TYPES, landState } from "./store.js";

const options = (names) => names.map((name) => "<option>" + name + "</option>").join("");

/**
 * @param {{onUsePlot:(listing:object)=>void}} handlers
 *   onUsePlot is called when the user sends a plot to the Architect studio.
 */
export function initLand({ onUsePlot }) {
  landState.listings = buildDemoListings();
  initLandView({ onUsePlot });

  $("#lt").innerHTML = '<option value="">Any town</option>' + options(TOWN_NAMES);
  $("#sf-t").innerHTML = options(TOWN_NAMES);
  $("#sf-c").innerHTML = options(LAND_TYPES);

  ["#lk", "#ls", "#lt", "#lp", "#lz"].forEach((selector) => ($(selector).onchange = renderLand));
  $("#lmap").onclick = (e) => {
    const marker = e.target.closest(".pt");
    if (!marker) return;
    const card = document.getElementById("L" + marker.dataset.l);
    if (card) card.scrollIntoView({ block: "center" });
  };

  initSellerForm(renderLand);
  renderChecklist();
  renderLand();
}
