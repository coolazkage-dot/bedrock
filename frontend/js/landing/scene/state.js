// State shared by the animated background. Plain objects so every module sees the same values.
export const canvas = document.getElementById("cv");
export const ctx = canvas.getContext("2d");

export const reducedMotion = matchMedia("(prefers-reduced-motion:reduce)");
/** Few cores or little memory: start paused and draw a still scene. */
export const LOW_POWER = (navigator.hardwareConcurrency || 4) <= 2 || (navigator.deviceMemory || 4) <= 2;
export const isStill = () => reducedMotion.matches;

/** Canvas size and the isometric origin/scale, recomputed on resize. */
export const view = { W: 0, H: 0, DPR: 1, originX: 0, originY: 0, scale: 0 };

/** Last known pointer position (px); -1 = never moved. Drives the grid glow and parallax. */
export const pointer = { x: -1, y: -1 };

export const scene = {
  theme: "home", // home | pro | arch | land
  paused: LOW_POWER,
  time: LOW_POWER ? 16.7 : 0, // t of the last frame drawn (seconds)
  clock: LOW_POWER ? 16.7 : 0, // animation clock; advances only while playing
  lastFrame: 0, // timestamp of the last frame (ms)
  phase: -1, // construction phase shown in the Land/Design/Build/Home indicator
};

/** User-adjustable settings (the "Scene settings" panel). */
export const settings = {
  tod: null, // time of day 0-100, null = scene default
  speed: 1,
  glow: true,
  part: true,
  win: true,
  auto: true, // auto-build loop
  manual: 0, // build stage 0-1 when auto is off
};
export const DEFAULT_SETTINGS = { tod: null, speed: 1, glow: true, part: true, win: true, auto: true, manual: 0 };
