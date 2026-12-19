// The isometric ground grid. Lines light up near the pointer when "Cursor glow" is on.
import { clamp, iso, line } from "./primitives.js";
import { pointer, settings } from "./state.js";

const HALF = 7; // grid runs from -7 to +7 metres

export function drawGroundGrid() {
  for (let i = -HALF; i <= HALF; i++) {
    for (let direction = 0; direction < 2; direction++) {
      for (let s = -HALF; s < HALF; s++) {
        const a = direction ? iso(s, i, 0) : iso(i, s, 0);
        const b = direction ? iso(s + 1, i, 0) : iso(i, s + 1, 0);
        const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        const distance = pointer.x < 0 ? 999 : Math.hypot(mid[0] - pointer.x, mid[1] - pointer.y);
        line(a, b, "#2EE6D6", 0.1 + (settings.glow ? 0.7 * clamp(1 - distance / 200) : 0), 1);
      }
    }
  }
}
