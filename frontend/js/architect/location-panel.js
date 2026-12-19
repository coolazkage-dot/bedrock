// "Where will it be built?": town map, town list, plot size, orientation and site-plan upload check.
import { $ } from "../shared/dom.js";
import { TOWNS } from "../shared/towns.js";
import { MAP_FRAME, MAP_HEIGHT, MAP_WIDTH, mapX, mapY } from "../shared/zimbabwe-map.js";
import { state } from "./state.js";

const UPLOAD_TYPES = ["image/png", "image/jpeg", "application/pdf"];
const UPLOAD_MAX_BYTES = 5e6;

/** Draw the clickable map of towns. The selected town (state.brief.loc) is highlighted. */
export function drawTownMap() {
  const selected = state.brief.loc;
  let svg =
    `<svg viewBox="0 0 ${MAP_WIDTH} ${MAP_HEIGHT}" role="group" aria-label="Map of Zimbabwe towns">` + MAP_FRAME;

  // graticule
  [26, 28, 30, 32].forEach((lon) => {
    const x = mapX(lon);
    svg += `<line x1="${x}" x2="${x}" y1="0" y2="${MAP_HEIGHT}" stroke="var(--ln)"/><text x="${x + 2}" y="270" font-size="8" fill="var(--mut)">${lon}°E</text>`;
  });
  [16, 18, 20, 22].forEach((lat) => {
    const y = mapY(-lat);
    svg += `<line y1="${y}" y2="${y}" x1="0" x2="${MAP_WIDTH}" stroke="var(--ln)"/><text x="2" y="${y - 2}" font-size="8" fill="var(--mut)">${lat}°S</text>`;
  });

  TOWNS.forEach((town) => {
    const x = mapX(town.lon);
    const y = mapY(town.lat);
    const isSelected = town.name == selected;
    svg +=
      `<g class="pt" tabindex="0" role="button" aria-label="${town.name}${isSelected ? " (selected)" : ""}" data-t="${town.name}">` +
      `<circle cx="${x}" cy="${y}" r="16" fill="transparent"/>` +
      `<circle class="v" cx="${x}" cy="${y}" r="${isSelected ? 8 : 5}" fill="${isSelected ? "#E8751A" : "#0B7F7A"}" stroke="#fff" stroke-width="1.5"/>` +
      `<text x="${x + 8}" y="${y + 3}" font-size="9" font-weight="${isSelected ? 800 : 400}" fill="var(--ink)">${town.name}</text></g>`;
  });
  $("#map").innerHTML = svg + "</svg>";
}

export const setTownSelect = (name) => ($("#town").value = name);

export function focusTownMarker(name) {
  const marker = $('#map [data-t="' + name + '"]');
  if (marker) marker.focus();
}

function checkUpload(event) {
  const file = event.target.files[0];
  const message = $("#upmsg");
  if (!file) return;
  message.textContent = !UPLOAD_TYPES.includes(file.type)
    ? "Use a PNG, JPG or PDF file."
    : file.size > UPLOAD_MAX_BYTES
      ? "That file is over 5 MB. Choose a smaller file or a lower-resolution photo."
      : file.name + " attached for this session. This demo keeps it in your browser and does not upload it.";
}

/**
 * Wire up the panel.
 * @param {{onTownSelected:(name:string)=>void, onSiteInputsChanged:()=>void}} handlers
 */
export function initLocationPanel({ onTownSelected, onSiteInputsChanged }) {
  $("#town").innerHTML = TOWNS.map((t) => "<option>" + t.name + "</option>").join("");
  $("#town").value = state.brief.loc;
  $("#town").onchange = (e) => onTownSelected(e.target.value);

  $("#map").onclick = (e) => {
    const marker = e.target.closest(".pt");
    if (marker) onTownSelected(marker.dataset.t);
  };
  $("#map").onkeydown = (e) => {
    if (e.key == "Enter" || e.key == " ") {
      const marker = e.target.closest(".pt");
      if (marker) {
        e.preventDefault();
        onTownSelected(marker.dataset.t);
      }
    }
  };

  ["#pw", "#pl", "#or"].forEach((selector) => ($(selector).onchange = onSiteInputsChanged));
  $("#up").onchange = checkUpload;
  drawTownMap();
}
