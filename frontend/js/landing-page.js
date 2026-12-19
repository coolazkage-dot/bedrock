// Entry point for landing.html: the animated background plus the buttons, panels and dialogs on top of it.
import { $ } from "./shared/dom.js";
import { openSheet } from "./landing/ui/choice-sheet.js";
import { initAccountDialog } from "./landing/ui/account-dialog.js";
import { initContextMenu } from "./landing/ui/context-menu.js";
import { initKeyboard } from "./landing/ui/keyboard.js";
import { initLoginForm } from "./landing/ui/login-form.js";
import { initMagnetButton } from "./landing/ui/magnet-button.js";
import { initPauseButton } from "./landing/ui/pause-button.js";
import { initSettingsPanel } from "./landing/ui/settings-panel.js";
import { initSignUpForm } from "./landing/ui/signup-form.js";
import { initTooltips } from "./landing/ui/tooltips.js";
import { resize, setTheme, startLoop, trackPointer } from "./landing/scene/animation.js";

// hero buttons and the background switcher
$("#b1").onclick = () => openSheet("home");
$("#b2").onclick = () => openSheet("pro");
document.querySelectorAll("[data-th]").forEach((button) => (button.onclick = () => setTheme(button.dataset.th)));

trackPointer();
initTooltips();
initSettingsPanel();
initContextMenu();
initKeyboard();
initMagnetButton();
initAccountDialog();
initLoginForm();
initSignUpForm();
initPauseButton();

addEventListener("resize", resize);
resize();
startLoop();
