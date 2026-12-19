// Entry point for index.html (BEDROCK Architect + Land).
import { initArchitect, render, usePlot } from "./architect/controller.js";
import { initHeaderAnimationToggle } from "./header-animation.js";
import { initLand } from "./land/land-tab.js";
import { initTabs, showTab } from "./tabs.js";

initTabs();
initHeaderAnimationToggle();
initArchitect();

initLand({
  // "Use this plot in Architect" on a land listing
  onUsePlot(listing) {
    usePlot(listing.town, listing.size);
    showTab("architect");
    render();
    window.scrollTo(0, 0);
  },
});

// Plot sent over from BEDROCK Land (listings.html) through sessionStorage.
try {
  const raw = sessionStorage.getItem("bedrock.plot");
  if (raw) {
    sessionStorage.removeItem("bedrock.plot");
    const plot = JSON.parse(raw);
    if (plot && plot.town) {
      usePlot(plot.town, Number(plot.size_m2) || null);
      showTab("architect");
      render();
      const site = document.querySelector("#site");
      if (site && plot.title) site.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }
} catch { /* ignore malformed storage */ }
