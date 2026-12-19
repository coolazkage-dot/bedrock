// The Architect / Land switch in the page header.
import { $ } from "./shared/dom.js";

/** @param {'architect'|'land'} name */
export function showTab(name) {
  const isLand = name == "land";
  $(".wrap").style.display = isLand ? "none" : "";
  $("#landv").style.display = isLand ? "block" : "none";
  $("header").dataset.env = isLand ? "land" : "arch";
  $("#tA").className = isLand ? "" : "on";
  $("#tL").className = isLand ? "on" : "";
}

export function initTabs() {
  $("#tA").onclick = () => showTab("architect");
  $("#tL").onclick = () => showTab("land");
}
