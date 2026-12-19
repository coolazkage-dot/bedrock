// 2D floor plan, drawn as SVG from the same layout data as the 3D model.
import { $ } from "../shared/dom.js";

const SCALE = 34; // px per metre
const PADDING = 20;
const ROOM_FILL = { bed: "#c9d4dc", bath: "#b4ced6", living: "#e5dcc9", garage: "#bcc0c3", util: "#d6d3cb" };

// Long names are shortened to their first two words when the room is narrow.
const planLabel = (room, widthPx) =>
  room.name.length > 18 && widthPx < 190 ? room.name.split(" ").slice(0, 2).join(" ") : room.name;

function roomSvg(room) {
  const x = PADDING + room.x * SCALE;
  const y = PADDING + room.y * SCALE;
  const w = room.w * SCALE;
  const h = room.d * SCALE;
  const cx = x + w / 2;
  const doorW = Math.min(0.9 * SCALE, w * 0.45);
  const winW = Math.min(1.4 * SCALE, w * 0.5);
  // Indicative door gap and swing on the lower wall, and a window on the upper wall.
  const door =
    `<rect x="${cx - doorW / 2}" y="${y + h - 2.5}" width="${doorW}" height="5" fill="#fff"/>` +
    `<path d="M${cx + doorW / 2} ${y + h} A${doorW} ${doorW} 0 0 0 ${cx + doorW / 2} ${y + h - doorW}" fill="none" stroke="#12202A" stroke-width="1" stroke-dasharray="3 2"/>`;
  const windowMark =
    `<rect x="${cx - winW / 2}" y="${y - 2.5}" width="${winW}" height="5" fill="#bfe6f2" stroke="#0b6f6a" stroke-width="1.2"/>`;
  return (
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${ROOM_FILL[room.type]}" stroke="#12202A" stroke-width="2"/>` +
    windowMark + door +
    `<text x="${cx}" y="${y + h / 2 - 2}" text-anchor="middle" font-size="11" font-weight="600" fill="#12202A">${planLabel(room, w)}</text>` +
    `<text x="${cx}" y="${y + h / 2 + 12}" text-anchor="middle" font-size="10" fill="#33434D">${room.w.toFixed(1)} × ${room.d.toFixed(1)} m</text>`
  );
}

function poolSvg(layout) {
  return (
    `<rect x="${PADDING + SCALE}" y="${PADDING + (layout.depth + 1.5) * SCALE}" width="${8 * SCALE}" height="${3.5 * SCALE}" fill="#9cc8e0" stroke="#12202A" stroke-dasharray="5 3"/>` +
    `<text x="${PADDING + SCALE * 5}" y="${PADDING + (layout.depth + 3.4) * SCALE}" text-anchor="middle" font-size="11" fill="#12202A">Pool 8.0 × 3.5 m</text>`
  );
}

/** Draw one floor of the selected design into #plan. */
export function renderPlan(design, cost, floor) {
  const layout = cost.layout;
  const width = layout.width * SCALE + PADDING * 2;
  const height = (layout.depth + (design.brief.pool ? 6 : 0)) * SCALE + PADDING * 2;

  let svg = `<svg viewBox="0 0 ${width} ${height}" width="${Math.max(width, 300)}" role="img" aria-label="Floor plan">`;
  layout.rooms.filter((room) => room.floor === floor).forEach((room) => (svg += roomSvg(room)));
  if (design.brief.pool && floor === 0) svg += poolSvg(layout);

  $("#plan").innerHTML =
    svg +
    "</svg>" +
    '<div class="note">Floor area ' +
    Math.round(cost.area) +
    " m² across " +
    layout.floors +
    " floor(s). Overall " +
    layout.width +
    " × " +
    layout.depth +
    " m. Indicative door and window positions are shown; sizes are not engineered.</div>";
}
