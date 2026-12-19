// Hover/focus tooltips for anything with a data-tip attribute (mouse and keyboard, not touch).
import { $ } from "../../shared/dom.js";

const TIPS = {
  "#b1": "Choose a customer starting point",
  "#b2": "Choose your profession",
  "[data-th=home]": "Daylight neighbourhood view",
  "[data-th=pro]": "Night-time command centre view",
  "[data-th=arch]": "Blueprint studio view",
  "[data-th=land]": "Contour map and plot boundary view",
  "#pz": "Freeze or resume the animation",
  "#st": "Speed, time of day, build stage and effects",
};

export function initTooltips() {
  const tip = $("#tip");

  function show(e) {
    const target = e.target.closest && e.target.closest("[data-tip]");
    if (!target) return;
    tip.textContent = target.dataset.tip;
    tip.classList.add("on");
    const rect = target.getBoundingClientRect();
    const width = tip.offsetWidth;
    const top = rect.top - tip.offsetHeight - 8;
    tip.style.left = Math.max(8, Math.min(innerWidth - width - 8, rect.left + rect.width / 2 - width / 2)) + "px";
    tip.style.top = (top < 8 ? rect.bottom + 8 : top) + "px";
    target.setAttribute("aria-describedby", "tip");
  }
  const hide = () => tip.classList.remove("on");

  document.addEventListener("pointerover", (e) => {
    if (e.pointerType != "touch") show(e);
  });
  document.addEventListener("focusin", show);
  document.addEventListener("pointerout", hide);
  document.addEventListener("focusout", hide);

  Object.entries(TIPS).forEach(([selector, text]) => {
    const element = $(selector);
    if (element) element.dataset.tip = text;
  });
}
