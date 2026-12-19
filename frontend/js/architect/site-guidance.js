// "Site guidance": regional climate advice, sun orientation and a rough plot-fit check.
// General guidance only, not measured site data.
import { $ } from "../shared/dom.js";
import { findTown, TOWNS } from "../shared/towns.js";
import { footprintArea } from "./costing.js";
import { state } from "./state.js";

const REGION_ADVICE = {
  high: "Highveld region: warm summers and cool dry winters. The main rains usually fall from about November to March, so deep roof overhangs, gutters and drainage away from the walls matter.",
  dry: "Usually hotter and drier than the highveld. Prioritise shade, cross-ventilation and heavy walls that stay cool, and still plan for heavy summer downpours.",
  hot: "Hot, low-lying area. Shade, cross-ventilation and a ventilated roof matter most. Consider insulation under the roof sheeting.",
  east: "Eastern Highlands side, usually wetter and cooler. Plan for damp-proofing, good drainage and steeper roofs.",
};

// Keyed by the compass direction the front of the house faces ("" = not entered).
const ORIENTATION_ADVICE = {
  N: "Your front faces north, the sunny side in Zimbabwe. Front living areas get good winter sun. Keep overhangs deep to shade the summer sun.",
  S: "Your front faces south, so front rooms get little direct sun. Consider turning the house or putting main living windows on the garden side.",
  E: "Your front faces east: morning sun at the front, and hot afternoon sun at the back. Shade west-facing windows.",
  W: "Your front faces west, so strong afternoon sun hits the front. Use deep overhangs or screens on that glazing.",
  "": "Orientation not entered. Assumed: the front faces the street. Enter it above for sun advice.",
};

/** Does the house (plus pool, if any) fit the plot? Dimensions only: setbacks and slope are not checked. */
function plotFitAdvice(design, layout) {
  const plotW = +$("#pw").value;
  const plotL = +$("#pl").value;
  const footprintW = layout.width;
  const footprintD = layout.depth + (design.brief.pool ? 6 : 0);

  if (plotW > 0 && plotL > 0) {
    const fitsAsIs = footprintW <= plotW && footprintD <= plotL;
    const fitsTurned = footprintW <= plotL && footprintD <= plotW;
    return (
      "Footprint " +
      footprintW +
      " × " +
      footprintD.toFixed(1) +
      " m" +
      (design.brief.pool ? " including pool and deck" : "") +
      " on a " +
      plotW +
      " × " +
      plotL +
      " m plot: " +
      (fitsAsIs
        ? "fits on dimensions alone"
        : fitsTurned
          ? "fits only if turned 90°"
          : "does not fit on these dimensions. Try the Stacked House or remove the pool") +
      ". Council setbacks and slope are not checked."
    );
  }

  if (state.plotArea) {
    const groundFloor = footprintArea(layout);
    return (
      "Selected plot (demo listing): " +
      Math.round(state.plotArea) +
      " m². Ground-floor footprint is " +
      Math.round(groundFloor) +
      " m², about " +
      Math.round((groundFloor / state.plotArea) * 100) +
      "% of the plot" +
      (groundFloor > state.plotArea
        ? ", which does not fit. Try the Stacked House."
        : ". Plot shape, setbacks and slope are unknown, so this is only an area check.")
    );
  }

  return "No plot size entered, so fit on the plot is not checked.";
}

export function renderSiteGuidance(design, cost) {
  const town = findTown(state.brief.loc) || TOWNS[0];
  const advice = [
    REGION_ADVICE[town.region],
    ORIENTATION_ADVICE[$("#or").value],
    plotFitAdvice(design, cost.layout),
    "Assumed, not known: soil, slope, drainage and services. A site survey is needed before the design is final.",
  ];
  $("#site").innerHTML =
    "<h3>Site guidance for " +
    town.name +
    "</h3><ul>" +
    advice.map((text) => "<li>" + text + "</li>").join("") +
    '</ul><p class="note">General regional guidance, not measured site data. Location cost factors are sample values.</p>';
}
