// Colour themes and the fixed (seeded) scenery: skyline, clouds and particles never change between frames.
export const THEMES = {
  home: { sky: ["#0B2A4A", "#1D6F86", "#F2B04A"], hill: ["#0F4A44", "#0A332F"], tree: "#2F9E6E" },
  pro: { sky: ["#040B1A", "#0A1D38", "#13304F"], hill: ["#0B1A2A", "#08121E"], tree: "#1F7A5A" },
  arch: { sky: ["#06203F", "#0A3560", "#0E4A7A"], hill: ["#0A2A48", "#081E36"], tree: "#1F7A5A" },
  land: { sky: ["#0A2538", "#17525A", "#E0A24A"], hill: ["#15575A", "#0C3B3E"], tree: "#2F9E6E" },
};

/** Small seeded random generator (mulberry32) so the scenery is the same on every load. */
export function seededRandom(seed) {
  return () => {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Two skyline layers: far (34 buildings) and near (22 buildings).
export const SKYLINE_LAYERS = [1, 2].map((layer) => {
  const random = seededRandom(layer * 77);
  const count = layer == 1 ? 34 : 22;
  return Array.from({ length: count }, (_, i) => ({
    x: i / count,
    w: 0.02 + random() * 0.025,
    h: 0.08 + random() * (layer == 1 ? 0.2 : 0.32),
    lit: random(),
  }));
});

export const CLOUDS = (() => {
  const random = seededRandom(5);
  return Array.from({ length: 6 }, () => ({
    x: random(),
    y: 0.08 + random() * 0.3,
    size: 0.6 + random(),
    speed: 0.4 + random(),
  }));
})();

export const PARTICLES = (() => {
  const random = seededRandom(9);
  return Array.from({ length: 40 }, () => ({
    x: random(),
    y: random(),
    speed: 0.01 + random() * 0.03,
    colour: random() > 0.6 ? "#F5B82E" : "#2EE6D6",
  }));
})();
