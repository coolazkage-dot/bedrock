// The LOG IN button drifts toward the pointer when it gets close (mouse and pen only).
import { $ } from "../../shared/dom.js";
import { reducedMotion } from "../scene/state.js";

export function initMagnetButton() {
  const button = $("#lg");
  const wrapper = $("#lgw");
  const reset = () => {
    button.style.transform = "";
    button.firstElementChild.style.transform = "";
  };

  addEventListener("pointermove", (e) => {
    if (reducedMotion.matches || e.pointerType == "touch") return;
    const rect = wrapper.getBoundingClientRect();
    const dx = e.clientX - (rect.left + rect.width / 2);
    const dy = e.clientY - (rect.top + rect.height / 2);
    if (Math.hypot(dx, dy) < 130) {
      button.style.transform = "translate(" + dx * 0.35 + "px," + dy * 0.35 + "px)";
      button.firstElementChild.style.transform = "translate(" + dx * 0.12 + "px," + dy * 0.12 + "px)";
    } else {
      reset();
    }
  });
  document.addEventListener("pointerleave", reset);
}
