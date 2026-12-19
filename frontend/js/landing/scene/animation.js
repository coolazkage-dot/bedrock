// Canvas sizing, the animation loop and theme switching.
import { draw } from "./draw.js";
import { canvas, ctx, isStill, pointer, scene, settings, view } from "./state.js";

const STILL_TIME = 16.7; // the frame shown when motion is off

export function resize() {
  view.DPR = Math.min(devicePixelRatio || 1, 1.5);
  view.W = innerWidth;
  view.H = innerHeight;
  canvas.width = view.W * view.DPR;
  canvas.height = view.H * view.DPR;
  ctx.setTransform(view.DPR, 0, 0, view.DPR, 0, 0);

  const desktop = view.W > 800;
  view.originX = view.W * (desktop ? 0.68 : 0.5);
  view.originY = view.H * (desktop ? 0.74 : 0.8);
  view.scale = Math.min(view.W, view.H) * (desktop ? 0.055 : 0.034);
  draw(isStill() ? STILL_TIME : scene.time);
}

/** Redraw now if the loop is not running (paused or motion off). */
export function refresh() {
  if (scene.paused || isStill()) draw(scene.time);
}

function loop(now) {
  requestAnimationFrame(loop);
  if (scene.paused || isStill() || document.hidden || now - scene.lastFrame < 33) return; // ~30 fps
  const dt = Math.min(100, now - scene.lastFrame);
  scene.lastFrame = now;
  scene.clock += (dt / 1000) * settings.speed;
  draw(scene.clock);
}
export const startLoop = () => requestAnimationFrame(loop);

/** Fade out, switch theme, fade back in. */
export function setTheme(name) {
  document.querySelectorAll("[data-th]").forEach((b) => (b.className = b.dataset.th == name ? "on" : ""));
  canvas.style.opacity = 0;
  setTimeout(() => {
    scene.theme = name;
    draw(isStill() ? STILL_TIME : scene.time);
    canvas.style.opacity = 1;
  }, 260);
}

export function trackPointer() {
  addEventListener(
    "pointermove",
    (e) => {
      pointer.x = e.clientX;
      pointer.y = e.clientY;
      if ((scene.paused || isStill()) && !document.hidden) draw(scene.time);
    },
    { passive: true },
  );
}
