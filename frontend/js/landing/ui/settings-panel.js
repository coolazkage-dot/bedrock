// The "Scene settings" popover: speed, time of day, build stage and effect switches.
import { $ } from "../../shared/dom.js";
import { refresh } from "../scene/animation.js";
import { DEFAULT_SETTINGS, scene, settings } from "../scene/state.js";

// switch button id -> settings key
const SWITCHES = { "s-auto": "auto", "s-glow": "glow", "s-part": "part", "s-win": "win" };

const timeOfDayLabel = (v) =>
  v < 15 ? "Sunrise" : v < 55 ? "Midday" : v < 70 ? "Afternoon" : v < 85 ? "Dusk" : "Night";

/** Make every control show the current settings. */
export function syncSettingsUI() {
  $("#sp").value = settings.speed * 100;
  $("#spv").textContent = settings.speed + "\u00d7";
  $("#td").value = settings.tod == null ? 50 : settings.tod;
  $("#tdv").textContent = settings.tod == null ? "Scene default" : timeOfDayLabel(settings.tod);
  $("#sc").value = Math.round(settings.manual * 100);
  $("#scv").textContent = settings.auto ? "Auto" : Math.round(settings.manual * 100) + "%";
  Object.entries(SWITCHES).forEach(([id, key]) => $("#" + id).setAttribute("aria-checked", settings[key]));
}

export function resetSettings() {
  Object.assign(settings, DEFAULT_SETTINGS);
  scene.clock = 0;
  syncSettingsUI();
  refresh();
}

/** "Restart construction" (also in the right-click menu). */
export function restartConstruction() {
  scene.clock = 0;
  settings.auto = true;
  syncSettingsUI();
  refresh();
}

export const closeSettings = () => {
  $("#pop").classList.remove("on");
  $("#st").setAttribute("aria-expanded", false);
};

export function initSettingsPanel() {
  $("#sp").oninput = (e) => {
    settings.speed = e.target.value / 100;
    syncSettingsUI();
  };
  $("#td").oninput = (e) => {
    settings.tod = +e.target.value;
    syncSettingsUI();
    refresh();
  };
  $("#sc").oninput = (e) => {
    settings.auto = false;
    settings.manual = e.target.value / 100;
    syncSettingsUI();
    refresh();
  };
  Object.entries(SWITCHES).forEach(([id, key]) => {
    $("#" + id).onclick = () => {
      settings[key] = !settings[key];
      if (key == "auto" && !settings.auto) settings.manual = (scene.time % 18) / 18; // hold the current stage
      syncSettingsUI();
      refresh();
    };
  });
  $("#rs").onclick = resetSettings;
  $("#st").onclick = () => {
    const open = $("#pop").classList.toggle("on");
    $("#st").setAttribute("aria-expanded", open);
  };
  syncSettingsUI();
}
