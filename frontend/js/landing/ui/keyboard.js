// Page-wide keyboard behaviour: Escape closes things, Tab stays in the sheet, arrows move in the menu.
import { closeContextMenu, isContextMenuOpen, moveInContextMenu } from "./context-menu.js";
import { closeSheet, isSheetOpen, trapFocusInSheet } from "./choice-sheet.js";
import { closeSettings } from "./settings-panel.js";

export function initKeyboard() {
  addEventListener("keydown", (e) => {
    const sheetOpen = isSheetOpen();
    if (e.key == "Escape") {
      if (sheetOpen) closeSheet();
      closeContextMenu();
      closeSettings();
      return;
    }
    if (e.key == "Tab" && sheetOpen) trapFocusInSheet(e);
    if ((e.key == "ArrowDown" || e.key == "ArrowUp") && isContextMenuOpen()) moveInContextMenu(e);
  });
}
