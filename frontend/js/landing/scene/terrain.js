// Ground: two rolling hills, trees, and (for the Land theme) contour lines, plot boundary and road.
import { line, poly } from "./primitives.js";
import { seededRandom } from "./themes.js";
import { ctx, view } from "./state.js";

export function drawHills(frame) {
  const { colours, parallax } = frame;
  const { W, H } = view;
  [0, 1].forEach((i) => {
    const y0 = H * (0.7 + i * 0.07);
    const amplitude = H * (0.04 - i * 0.01);
    const fill = ctx.createLinearGradient(0, y0 - amplitude, 0, H);
    fill.addColorStop(0, colours.hill[i]);
    fill.addColorStop(1, "#061320");
    ctx.fillStyle = fill;
    ctx.beginPath();
    ctx.moveTo(0, H);
    for (let x = 0; x <= W; x += 24) {
      ctx.lineTo(x - parallax * (10 + i * 16), y0 + Math.sin(x / (180 + i * 90) + i * 2) * amplitude);
    }
    ctx.lineTo(W, H);
    ctx.fill();
  });
}

export function drawTrees(frame) {
  const { t, colours } = frame;
  const { W, H } = view;
  const random = seededRandom(3);
  for (let i = 0; i < 16; i++) {
    const x = random() * W;
    const y = H * (0.74 + random() * 0.1);
    const size = 10 + random() * 10 + Math.sin(t + i) * 0.6;
    ctx.fillStyle = colours.tree;
    ctx.beginPath();
    ctx.arc(x, y - size, size, 0, 7);
    ctx.fill();
    line([x, y], [x, y - size], "#3b2a1a", 1, 3);
  }
}

/** Contour lines, a dashed plot boundary with corner pegs, and a dashed road. */
export function drawLandOverlay(frame) {
  const { t } = frame;
  const { W, H } = view;

  ctx.lineWidth = 1;
  for (let k = 0; k < 8; k++) {
    ctx.globalAlpha = 0.22;
    ctx.strokeStyle = "#2EE6D6";
    ctx.beginPath();
    for (let x = 0; x <= W; x += 20) {
      const y = H * (0.35 + k * 0.07) + Math.sin(x / 140 + k * 0.7 + t / 25) * H * 0.03;
      x ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    }
    ctx.stroke();
  }
  ctx.globalAlpha = 1;

  const plot = [
    [0.1, 0.62],
    [0.4, 0.58],
    [0.46, 0.74],
    [0.14, 0.8],
  ].map((p) => [p[0] * W + 160, p[1] * H]);
  ctx.setLineDash([8, 6]);
  poly(plot, null, 0, "#F5B82E", 0.8);
  ctx.setLineDash([]);
  plot.forEach((p) => {
    ctx.fillStyle = "#E8751A";
    ctx.beginPath();
    ctx.arc(p[0], p[1], 4, 0, 7);
    ctx.fill();
  });

  ctx.strokeStyle = "#fff";
  ctx.globalAlpha = 0.3;
  ctx.setLineDash([14, 10]);
  ctx.beginPath();
  ctx.moveTo(0, H * 0.9);
  ctx.bezierCurveTo(W * 0.3, H * 0.82, W * 0.6, H * 0.96, W, H * 0.84);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.globalAlpha = 1;
}
