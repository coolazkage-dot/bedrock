// Interactive 3D model (Three.js r128, loaded as a global from index.html).
// The model is a parametric room-box model, not BIM.
import { $ } from "../shared/dom.js";

const FLOOR_HEIGHT = 3.1; // storey-to-storey, m
const WALL_HEIGHT = 2.8;
const CUTAWAY_WALL_HEIGHT = 1.1;

const FLOOR_COLOUR = { bed: 0xb9a68c, bath: 0x9fb9c2, living: 0xc9bda4, garage: 0x8f9396, util: 0xb8b3a6 };

// ---- scene and camera state (module-private)
let renderer, scene, camera, modelGroup;
let azimuth = 0.4; // radians around the house
let elevation = 0.3; // radians above the horizon
let distance = 30; // metres from the target
const target = new THREE.Vector3(8, 1.5, 6);

const material = (color, options) =>
  new THREE.MeshStandardMaterial(Object.assign({ color, roughness: 0.85 }, options || {}));

function addBox(w, h, d, x, y, z, mat, parent) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  mesh.position.set(x, y, z);
  mesh.castShadow = mesh.receiveShadow = true;
  (parent || modelGroup).add(mesh);
  return mesh;
}

// ---------------------------------------------------------------- setup
export function initViewer() {
  const canvas = $("#cv");
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.shadowMap.enabled = true;
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(45, 1, 0.1, 300);
  addLights();
  modelGroup = new THREE.Group();
  scene.add(modelGroup);

  bindCameraControls(canvas);
  keepSizedToViewport();
  startRenderLoop();
}

function addLights() {
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a9aa5, 0.8));
  const sun = new THREE.DirectionalLight(0xffffff, 0.9);
  sun.position.set(20, 30, 25);
  sun.castShadow = true;
  sun.shadow.camera.left = sun.shadow.camera.bottom = -30;
  sun.shadow.camera.right = sun.shadow.camera.top = 30;
  scene.add(sun);
}

/** Drag = rotate, right-drag or shift-drag = pan, wheel/pinch = zoom. */
function bindCameraControls(canvas) {
  let lastPointer = null;
  let panning = false;

  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("pointerdown", (e) => {
    lastPointer = [e.clientX, e.clientY];
    panning = e.button == 2 || e.shiftKey;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointerup", () => (lastPointer = null));
  canvas.addEventListener("pointermove", (e) => {
    if (!lastPointer) return;
    const dx = e.clientX - lastPointer[0];
    const dy = e.clientY - lastPointer[1];
    lastPointer = [e.clientX, e.clientY];
    if (panning) {
      const k = distance * 0.0015;
      target.x -= Math.cos(azimuth) * dx * k;
      target.z += Math.sin(azimuth) * dx * k;
      target.y = Math.max(0, target.y + dy * k);
    } else {
      azimuth -= dx * 0.006;
      elevation = Math.min(1.5, Math.max(0.05, elevation + dy * 0.005));
    }
  });
  canvas.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      distance = Math.min(90, Math.max(6, distance * (1 + e.deltaY * 0.001)));
    },
    { passive: false },
  );
}

function keepSizedToViewport() {
  new ResizeObserver(() => {
    const w = $("#vp").clientWidth;
    const h = $("#vp").clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }).observe($("#vp"));
}

function startRenderLoop() {
  (function loop() {
    camera.position.set(
      target.x + distance * Math.sin(azimuth) * Math.cos(elevation),
      target.y + distance * Math.sin(elevation),
      target.z + distance * Math.cos(azimuth) * Math.cos(elevation),
    );
    camera.lookAt(target);
    renderer.render(scene, camera);
    requestAnimationFrame(loop);
  })();
}

// ---------------------------------------------------------------- camera presets
// azimuth/elevation in radians; distance is a multiple of the house's longest side.
const CAMERA_PRESETS = {
  front: { azimuth: 0.35, elevation: 0.25, distance: 1.9 },
  rear: { azimuth: Math.PI + 0.4, elevation: 0.25, distance: 1.9 },
  aerial: { azimuth: 0.8, elevation: 0.7, distance: 2 },
  top: { azimuth: 0, elevation: 1.5, distance: 2 },
  cut: { azimuth: 0.2, elevation: 1.1, distance: 1.5 },
};

/** Aim the camera at the house. `name` is front | rear | aerial | top | cut. */
export function pointCamera(name, layout) {
  target.set(layout.width / 2, 1.5, layout.depth / 2);
  const longestSide = Math.max(layout.width, layout.depth);
  const preset = CAMERA_PRESETS[name];
  if (!preset) return;
  azimuth = preset.azimuth;
  elevation = preset.elevation;
  distance = longestSide * preset.distance;
}

