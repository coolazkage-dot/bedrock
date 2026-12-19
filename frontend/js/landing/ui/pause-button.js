// The "Pause animation" button. Disabled when the device asks for reduced motion.
import { $ } from "../../shared/dom.js";
import { draw } from "../scene/draw.js";
import { isStill, reducedMotion, scene } from "../scene/state.js";

function updateLabel() {
  $("#pz").textContent = isStill()
    ? "Motion off (device setting)"
    : scene.paused
      ? "Play animation"
      : "Pause animation";
  $("#pz").setAttribute("aria-pressed", scene.paused);
  $("#pz").disabled = isStill();
}

export function initPauseButton() {
  $("#pz").onclick = () => {
    scene.paused = !scene.paused;
    updateLabel();
  };
  reducedMotion.addEventListener("change", () => {
    updateLabel();
    draw(16.7);
  });
  updateLabel();
}
