// Floating blueprint frames (night/land themes) and drifting particles.
import { ctx, settings, view } from "./state.js";
import { PARTICLES } from "./themes.js";

export function drawBlueprintFrames(frame) {
  const { t, parallax } = frame;
  const { W, H } = view;
  // [x, y, size] as fractions of the screen
  [
    [0.1, 0.18, 1.0],
    [0.34, 0.1, 0.8],
    [0.52, 0.3, 0.9],
  ].forEach(([a, b, s], i) => {
    const x = W * a + Math.sin(t / 6 + i) * 10 - parallax * 18 * s;
    const y = H * b + Math.cos(t / 7 + i) * 8;
    const w = 110 * s;
    const h = 76 * s;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(Math.sin(t / 9 + i) * 0.05);
    ctx.globalAlpha = 0.3;
    ctx.strokeStyle = "#2EE6D6";
    ctx.lineWidth = 1;
    ctx.strokeRect(0, 0, w, h);
    ctx.strokeRect(8, 8, w * 0.45, h * 0.4);
    ctx.strokeRect(w * 0.55, 8, w * 0.35, h * 0.7);
    ctx.beginPath();
    ctx.moveTo(0, h + 8);
    ctx.lineTo(w, h + 8);
    ctx.moveTo(0, h + 4);
    ctx.lineTo(0, h + 12);
    ctx.moveTo(w, h + 4);
    ctx.lineTo(w, h + 12);
    ctx.stroke();
    ctx.restore();
  });
  ctx.globalAlpha = 1;
}

export function drawParticles(frame) {
  const { t, parallax } = frame;
  const { W, H } = view;
  if (settings.part) {
    PARTICLES.forEach((p) => {
      const y = (((p.y - t * p.speed) % 1) + 1) % 1;
      ctx.globalAlpha = 0.4;
      ctx.fillStyle = p.colour;
      ctx.fillRect(p.x * W - parallax * 8, y * H, 2, 2);
    });
  }
  ctx.globalAlpha = 1;
}
