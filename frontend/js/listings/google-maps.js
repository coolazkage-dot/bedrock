// Loads the Google Maps JavaScript API on demand. Needs your own key in config.js.

/** Resolves when Google Maps is ready. Rejects (with nothing) when no key is configured. */
export function loadGoogleMaps(apiKey) {
  return new Promise((resolve, reject) => {
    if (!apiKey) return reject();
    window.__gm = resolve; // Google calls this global when the script has loaded
    const script = document.createElement("script");
    script.src = "https://maps.googleapis.com/maps/api/js?key=" + encodeURIComponent(apiKey) + "&callback=__gm";
    script.onerror = reject;
    document.head.append(script);
  });
}

export const googleMapsLink = (l) => `https://www.google.com/maps/search/?api=1&query=${l.lat},${l.lng}`;
export const directionsLink = (l) => `https://www.google.com/maps/dir/?api=1&destination=${l.lat},${l.lng}`;
