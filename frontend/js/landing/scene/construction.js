// The house being surveyed, drawn as a wireframe, built up and finished, in four phases:
// Land (survey pegs) -> Design (wireframe) -> Build (solid walls, windows) -> Home (roof, trees).
import { box, clamp, iso, line, poly, windows } from "./primitives.js";
import { ctx, scene, settings, view } from "./state.js";

const PHASE_LABELS = document.querySelectorAll(".phase span");

export function drawConstruction(frame) {
  const { t, theme, colours, night } = frame;

  // progress 0-1 through one 18-second build, or the manual "Build stage" slider
  const progress = settings.auto ? (t % 18) / 18 : settings.manual;
  const survey = clamp(progress / 0.12);
  const wireframe = clamp((progress - 0.12) / 0.3);
  const solid = clamp((progress - 0.42) / 0.38);
  const roof = clamp((progress - 0.8) / 0.1);
  const trees = clamp((progress - 0.88) / 0.1);

  const phase = progress < 0.12 ? 0 : progress < 0.42 ? 1 : progress < 0.8 ? 2 : 3;
  if (phase != scene.phase) {
    scene.phase = phase;
    PHASE_LABELS.forEach((label, i) => (label.className = i == phase ? "on" : ""));
  }

  // plot outline and corner pegs
  ctx.setLineDash([6, 5]);
  poly([iso(-3.4, -2.4, 0), iso(3.4, -2.4, 0), iso(3.4, 2.4, 0), iso(-3.4, 2.4, 0)], null, 0, "#F5B82E", survey * 0.9);
  ctx.setLineDash([]);
  [
    [-3.4, -2.4],
    [3.4, -2.4],
    [3.4, 2.4],
    [-3.4, 2.4],
  ].forEach((c) => line(iso(c[0], c[1], 0), iso(c[0], c[1], 0.7 * survey), "#E8751A", survey, 2));

  // garage wing, then main house
  const garageWire = clamp(wireframe * 1.4);
  const garageSolid = clamp(solid * 2 - 0.2);
  box(-5.2, -1, -3, 1, 0, 1, garageWire, garageSolid);
  if (roof > 0) poly([iso(-5.4, -1.2, 1), iso(-2.8, -1.2, 1), iso(-2.8, 1.2, 1), iso(-5.4, 1.2, 1)], "#26323E", roof);
  box(-3, -2, 3, 2, 0, 3.3, wireframe, solid);
  windows(solid, theme == "home" ? "#F5B82E" : "#2EE6D6");
  if (roof > 0) {
    poly(
      [iso(-3.4, -2.4, 3.3), iso(3.4, -2.4, 3.3), iso(3.4, 2.4, 3.3), iso(-3.4, 2.4, 3.3)],
      "#26323E",
      roof,
      "#F5B82E",
      roof * 0.8,
    );
  }

  // dimension line ("6.0 m") on the night and blueprint themes
  if (night || theme == "arch") {
    const a = iso(-3, 2.7, 0);
    const b = iso(3, 2.7, 0);
    line(a, b, "#F5B82E", 0.8 * wireframe);
    line([a[0], a[1] - 6], [a[0], a[1] + 6], "#F5B82E", 0.8 * wireframe);
    line([b[0], b[1] - 6], [b[0], b[1] + 6], "#F5B82E", 0.8 * wireframe);
    ctx.fillStyle = "#F5B82E";
    ctx.globalAlpha = wireframe;
    ctx.font = "12px system-ui";
    ctx.fillText("6.0 m", (a[0] + b[0]) / 2 - 14, (a[1] + b[1]) / 2 + 22);
    ctx.globalAlpha = 1;
  }

  // trees grow in at the end
  [
    [4.2, 1.6],
    [4.8, -0.8],
    [-5.8, 2.4],
  ].forEach(([x, y]) => {
    const base = iso(x, y, 0);
    const radius = view.scale * 0.75 * trees;
    if (trees > 0) {
      line(base, [base[0], base[1] - radius], "#3b2a1a", 1, 3);
      ctx.fillStyle = colours.tree;
      ctx.beginPath();
      ctx.arc(base[0], base[1] - radius * 1.3, radius * 0.8, 0, 7);
      ctx.fill();
    }
  });
}
