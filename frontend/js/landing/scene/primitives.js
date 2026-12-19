// Drawing helpers: isometric projection, polygons, lines, the house box and its windows.
import { ctx, view } from "./state.js";

export const clamp = (v) => Math.max(0, Math.min(1, v));

/** Project a point in house space (x, y on the ground, z up, in metres) to canvas pixels. */
export const iso = (x, y, z) => [
  view.originX + (x - y) * view.scale * 0.866,
  view.originY + (x + y) * view.scale * 0.5 - z * view.scale,
];

export function poly(points, fill, fillAlpha, stroke, strokeAlpha) {
  ctx.beginPath();
  points.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])));
  ctx.closePath();
  if (fill) {
    ctx.globalAlpha = fillAlpha;
    ctx.fillStyle = fill;
    ctx.fill();
  }
  if (stroke) {
    ctx.globalAlpha = strokeAlpha ?? 1;
    ctx.strokeStyle = stroke;
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
}

export function line(a, b, colour, alpha, width) {
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = colour;
  ctx.lineWidth = width || 1;
  ctx.beginPath();
  ctx.moveTo(a[0], a[1]);
  ctx.lineTo(b[0], b[1]);
  ctx.stroke();
  ctx.globalAlpha = 1;
}

/**
 * A box that is drawn as a wireframe that rises from the ground, then fills in with solid walls.
 * @param wire  0-1: how much of the wireframe is drawn (grows upward)
 * @param solid 0-1: opacity of the solid front and side walls
 */
export function box(x0, y0, x1, y1, z0, z1, wire, solid) {
  if (solid > 0) {
    poly([iso(x0, y1, z0), iso(x1, y1, z0), iso(x1, y1, z1), iso(x0, y1, z1)], "#DCE6EC", solid);
    poly([iso(x1, y0, z0), iso(x1, y1, z0), iso(x1, y1, z1), iso(x1, y0, z1)], "#9DB1C0", solid);
  }
  if (wire > 0) {
    const top = z0 + (z1 - z0) * wire;
    const corners = [
      [x0, y0],
      [x1, y0],
      [x1, y1],
      [x0, y1],
    ];
    ctx.lineWidth = 1.3;
    for (let z = z0; z <= top + 1e-6; z += 1.1)
      poly(
        corners.map((c) => iso(c[0], c[1], z)),
        null,
        0,
        "#2EE6D6",
        0.85,
      );
    corners.forEach((c) => line(iso(c[0], c[1], z0), iso(c[0], c[1], top), "#2EE6D6", 0.85, 1.3));
  }
}

/** Three floors of lit windows on the front and side of the house, appearing floor by floor. */
export function windows(progress, colour) {
  for (let floor = 0; floor < 3; floor++) {
    const s = clamp(progress * 3 - floor - 0.5);
    if (s <= 0) continue;
    const z = floor * 1.1 + 0.35;
    for (let i = 0; i < 4; i++) {
      const x = -2.5 + i * 1.3;
      poly([iso(x, 2, z), iso(x + 0.9, 2, z), iso(x + 0.9, 2, z + 0.5), iso(x, 2, z + 0.5)], colour, 0.85 * s);
    }
    for (let i = 0; i < 3; i++) {
      const y = -1.6 + i * 1.2;
      poly([iso(3, y, z), iso(3, y + 0.8, z), iso(3, y + 0.8, z + 0.5), iso(3, y, z + 0.5)], colour, 0.6 * s);
    }
  }
}