// ---------------------------------------------------------------- building the model
/** Rebuild the whole model for a design. `cutaway` lowers the walls and hides the roof. */
export function buildModel(design, cost, cutaway) {
  while (modelGroup.children.length) modelGroup.remove(modelGroup.children[0]);

  const layout = cost.layout;
  const ctx = {
    width: layout.width,
    depth: layout.depth,
    cutaway,
    wallHeight: cutaway ? CUTAWAY_WALL_HEIGHT : WALL_HEIGHT,
    wallMat: material(design.concept.wall),
    darkMat: material(0x3d4a52),
    glassMat: material(0x86b4c9, { transparent: true, opacity: 0.55, roughness: 0.2 }),
  };

  scene.background = new THREE.Color(
    getComputedStyle(document.documentElement).getPropertyValue("--bg").trim() || "#eef1f2",
  );

  addBox(120, 0.1, 120, ctx.width / 2, -0.06, ctx.depth / 2, material(0x9fb09a)); // ground
  layout.rooms.forEach((room) => addRoom(room, ctx));
  addRoof(design, cost, layout, ctx);
  addOutdoors(design, ctx);
}

function addRoom(room, ctx) {
  const { width, depth, cutaway, wallHeight, wallMat, darkMat, glassMat } = ctx;
  const y0 = room.floor * FLOOR_HEIGHT;
  const cx = room.x + room.w / 2;
  const cz = room.y + room.d / 2;

  // floor slab
  addBox(room.w, 0.2, room.d, cx, y0, cz, material(FLOOR_COLOUR[room.type]));

  // four walls: [x, z, length along x, length along z]
  [
    [cx, room.y, room.w, 0],
    [cx, room.y + room.d, room.w, 0],
    [room.x, cz, 0, room.d],
    [room.x + room.w, cz, 0, room.d],
  ].forEach(([x, z, w, d]) => addBox(w || 0.2, wallHeight, d || 0.2, x, y0 + wallHeight / 2 + 0.1, z, wallMat));

  // which sides of the room are on the outside of the house?
  const backEdge = room.y < 0.01;
  const frontEdge = Math.abs(room.y + room.d - depth) < 0.01;
  const leftEdge = room.x < 0.01;
  const rightEdge = Math.abs(room.x + room.w - width) < 0.01;

  const isGarage = room.type === "garage";
  const isOpenPlan = room.name.startsWith("Open");

  if (!isGarage && !cutaway) {
    const winW = Math.min(room.w * 0.6, 3.6);
    const winD = Math.min(room.d * 0.6, 3.6);
    const winY = y0 + 1.6;
    if (backEdge) addBox(winW, 1.2, 0.3, cx, winY, room.y, glassMat);
    if (frontEdge) addBox(winW, 1.2, 0.3, cx, winY, room.y + room.d, glassMat);
    if (leftEdge) addBox(0.3, 1.2, winD, room.x, winY, cz, glassMat);
    if (rightEdge) addBox(0.3, 1.2, winD, room.x + room.w, winY, cz, glassMat);
  }
  if (isGarage && frontEdge && !cutaway) {
    addBox(room.w - 0.8, 2.2, 0.15, cx, y0 + 1.2, room.y + room.d + 0.02, material(0x8d949a)); // garage door
  }
  if ((isOpenPlan || room.name.startsWith("Entrance")) && frontEdge && room.floor === 0 && !cutaway) {
    addBox(1, 2.1, 0.3, room.x + 1.2, y0 + 1.15, room.y + room.d, darkMat); // front door
  }

  addFurniture(room, { y0, cx, cz, isOpenPlan });
}

function addFurniture(room, { y0, cx, cz, isOpenPlan }) {
  if (room.type === "bed") addBox(1.6, 0.45, 2, cx, y0 + 0.4, cz, material(0xf0ede6)); // bed
  if (room.type === "bath") addBox(1.5, 0.5, 0.7, room.x + room.w - 1, y0 + 0.35, room.y + 0.5, material(0xffffff)); // bath
  if (isOpenPlan || room.name === "Lounge") {
    addBox(2.2, 0.5, 0.9, room.x + 1.6, y0 + 0.35, room.y + room.d - 1.2, material(0x5c6b73)); // sofa
  }
  if (isOpenPlan || room.name.startsWith("Kitchen")) {
    addBox(Math.min(room.w - 1, 4.5), 0.9, 0.6, cx, y0 + 0.65, room.y + 0.5, material(0x6b5d4f)); // counter
    addBox(1.8, 0.1, 0.9, cx, y0 + 0.8, cz + 0.4, material(0x8a6f4d)); // table
  }
}

