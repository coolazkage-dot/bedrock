// The simple SVG map of Zimbabwe used by the town picker and the land map.
// It is a plain lat/lon grid over a rough bounding box, NOT real border data.
export const MAP_WIDTH = 300;
export const MAP_HEIGHT = 276;

/** Longitude -> SVG x. The box spans 25.2°E to 33.1°E. */
export const mapX = (lon) => ((lon - 25.2) / 7.9) * MAP_WIDTH;

/** Latitude (negative = south) -> SVG y. The box spans 15.6°S to 22.5°S. */
export const mapY = (lat) => ((-15.6 - lat) / 6.9) * MAP_HEIGHT;

/** The dashed frame every map starts with. */
export const MAP_FRAME = `<rect width="${MAP_WIDTH}" height="${MAP_HEIGHT}" fill="var(--acs)" stroke="var(--ln)" stroke-dasharray="4 3"/>`;
