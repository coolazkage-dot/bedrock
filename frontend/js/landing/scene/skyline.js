// Two layers of city skyline with twinkling windows.
import { SKYLINE_LAYERS } from "./themes.js";
import { ctx, settings, view } from "./state.js";

const LAYER_FILL = ["rgba(14,40,75,.6)", "rgba(8,22,45,.82)"];

export function drawSkyline(frame) {
  const { t, theme, parallax, night } = frame;
  const { W, H } = view;

  SKYLINE_LAYERS.forEach((layer, li) => {
    const base = H * 0.72;
    const offset = -parallax * (li ? 26 : 12);
    ctx.fillStyle = LAYER_FILL[li];
    layer.forEach((b) => {
      const x = b.x * W + offset;
      const h = b.h * H;
      ctx.fillRect(x, base - h, b.w * W, h);

      const showWindows = settings.win && (night || (li == 0 && theme != "land"));
      if (showWindows) {
        for (let j = 0; j < h - 12; j += 14) {
          if (((b.lit * 97 + j) | 0) % 3 == 0) {
            ctx.globalAlpha = 0.25 + 0.35 * Math.abs(Math.sin(t / 3 + b.lit * 9 + j));
            ctx.fillStyle = theme == "pro" ? "#2EE6D6" : "#F5B82E";
            ctx.fillRect(x + 4, base - h + 6 + j, 3, 4);
          }
        }
        ctx.globalAlpha = 1;
        ctx.fillStyle = LAYER_FILL[li];
      }
    });
  });
}
