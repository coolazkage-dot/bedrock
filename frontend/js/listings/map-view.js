// Leaflet + OpenStreetMap map with one marker per listing.
// Leaflet is loaded as a global from unpkg in listings.html (L). All functions are safe no-ops without it.
let map = null;
let layer = null;
const markers = {}; // listing id -> marker

export const isMapReady = () => map !== null;

export function createMap(container) {
  if (!window.L) return false;
  map = window.L.map(container, { scrollWheelZoom: true }).setView([-19.0, 29.8], 6);
  window.L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
  }).addTo(map);
  layer = window.L.layerGroup().addTo(map);
  return true;
}

/** Replace all markers with ones for `listings` and fit the map to them. */
export function showMarkers(listings, onSelect, contentFor) {
  if (!map) return;
  layer.clearLayers();
  Object.keys(markers).forEach((key) => delete markers[key]);
  const points = [];
  listings.forEach((l) => {
    if (typeof l.lat !== "number" || typeof l.lng !== "number") return;
    const marker = window.L.marker([l.lat, l.lng], { title: l.title, alt: l.title });
    marker.on("click", () => onSelect(l));
    if (contentFor) marker.bindPopup(contentFor(l));
    marker.addTo(layer);
    markers[l.id] = marker;
    points.push([l.lat, l.lng]);
  });
  if (points.length === 1) map.setView(points[0], 11);
  else if (points.length > 1) map.fitBounds(points, { padding: [40, 40], maxZoom: 12 });
  else map.setView([-19.0, 29.8], 6);
}

/** Pan to a listing, zoom in and open its marker popup. */
export function focusMarker(listing, content) {
  if (!map || !markers[listing.id]) return;
  map.setView([listing.lat, listing.lng], Math.max(map.getZoom(), 12));
  const marker = markers[listing.id];
  if (content) marker.bindPopup(content);
  marker.openPopup();
}

export function invalidate() {
  if (map) map.invalidateSize();
}
