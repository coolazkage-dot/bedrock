// The Architect studio: owns the render cycle and connects the buttons to the other modules.
//
//   brief text --parseBrief--> state.brief --> 3 designs --estimateCost--> panels + plan + 3D model
import { $, el } from "../shared/dom.js";
import { applyEditCommand } from "./edit-commands.js";
import { parseBrief } from "./brief-parser.js";
import { clarifyingQuestions } from "./clarifying-questions.js";
import { CONCEPTS } from "./concepts.js";
import { estimateCost } from "./costing.js";
import { drawTownMap, focusTownMarker, initLocationPanel, setTownSelect } from "./location-panel.js";
import { renderPlan } from "./plan-2d.js";
import { renderSiteGuidance } from "./site-guidance.js";
import { renderProductRecommendations } from "./materials-panel.js";
import { currentDesign, state } from "./state.js";
import { renderChips, renderConceptTabs, renderFloorButtons, renderInfoPanel } from "./summary-panel.js";
import { initDesignTools, renderDesignTools } from "./design-tools.js";
import { buildModel, initViewer, pointCamera } from "./viewer-3d.js";

const COMMERCIAL_WORDS = /shop|retail|office|restaurant|warehouse|commercial/;

// ---------------------------------------------------------------- render cycle
/** Redraw every panel from the current state. */
export function render() {
  renderChips(state.brief);
  const costs = state.designs.map(estimateCost);

  renderConceptTabs(state.designs, costs, state.current, (index) => {
    state.current = index;
    state.floor = 0;
    render();
  });

  const design = currentDesign();
  const cost = estimateCost(design);
  renderFloorButtons(cost.layout, state.floor, (floor) => {
    state.floor = floor;
    render();
  });

  buildModel(design, cost, state.cutaway);
  renderPlan(design, cost, state.floor);
  renderSiteGuidance(design, cost);
  renderInfoPanel(design, cost);
  renderProductRecommendations(design, cost);
  renderDesignTools(design, cost);
}

/** Three designs, one per concept, each with its own copy of the brief so edits stay separate. */
function generateDesigns() {
  const briefRoof = state.brief.roofStated && ["flat", "mono", "gable"].includes(state.brief.roofPreference) ? state.brief.roofPreference : null;
  state.designs = CONCEPTS.map((concept) => ({
    concept,
    brief: JSON.parse(JSON.stringify(state.brief)),
    roof: briefRoof || concept.roof,
    customLayout: null,
    customRoomEdits: false,
    savedId: null,
    savedName: "",
    revisions: [],
  }));
  state.current = 0;
  state.floor = 0;
  render();
}

// ---------------------------------------------------------------- 3D / 2D switching
/** Move the camera to a preset (front, rear, aerial, top, cut) and rebuild the model. */
function showView(name) {
  const design = currentDesign();
  const layout = design.customLayout || design.concept.layout(design.brief);
  state.cutaway = name == "cut";
  pointCamera(name, layout);
  buildModel(design, estimateCost(design), state.cutaway);
}

function setViewMode(mode) {
  state.viewMode = mode;
  const is3d = mode == "3d";
  $("#cv").style.display = is3d ? "block" : "none";
  $("#plan").style.display = is3d ? "none" : "block";
  $("#vb3").style.display = is3d ? "flex" : "none";
  $("#b3").className = is3d ? "on" : "";
  $("#b2").className = is3d ? "" : "on";
}

// ---------------------------------------------------------------- user actions
function selectTown(name) {
  state.pickedTown = name;
  state.brief.loc = name;
  state.designs.forEach((design) => (design.brief.loc = name));
  setTownSelect(name);
  drawTownMap();
  render();
  focusTownMarker(name);
}

/** "Generate three concepts" button. */
function onGenerate() {
  const briefText = $("#brief").value;
  const questions = $("#qs");
  questions.replaceChildren();

  if (COMMERCIAL_WORDS.test(briefText.toLowerCase())) {
    questions.append(
      el(
        "p",
        "Commercial and multi-use buildings are not supported in this prototype yet. It generates houses only. Please describe a house.",
        "note",
      ),
    );
    return;
  }

  state.brief = parseBrief(briefText);
  if (state.pickedTown) {
    state.brief.loc = state.pickedTown;
    state.brief.assumptions = (state.brief.assumptions || []).filter((a) => !a.startsWith("town:"));
  }
  setTownSelect(state.brief.loc);
  drawTownMap();
  generateDesigns();
  showView("front");

  clarifyingQuestions(briefText).forEach((text) => questions.append(el("p", text, "note")));
}

/** "Apply change" button. */
function onEdit() {
  $("#log").textContent = applyEditCommand($("#cmd").value);
  $("#cmd").value = "";
  render();
}

/** Called from the Land tab: design for a plot of this size in this town. */
export function usePlot(townName, areaM2) {
  selectTown(townName);
  state.plotArea = areaM2;
  $("#pw").value = "";
  $("#pl").value = "";
}

// ---------------------------------------------------------------- start-up
export function initArchitect() {
  state.brief = parseBrief($("#brief").value);
  initViewer();
  initDesignTools({
    onRender: render,
    onLocation(name) {
      if (!name) return;
      state.pickedTown = name;
      state.brief.loc = name;
      state.designs.forEach((item) => (item.brief.loc = name));
      setTownSelect(name);
      drawTownMap();
    },
  });
  initLocationPanel({ onTownSelected: selectTown, onSiteInputsChanged: render });

  $("#go").onclick = onGenerate;
  $("#apply").onclick = onEdit;
  $("#cmd").onkeydown = (e) => {
    if (e.key == "Enter") $("#apply").click();
  };
  $("#b3").onclick = () => setViewMode("3d");
  $("#b2").onclick = () => setViewMode("2d");
  document.querySelectorAll("[data-v]").forEach((button) => (button.onclick = () => showView(button.dataset.v)));

  generateDesigns();
  showView("front");
}
