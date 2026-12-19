// Conceptual cost estimate. SAMPLE rates for demonstration, not verified market prices.
// It is not a professional Bill of Quantities.
import { TOWNS } from "../shared/towns.js";

export const RATE_PER_M2 = { basic: 420, standard: 620, premium: 880 };
export const EXTRA_COST = { pool: 13000, solar: 3200, balcony: 2200 };
export const COST_FACTOR = Object.fromEntries(TOWNS.map((t) => [t.name, t.costFactor]));
const CONTINGENCY_RATE = 0.1;

// Share of the base build cost each trade takes.
const COST_SPLIT = [
  ["Substructure", 0.12],
  ["Walls and structure", 0.28],
  ["Roof", 0.14],
  ["Finishes", 0.18],
  ["Electrical and plumbing", 0.16],
  ["Preliminaries and fees", 0.12],
];

const sumArea = (rooms) => rooms.reduce((sum, r) => sum + r.w * r.d, 0);

/** Total floor area of a layout, all floors, in m². */
export const floorArea = (layout) => sumArea(layout.rooms);

/** Ground-floor footprint in m². */
export const footprintArea = (layout) => sumArea(layout.rooms.filter((r) => r.floor === 0));

/**
 * Cost one design.
 * `subtotal` is base + extras; `total` adds the 10% contingency (this is the headline figure).
 */
export function estimateCost(design) {
  // Edited room dimensions are stored on design.customLayout; otherwise use the generated template.
  const layout = design.customLayout || design.concept.layout(design.brief);
  const area = floorArea(layout);
  const footprint = footprintArea(layout);

  const base = area * RATE_PER_M2[design.brief.quality] * COST_FACTOR[design.brief.loc];
  const balcony = design.brief.balcony && layout.floors === 2;
  const extras =
    (design.brief.pool ? EXTRA_COST.pool : 0) +
    (design.brief.solar ? EXTRA_COST.solar : 0) +
    (balcony ? EXTRA_COST.balcony : 0);
  const subtotal = base + extras;
  const contingency = subtotal * CONTINGENCY_RATE;

  // Wall area: room perimeters counted once per shared wall, times a 2.8 m wall height.
  const wallArea = layout.rooms.reduce((sum, r) => sum + (r.w + r.d), 0) * 2.8;

  return {
    layout,
    area,
    base,
    extras,
    subtotal,
    contingency,
    total: subtotal + contingency,
    balcony,
    parts: COST_SPLIT.map(([name, share]) => [name, base * share]),
    materials: [
      ["Face bricks", Math.round(wallArea * 55) + " (approx.)"],
      ["Cement", Math.round(wallArea * 0.9 + area * 0.6) + " bags (approx.)"],
      ["Roof sheeting", Math.round(footprint * 1.15) + " m²"],
      ["Floor tiles", Math.round(area * 0.8) + " m²"],
    ],
  };
}
