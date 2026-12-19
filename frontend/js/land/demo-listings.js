// DEMO land listings: 4 per town for 6 towns. None is a real property.
import { findTown } from "../shared/towns.js";
import { LAND_TYPES } from "./store.js";

const DEMO_TOWNS = ["Harare", "Bulawayo", "Gweru", "Mutare", "Masvingo", "Victoria Falls"];

// [type index, serviced (1/0), base price, base size m²]; each town scales these up a little.
const DEMO_PLOTS = [
  [0, 1, 15000, 600],
  [1, 0, 9000, 1800],
  [3, 0, 60000, 200000],
  [2, 1, 120000, 4000],
];
const PRICE_STEP = [2500, 1500, 8000, 10000];
const SIZE_STEP = [80, 150, 20000, 300];

export function buildDemoListings() {
  const listings = [];
  let id = 0;
  DEMO_TOWNS.forEach((townName, k) => {
    const town = findTown(townName);
    DEMO_PLOTS.forEach(([typeIndex, serviced, price, size], j) => {
      listings.push({
        id: "d" + id++,
        title: "DEMO " + LAND_TYPES[typeIndex] + " land near " + townName,
        town: townName,
        cat: LAND_TYPES[typeIndex],
        svc: !!serviced,
        price: price + k * PRICE_STEP[j],
        size: size + k * SIZE_STEP[j],
        lat: town.lat + 0.02 * ((j % 3) - 1),
        lon: town.lon + 0.02 * (((j + k) % 3) - 1),
        demo: true,
      });
    });
  });
  return listings;
}
