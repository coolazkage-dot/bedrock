// The dialog frame shared by "Log in" and "Create account": open/close, which form shows, focus handling.
import { $ } from "../../shared/dom.js";
import { closeSheet } from "./choice-sheet.js";

const TITLES = { login: "Log in to BEDROCK", signup: "Create your BEDROCK account" };
const FIRST_FIELD = { login: "#em", signup: "#su-em" };
let lastFocus = null;

export const isDialogOpen = () => $("#dlg").classList.contains("on");

/** Show one of the two forms and clear any old error. */
export function showMode(mode) {
  $("#lgr").hidden = true;
  $("#lgf").hidden = mode != "login";
  $("#suf").hidden = mode != "signup";
  $("#dt").textContent = TITLES[mode];
  $("#er").textContent = "";
  $("#su-er").textContent = "";
  $(FIRST_FIELD[mode]).focus();
}

export function openDialog(mode) {
  lastFocus = document.activeElement;
  $("#sbg").classList.add("on");
  $("#dlg").classList.add("on");
  showMode(mode);
}

export function closeDialog() {
  if (!isDialogOpen()) return;
  $("#dlg").classList.remove("on");
  if (!$("#sheet").classList.contains("on")) $("#sbg").classList.remove("on");
  ["#pw", "#su-pw", "#su-pw2"].forEach((selector) => ($(selector).value = ""));
  if (lastFocus) lastFocus.focus();
}

/** Replace the forms with a message (and optional extra buttons). */
export function showResult(...nodes) {
  $("#lgf").hidden = true;
  $("#suf").hidden = true;
  const result = $("#lgr");
  result.hidden = false;
  result.replaceChildren(...nodes);
}

export function initAccountDialog() {
  $("#lg").onclick = () => openDialog("login");
  $("#su").onclick = () => openDialog("signup");
  $("#lgc").onclick = closeDialog;
  $("#suc").onclick = closeDialog;
  $("#to-su").onclick = () => showMode("signup");
  $("#to-lg").onclick = () => showMode("login");
  $("#sbg").onclick = () => {
    closeSheet();
    closeDialog();
  };

  addEventListener("keydown", (e) => {
    if (!isDialogOpen()) return;
    if (e.key == "Escape") closeDialog();
    if (e.key == "Tab") {
      // keep Tab inside the dialog
      const focusable = [...$("#dlg").querySelectorAll("input,select,button,a")].filter((x) => x.offsetParent !== null);
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (e.shiftKey && document.activeElement == first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement == last) {
        e.preventDefault();
        first.focus();
      }
    }
  });
}
