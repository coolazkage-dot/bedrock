// One frame of the background, painted back to front.
import { drawConstruction } from "./construction.js";
import { drawGroundGrid } from "./ground-grid.js";
import { drawBlueprintFrames, drawParticles } from "./overlays.js";
import { drawSky } from "./sky.js";
import { drawSkyline } from "./skyline.js";
import { drawHills, drawLandOverlay, drawTrees } from "./terrain.js";
import { pointer, scene, view } from "./state.js";
import { THEMES } from "./themes.js";

/** @param t seconds on the animation clock */
export function draw(t) {
  scene.time = t;
  const theme = scene.theme;
  const frame = {
    t,
    theme,
    colours: THEMES[theme],
    parallax: pointer.x < 0 ? 0 : (pointer.x - view.W / 2) / view.W, // -0.5..0.5, shifts layers with the pointer
    night: theme == "pro" || theme == "arch",
  };

  drawSky(frame);
  drawSkyline(frame);
  drawHills(frame);
  if (theme == "land" || theme == "home") drawTrees(frame);
  if (theme == "land") drawLandOverlay(frame);
  drawGroundGrid();
  if (theme != "land") drawConstruction(frame);
  if (frame.night || theme == "land") drawBlueprintFrames(frame);
  drawParticles(frame);
}
