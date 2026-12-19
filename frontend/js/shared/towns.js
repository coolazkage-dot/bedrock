// The towns the prototype knows about.
//   region:     climate group, used for site guidance (see architect/site-guidance.js)
//   costFactor: SAMPLE location multiplier for the cost estimate (Harare = 1)
export const TOWNS = [
  { name: "Harare", lat: -17.83, lon: 31.05, region: "high", costFactor: 1 },
  { name: "Bulawayo", lat: -20.15, lon: 28.58, region: "dry", costFactor: 0.97 },
  { name: "Gweru", lat: -19.45, lon: 29.82, region: "high", costFactor: 0.96 },
  { name: "Mutare", lat: -18.97, lon: 32.67, region: "east", costFactor: 0.95 },
  { name: "Masvingo", lat: -20.07, lon: 30.83, region: "dry", costFactor: 0.96 },
  { name: "Kwekwe", lat: -18.93, lon: 29.81, region: "high", costFactor: 0.96 },
  { name: "Chinhoyi", lat: -17.36, lon: 30.2, region: "high", costFactor: 0.98 },
  { name: "Marondera", lat: -18.19, lon: 31.55, region: "high", costFactor: 0.98 },
  { name: "Bindura", lat: -17.3, lon: 31.33, region: "high", costFactor: 0.98 },
  { name: "Victoria Falls", lat: -17.93, lon: 25.84, region: "hot", costFactor: 1.08 },
  { name: "Kariba", lat: -16.52, lon: 28.8, region: "hot", costFactor: 1.06 },
  { name: "Gwanda", lat: -20.94, lon: 29, region: "dry", costFactor: 1 },
  { name: "Beitbridge", lat: -22.22, lon: 30, region: "hot", costFactor: 1.04 },
];

export const TOWN_NAMES = TOWNS.map((town) => town.name);

export const findTown = (name) => TOWNS.find((town) => town.name === name);
