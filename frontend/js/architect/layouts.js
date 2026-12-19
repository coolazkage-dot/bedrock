// Procedural floor plans. Each layout turns the brief into rooms placed on a metre grid.
//
//   room: { name, type, floor, x, y, w, d }   (x/y = top-left corner, w/d = width/depth in m)
//   type: 'bed' | 'bath' | 'living' | 'garage' | 'util'
//   layout: { rooms, width, depth, floors }   (width/depth = overall footprint in m)
//
// The 3D model, the 2D plan and the cost estimate are all generated from this same data.

const room = (name, type, floor, x, y, w, d) => ({ name, type, floor, x, y, w, d });

const garageWidth = (brief) => (brief.garage === 2 ? 6.2 : brief.garage ? 3.4 : 0);
const garageName = (brief) => (brief.garage === 2 ? "Double garage" : "Garage");
const masterName = (brief) => (brief.closet ? "Master + walk-in" : "Master bedroom");

/** Concept A: one storey. Bedrooms side by side along the back, living and garage in front. */
export function linearLayout(brief) {
  const rooms = [];
  let x = 0;
  const addBackRoom = (name, type, w) => {
    rooms.push(room(name, type, 0, x, 0, w, 5.5));
    x += w;
  };

  addBackRoom(masterName(brief), "bed", 5.2);
  addBackRoom("Ensuite", "bath", 2.4);
  for (let i = 2; i <= brief.beds; i++) addBackRoom("Bedroom " + i, "bed", 3.8);
  for (let i = 2; i <= brief.baths; i++) addBackRoom("Bath " + i, "bath", 2.4);

  const width = Math.max(x, 14);
  const garageW = garageWidth(brief);
  rooms.push(room("Open-plan living, kitchen & dining", "living", 0, 0, 5.5, width - garageW, 6.5));
  if (garageW) rooms.push(room(garageName(brief), "garage", 0, width - garageW, 5.5, garageW, 6.5));
  if (x < width) rooms.push(room("Store", "util", 0, x, 0, width - x, 5.5));
  return { rooms, width, depth: 12, floors: 1 };
}

/** Concept B: two storeys. Living and garage downstairs, all bedrooms upstairs. */
export function stackedLayout(brief) {
  const width = 12;
  const rooms = [];
  const garageW = garageWidth(brief);
  const livingW = width - garageW - 2.4;

  rooms.push(
    room("Open-plan living, kitchen & dining", "living", 0, 0, 0, livingW, 9),
    room("Guest WC & store", "bath", 0, livingW, 0, 2.4, 9),
  );
  if (garageW) rooms.push(room(garageName(brief), "garage", 0, width - garageW, 0, garageW, 9));

  // Upper floor: two rows of rooms sharing the width equally.
  const upstairs = [
    [masterName(brief), "bed"],
    ["Ensuite", "bath"],
  ];
  for (let i = 2; i <= brief.beds; i++) upstairs.push(["Bedroom " + i, "bed"]);
  for (let i = 3; i <= brief.baths; i++) upstairs.push(["Bath " + i, "bath"]);

  const columns = Math.ceil(upstairs.length / 2);
  const w = width / columns;
  upstairs.forEach(([name, type], i) => {
    const column = i < columns ? i : i - columns;
    const y = i < columns ? 0 : 4.5;
    rooms.push(room(name, type, 1, column * w, y, w, 4.5));
  });
  return { rooms, width, depth: 9, floors: 2 };
}

/** Concept C: one storey. Bedroom wing down the left, open living zone beside it. */
export function wingLayout(brief) {
  const rooms = [];
  let y = 0;
  const addWingRoom = (name, type, d) => {
    rooms.push(room(name, type, 0, 0, y, 4.6, d));
    y += d;
  };

  addWingRoom(masterName(brief), "bed", 4.2);
  addWingRoom("Ensuite", "bath", 2.4);
  for (let i = 2; i <= brief.beds; i++) addWingRoom("Bedroom " + i, "bed", 3.6);
  for (let i = 2; i <= brief.baths; i++) addWingRoom("Bath " + i, "bath", 2.4);

  const depth = Math.max(y, 13.5);
  const width = 16;
  const garageW = garageWidth(brief);
  const loungeDepth = depth - 10.5;

  if (y < depth) rooms.push(room("Store", "util", 0, 0, y, 4.6, depth - y));
  rooms.push(
    room("Lounge", "living", 0, 4.6, 0, width - 4.6, loungeDepth),
    room("Kitchen & dining", "living", 0, 4.6, loungeDepth, width - 4.6, 4.5),
  );
  if (width - 4.6 - garageW > 0.5) {
    rooms.push(room("Entrance & utility", "util", 0, 4.6, loungeDepth + 4.5, width - 4.6 - garageW, 6));
  }
  if (garageW) rooms.push(room(garageName(brief), "garage", 0, width - garageW, loungeDepth + 4.5, garageW, 6));
  return { rooms, width, depth, floors: 1 };
}
