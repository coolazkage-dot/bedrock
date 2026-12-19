// Sky gradient, sun/moon glow, drifting clouds and the night tint.
import { CLOUDS } from "./themes.js";
import { clamp } from "./primitives.js";
import { ctx, settings, view } from "./state.js";

export function drawSky(frame) {
  const { t, theme, colours, parallax, night } = frame;
  const { W, H } = view;

  let sky = ctx.createLinearGradient(0, 0, 0, H);
  colours.sky.forEach((c, i) => sky.addColorStop(i / 2, c));
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  // Sun position: drifts slowly by default, or follows the time-of-day slider.
  let sunY = H * (0.26 + 0.03 * Math.sin(t / 15));
  let sunX = W * 0.78 - parallax * 14;
  let nightFade = 0;
  if (settings.tod != null) {
    const d = settings.tod / 100;
    sunX = W * (0.08 + 0.84 * d);
    sunY = H * (0.55 - 0.35 * Math.sin(Math.PI * d));
    nightFade = clamp((d - 0.7) / 0.25);
  }
  const glow = ctx.createRadialGradient(sunX, sunY, 0, sunX, sunY, H * 0.3);
  glow.addColorStop(
    0,
    night || nightFade > 0.5
      ? "rgba(120,200,255,.35)"
      : settings.tod != null && (settings.tod < 15 || settings.tod > 60)
        ? "rgba(255,150,70,.8)"
        : "rgba(255,214,120,.8)",
  );
  glow.addColorStop(1, "rgba(255,214,120,0)");
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, W, H);

  ctx.fillStyle = "#fff";
  CLOUDS.forEach((c) => {
    const x = ((c.x * W + t * c.speed * 7) % (W + 360)) - 180 - parallax * 20 * c.size;
    const y = c.y * H;
    ctx.globalAlpha = night ? 0.07 : 0.16;
    [
      [0, 0, 60],
      [40, -8, 44],
      [-38, 4, 40],
    ].forEach(([dx, dy, r]) => {
      ctx.beginPath();
      ctx.ellipse(x + dx * c.size, y + dy * c.size, r * c.size, r * c.size * 0.32, 0, 0, 7);
      ctx.fill();
    });
  });
  ctx.globalAlpha = 1;

  if (nightFade > 0) {
    ctx.fillStyle = "rgba(4,11,26," + nightFade * 0.7 + ")";
    ctx.fillRect(0, 0, W, H);
  }
}
