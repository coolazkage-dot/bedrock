// Turns the plain-language brief into structured requirements.
// DEMO MODE: this is keyword matching, not an AI model. Every value marked as an
// assumption was not stated in the request and uses a documented default.
// The legacy keys (beds, baths, garage, pool, solar, balcony, closet, entertain,
// budget, loc, quality) stay the same so existing layout, cost and edit code works.
import { TOWNS } from "../shared/towns.js";

const WORD_NUMBERS = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8 };
const toNumber = (word) => WORD_NUMBERS[word] || parseInt(word, 10);
export const BRIEF_LABEL = "Rule-based brief parsing (DEMO MODE, not a language model). Values marked as assumptions were not stated in the request.";

/**
 * @returns structured brief:
 *  legacy: beds, baths, garage, pool, solar, balcony, closet, entertain, budget, loc, quality
 *  added:  style, roofPreference, roofStated, wallsPreference, openPlan, requirements, rooms,
 *          accessibility, energy, siteConstraints, materialsPreferences, assumptions, label
 */
export function parseBrief(text) {
  const t = (text || "").toLowerCase();
  const assumptions = [];
  const number = "(\\d+|one|two|three|four|five|six|seven|eight)";

  // "four-bedroom", "3 bathrooms" ... -> the number before the keyword
  const countBefore = (keyword, fallback) => {
    const match = t.match(new RegExp(number + "[- ]" + keyword));
    return match ? toNumber(match[1]) : fallback;
  };

  // Budget: a dollar amount, or a number directly after budget/cost/max/under.
  const dollarMatch = t.match(/\$\s*([\d,]+(?:\.\d+)?)\s*(k|m|million|thousand)?/);
  const keywordMatch = t.match(/\b(?:budget|cost|maximum|max|up to|under)\s*(?:of|is|:)?\s*(?:usd\s*)?([\d,]+(?:\.\d+)?)\s*(k|m|million|thousand)?/);
  const budgetMatch = dollarMatch || keywordMatch;
  let budget = null;
  if (budgetMatch) {
    const raw = budgetMatch[1] || "";
    const suffix = budgetMatch[2] || "";
    const digits = parseFloat(String(raw).replace(/,/g, ""));
    if (!isNaN(digits)) budget = Math.round(digits * (suffix === "k" || suffix === "thousand" ? 1000 : suffix === "m" || suffix === "million" ? 1000000 : 1));
  }
  const town = TOWNS.find((x) => t.includes(x.name.toLowerCase())) || { name: "Harare" };
  if (!TOWNS.some((x) => t.includes(x.name.toLowerCase()))) assumptions.push("town: Harare (not stated in the request)");

  const bedsRaw = countBefore("bed", null);
  const bathsRaw = countBefore("bath", null);
  if (bedsRaw === null) assumptions.push("bedrooms: 3 (not stated in the request)");
  if (bathsRaw === null) assumptions.push("bathrooms: 2 (not stated in the request)");

  const qualityStated = /luxur|premium|high-end|top quality|upmarket|\bbasic\b|affordable|low-cost|economy/.test(t);
  if (!qualityStated) assumptions.push("quality: standard (not stated in the request)");

  const garage = /double garage|two[- ]car garage|garage for two/.test(t) ? 2 : /\bgarage\b|carport|car port/.test(t) ? 1 : 0;
  const pool = /\bpool\b|swimming/.test(t);
  const solar = /\bsolar\b|photovoltaic|\bpv\b/.test(t);
  const balcony = /balcon/.test(t);
  const closet = /walk[- ]in|closet|wardrobe/.test(t);
  const entertain = /entertain|braai|patio|veranda|verandah/.test(t);
  const openPlan = /open[- ]plan|open plan/.test(t);
  const twoStorey = /double[- ]stor|two[- ]stor|two storey|2 storey|upstairs/.test(t);

  // Style
  const style = /modern|contemporary/.test(t) ? "modern"
    : /traditional|classic|colonial/.test(t) ? "traditional"
      : /minimal/.test(t) ? "minimalist"
        : /mediterranean|spanish/.test(t) ? "mediterranean"
          : "contemporary";
  if (style === "contemporary") assumptions.push("style: contemporary (not stated in the request)");

  // Roof, walls, materials
  const roofStated = /roof/.test(t);
  const roofPreference = /flat roof/.test(t) ? "flat" : /mono[- ]?pitch|skillion/.test(t) ? "mono" : /hip roof|\bhipped\b/.test(t) ? "hip" : "gable";
  if (!roofStated) assumptions.push("roof: gable (not stated in the request)");
  const wallsStated = /concrete block|cement block|\bblocks?\b|\bbricks?\b/.test(t);
  const wallsPreference = /concrete block|cement block|\bblocks?\b/.test(t) ? "blocks" : "bricks";
  if (!wallsStated) assumptions.push("walls: bricks (not stated in the request)");
  const roofMaterial = /concrete (roof )?tiles?/.test(t) ? "concrete_tiles" : /clay (roof )?tiles?/.test(t) ? "clay_tiles" : "metal_sheets";

  // Structured requirements and room list
  const requirements = [];
  if (openPlan) requirements.push("Open-plan kitchen, dining and living area"); else assumptions.push("layout: open-plan kitchen, dining and living area assumed (not stated)");
  if (garage) requirements.push(garage === 2 ? "Double garage" : "Single garage");
  if (closet) requirements.push("Walk-in closet in the master bedroom");
  if (/ensuite|en-suite/.test(t)) requirements.push("Ensuite bathroom for the master bedroom");
  if (pool) requirements.push("Swimming pool");
  if (entertain) requirements.push("Outdoor entertainment area");
  if (balcony) requirements.push("Balcony");
  if (/study|office/.test(t)) requirements.push("Home study / office");
  if (twoStorey) requirements.push("Two-storey layout preferred");
  if (/single[- ]stor|one[- ]level|bungalow|no stairs/.test(t)) requirements.push("Single-storey layout preferred");
  if (/natural light|daylight|sunlight/.test(t)) requirements.push("Natural lighting");
  if (/ventilation|airflow|cross[- ]ventilat/.test(t)) requirements.push("Good ventilation");
  if (/rain ?water|water harvesting/.test(t)) requirements.push("Rainwater harvesting");
  if (/inverter|battery|backup power|generator/.test(t)) requirements.push("Backup power provision");
  if (/solar (water )?(heater|geyser|hot water)/.test(t)) requirements.push("Solar water heating");
  if (/step[- ]free|wheelchair|accessible|level access/.test(t)) requirements.push("Step-free access");
  if (/\bramp\b|ramped/.test(t)) requirements.push("Access ramp");
  if (/concrete (roof )?tiles?/.test(t)) requirements.push("Concrete roof tiles");
  if (/clay (roof )?tiles?/.test(t)) requirements.push("Clay roof tiles");

  const rooms = [
    { name: "Bedrooms", type: "bed", count: Math.min(8, Math.max(1, bedsRaw === null ? 3 : bedsRaw)) },
    { name: "Bathrooms", type: "bath", count: Math.min(6, Math.max(1, bathsRaw === null ? 2 : bathsRaw)) },
    { name: "Kitchen", type: "living", count: 1 },
    { name: "Dining area", type: "living", count: 1 },
    { name: "Living area", type: "living", count: 1 },
  ];
  if (garage) rooms.push({ name: garage === 2 ? "Double garage" : "Single garage", type: "garage", count: 1 });
  if (closet) rooms.push({ name: "Walk-in closet", type: "util", count: 1 });
  if (entertain) rooms.push({ name: "Outdoor entertainment / veranda", type: "living", count: 1 });

  // Site constraints (only what the text states)
  const plotWidth = t.match(/plot\s+(?:width\s+)?(\d+(?:\.\d+)?)\s*m/);
  const plotLength = t.match(/plot\s+(?:length\s+)?(\d+(?:\.\d+)?)\s*m/);
  const faces = t.match(/faces?\s+(north|south|east|west)/);
  const slope = t.match(/(?:gently|steeply|steep|flat|sloping)\s+(?:sloping\s+)?(?:site|plot|slope)/);

  return {
    // legacy keys used by layouts.js, costing.js, summary-panel.js and edit-commands.js
    beds: Math.min(6, Math.max(1, bedsRaw === null ? 3 : bedsRaw)),
    baths: Math.min(5, Math.max(1, bathsRaw === null ? 2 : bathsRaw)),
    garage,
    pool,
    solar,
    balcony,
    closet,
    entertain,
    budget,
    loc: town.name,
    quality: qualityStated ? (/luxur|premium|high-end|top quality|upmarket/.test(t) ? "premium" : "basic") : "standard",
    // structured architectural brief additions
    style,
    roofPreference,
    roofStated,
    wallsPreference,
    openPlan,
    twoStoreyPreferred: twoStorey,
    requirements,
    rooms,
    accessibility: {
      stepFreeAccess: /step[- ]free|wheelchair|accessible|level access/.test(t),
      ramp: /\bramp\b|ramped/.test(t),
      wideDoors: /wide doors?|wheelchair/.test(t),
      singleStoreyPreferred: /single[- ]stor|one[- ]level|bungalow|no stairs/.test(t),
    },
    energy: {
      solar,
      backupPower: /inverter|battery|backup power|generator/.test(t),
      rainwaterHarvesting: /rain ?water|water harvesting/.test(t),
      solarWaterHeating: /solar (water )?(heater|geyser|hot water)/.test(t),
    },
    siteConstraints: {
      plotWidthM: plotWidth ? parseFloat(plotWidth[1]) : null,
      plotLengthM: plotLength ? parseFloat(plotLength[1]) : null,
      slope: slope ? slope[0] : null,
      frontFacing: faces ? faces[1].toUpperCase() : null,
    },
    materialsPreferences: { walls: wallsPreference, roof: roofPreference, roofMaterial, finishesTier: qualityStated ? (/luxur|premium|high-end|top quality|upmarket/.test(t) ? "premium" : /basic|affordable|low-cost|economy/.test(t) ? "basic" : "standard") : "standard" },
    assumptions,
    defaultsUsed: assumptions.map((a) => a.split(":")[0]),
    label: BRIEF_LABEL,
    aiGenerated: false,
  };
}
