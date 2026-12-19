// After generating, point out anything missing from the brief that limits the checks we can do.
import { $ } from "../shared/dom.js";
import { formatUsd as fmt } from "../shared/format.js";
import { TOWNS } from "../shared/towns.js";
import { estimateCost } from "./costing.js";
import { state } from "./state.js";

export function clarifyingQuestions(briefText) {
  const text = briefText.toLowerCase();
  const questions = [];

  if (!state.brief.budget) {
    questions.push(
      'What is your maximum budget in USD? Add it to the brief (for example "budget $90,000") and generate again. Until then no budget check is made.',
    );
  }
  if (!state.pickedTown && !TOWNS.some((town) => text.includes(town.name.toLowerCase()))) {
    questions.push("Which town will it be built in? Pick it on the map. Harare is assumed for now.");
  }
  if (!(+$("#pw").value > 0) && !state.plotArea) {
    questions.push(
      'Plot size is not known, so fit on the plot is not checked. Enter it under "Where will it be built?" if you have it.',
    );
  }
  if (/(three|3|four|4)[- ]stor/.test(text)) {
    questions.push("Only one or two storeys are supported here, so the concepts are at most two storeys.");
  }
  if (state.brief.budget) {
    const lowest = Math.min(...state.designs.map((design) => estimateCost(design).total));
    if (lowest > state.brief.budget) {
      questions.push(
        "Your budget of " +
          fmt(state.brief.budget) +
          " looks below the lowest estimate (" +
          fmt(lowest) +
          ") for these requirements. Consider fewer bedrooms, basic finishes or no pool, or raise the budget.",
      );
    }
  }
  return questions;
}
