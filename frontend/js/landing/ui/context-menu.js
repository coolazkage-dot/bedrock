// Right-click (or press-and-hold on touch) quick actions.
import { $ } from "../../shared/dom.js";
import { setTheme } from "../scene/animation.js";
import { scene } from "../scene/state.js";
import { closeSettings, resetSettings, restartConstruction } from "./settings-panel.js";

const menu = () => $("#cm");

export const closeContextMenu = () => menu().classList.remove("on");
export const isContextMenuOpen = () => menu().classList.contains("on");

function openContextMenu(x, y) {
  const cm = menu();
  cm.replaceChildren();
  const items = [
    ["Restart construction", restartConstruction],
    [scene.paused ? "Play animation" : "Pause animation", () => $("#pz").click()],
    null, // divider
    ["Customer background", () => setTheme("home")],
    ["Professional background", () => setTheme("pro")],
    ["Architect studio background", () => setTheme("arch")],
    ["Land background", () => setTheme("land")],
    null,
    ["Reset scene settings", resetSettings],
  ];
  items.forEach((item) => {
    if (!item) {
      cm.append(document.createElement("hr"));
      return;
    }
    const button = document.createElement("button");
    button.textContent = item[0];
    button.setAttribute("role", "menuitem");
    button.onclick = () => {
      closeContextMenu();
      item[1]();
    };
    cm.append(button);
  });
  cm.classList.add("on");
  cm.style.left = Math.max(8, Math.min(x, innerWidth - cm.offsetWidth - 8)) + "px";
  cm.style.top = Math.max(8, Math.min(y, innerHeight - cm.offsetHeight - 8)) + "px";
  cm.querySelector("button").focus();
}

/** Up/Down arrows move between menu items. */
export function moveInContextMenu(e) {
  e.preventDefault();
  const buttons = [...menu().querySelectorAll("button")];
  const i = buttons.indexOf(document.activeElement);
  buttons[(i + (e.key == "ArrowDown" ? 1 : -1) + buttons.length) % buttons.length].focus();
}

// Clicks on these keep their normal behaviour instead of opening the menu.
const isInteractive = (target) => target.closest && target.closest(".ctl,.sheet,.pop,#cm,button,a,input");

export function initContextMenu() {
  addEventListener("contextmenu", (e) => {
    if (isInteractive(e.target)) return;
    e.preventDefault();
    openContextMenu(e.clientX || innerWidth / 2, e.clientY || innerHeight / 2);
  });

  // press and hold (600 ms) on touch screens
  let holdTimer = null;
  let startX = 0;
  let startY = 0;
  addEventListener("pointerdown", (e) => {
    if (e.pointerType == "touch" && !isInteractive(e.target)) {
      startX = e.clientX;
      startY = e.clientY;
      holdTimer = setTimeout(() => openContextMenu(startX, startY), 600);
    }
    if (!menu().contains(e.target)) closeContextMenu();
    if (!$("#pop").contains(e.target) && !$("#st").contains(e.target)) closeSettings();
  });
  addEventListener("pointermove", (e) => {
    if (holdTimer && Math.hypot(e.clientX - startX, e.clientY - startY) > 12) {
      clearTimeout(holdTimer);
      holdTimer = null;
    }
  });
  ["pointerup", "pointercancel"].forEach((name) =>
    addEventListener(name, () => {
      clearTimeout(holdTimer);
      holdTimer = null;
    }),
  );
}
