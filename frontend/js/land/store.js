// State for the Land tab.
export const LAND_TYPES = ["residential", "commercial", "industrial", "agricultural", "mixed-use"];

export const landState = {
  listings: [], // DEMO listings plus anything typed in this session
  saved: new Set(), // ids the user has hearted
  compare: [], // up to three ids picked for side-by-side comparison
};
