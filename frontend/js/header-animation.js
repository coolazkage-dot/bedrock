// Pause/play button for the animated header. Starts paused on low-power devices.
import { $ } from "./shared/dom.js";

const isLowPower = () => (navigator.hardwareConcurrency || 4) <= 2 || (navigator.deviceMemory || 4) <= 2;

export function initHeaderAnimationToggle() {
  $("#pz").onclick = () => {
    const paused = document.body.classList.toggle("paused");
    $("#pz").textContent = paused ? "Play animation" : "Pause animation";
    $("#pz").setAttribute("aria-pressed", paused);
  };
  if (isLowPower()) $("#pz").click();
}