function addRoof(design, cost, layout, ctx) {
  const { width, depth, cutaway, glassMat, darkMat } = ctx;
  const roofTop = layout.floors * FLOOR_HEIGHT + (cutaway ? -1.7 : 0);
  const roof = new THREE.Group();
  modelGroup.add(roof);
  roof.visible = !cutaway;
  const roofMat = material(0x4a555b);

  let slab;
  if (design.roof === "flat") {
    slab = addBox(width + 1, 0.3, depth + 1, width / 2, roofTop + 0.15, depth / 2, roofMat, roof);
  } else if (design.roof === "mono") {
    const rise = 1.2;
    const angle = Math.atan2(rise, depth + 1);
    slab = addBox(
      width + 1,
      0.25,
      Math.hypot(depth + 1, rise),
      width / 2,
      roofTop + rise / 2,
      depth / 2,
      roofMat,
      roof,
    );
    slab.rotation.x = -angle;
  } else {
    // gable: two slopes meeting at the ridge
    const rise = 1.8;
    const angle = Math.atan2(rise, depth / 2 + 0.5);
    const slope = Math.hypot(depth / 2 + 0.5, rise);
    slab = addBox(width + 1, 0.25, slope, width / 2, roofTop + rise / 2, (depth / 2 - 0.5) / 2, roofMat, roof);
    slab.rotation.x = -angle;
    const back = addBox(
      width + 1,
      0.25,
      slope,
      width / 2,
      roofTop + rise / 2,
      depth - (depth / 2 + 0.5) / 2 + 0.25,
      roofMat,
      roof,
    );
    back.rotation.x = angle;
  }

  if (design.brief.solar && slab) addSolarPanels(slab, width);

  if (cost.balcony) {
    addBox(5, 0.2, 1.6, width / 2, 3.1, depth + 0.8, material(0xb9b5ab));
    addBox(5, 0.9, 0.05, width / 2, 3.65, depth + 1.58, glassMat);
  }
  if (layout.rooms.some((r) => r.name === "Lounge") && !cutaway) addVeranda(roofMat, darkMat, roof, width, depth);
}

function addSolarPanels(slab, width) {
  const columns = Math.max(2, Math.floor((width - 1) / 1.8));
  const rows = 2;
  for (let i = 0; i < columns; i++) {
    for (let j = 0; j < rows; j++) {
      const panel = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.06, 1), material(0x1b3a6b, { roughness: 0.3 }));
      panel.position.set((i - (columns - 1) / 2) * 1.8, 0.18, (j - 0.5) * 1.15);
      slab.add(panel);
    }
  }
}

/** Covered veranda along the front of the Wing House. */
function addVeranda(roofMat, darkMat, roof, width, depth) {
  addBox(width - 4.6, 0.2, 1.8, 4.6 + (width - 4.6) / 2, 2.9, depth + 0.9, roofMat, roof);
  [4.8, width - 0.2].forEach((x) => addBox(0.15, 2.8, 0.15, x, 1.5, depth + 1.7, darkMat, roof));
}

function addOutdoors(design, ctx) {
  const { width, depth } = ctx;
  if (design.brief.pool) {
    addBox(
      8,
      0.12,
      3.5,
      5,
      0.04,
      depth + 3.5,
      material(0x4fa3d1, { transparent: true, opacity: 0.85, roughness: 0.1 }),
    );
    addBox(9.4, 0.08, 4.9, 5, 0.0, depth + 3.5, material(0xbfb8aa)); // pool deck
  }
  if (design.brief.entertain) {
    addBox(4, 0.1, 3, width - 2.5, 0.03, depth + 3.5, material(0xa49884)); // patio
    addBox(1.4, 0.1, 1.4, width - 2.5, 0.5, depth + 3.5, material(0x6b5d4f)); // braai
  }
  [
    [-3, depth + 2],
    [width + 3, -3],
    [width + 4, depth + 4],
  ].forEach(([x, z]) => {
    addBox(0.3, 2, 0.3, x, 1, z, material(0x5b4a3a)); // trunk
    const crown = new THREE.Mesh(new THREE.SphereGeometry(1.6, 12, 10), material(0x4f7a4c));
    crown.position.set(x, 3.2, z);
    modelGroup.add(crown);
  });
}
