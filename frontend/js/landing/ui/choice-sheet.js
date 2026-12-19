// The bottom sheet opened by "Explore BEDROCK" / "Enter professional workspace".
import { $ } from "../../shared/dom.js";
import { setTheme } from "../scene/animation.js";
import { SHEETS } from "../choices.js";

let lastFocus = null;

/** Switch the background and show where the choice leads. */
function showChoice(theme, text, href) {
  setTheme(theme);
  const box = $("#go");
  box.hidden = false;
  box.textContent = "";
  box.append(text + " ");
  const link = document.createElement("a");
  link.href = href;
  link.target = "_blank";
  link.rel = "noopener";
  link.textContent = "Open the demo";
  box.append(link, ". In the full app you would arrive in your own signed-in workspace.");
}

export function openSheet(key) {
  lastFocus = document.activeElement;
  const data = SHEETS[key];
  const sheet = $("#sheet");
  sheet.replaceChildren();

  const title = document.createElement("h2");
  title.textContent = data.title;
  const subtitle = document.createElement("p");
  subtitle.textContent = data.subtitle;
  sheet.append(title, subtitle);

  data.options.forEach(([name, sub, theme, message, href]) => {
    const button = document.createElement("button");
    button.append(name);
    const small = document.createElement("small");
    small.textContent = sub;
    button.append(small);
    button.onclick = () => {
      closeSheet();
      showChoice(theme, "You chose \u201c" + name + "\u201d. " + message, href);
    };
    sheet.append(button);
  });

  const cancel = document.createElement("button");
  cancel.textContent = "Cancel";
  cancel.className = "cancel";
  cancel.onclick = closeSheet;
  sheet.append(cancel);

  $("#sbg").classList.add("on");
  sheet.classList.add("on");
  sheet.setAttribute("aria-hidden", "false");
  sheet.querySelector("button").focus();
}

export function closeSheet() {
  $("#sbg").classList.remove("on");
  $("#sheet").classList.remove("on");
  $("#sheet").setAttribute("aria-hidden", "true");
  if (lastFocus) lastFocus.focus();
}

export const isSheetOpen = () => $("#sheet").classList.contains("on");

/** Keep Tab inside the sheet while it is open. */
export function trapFocusInSheet(e) {
  const buttons = [...$("#sheet").querySelectorAll("button")];
  const first = buttons[0];
  const last = buttons[buttons.length - 1];
  if (e.shiftKey && document.activeElement == first) {
    e.preventDefault();
    last.focus();
  } else if (!e.shiftKey && document.activeElement == last) {
    e.preventDefault();
    first.focus();
  }
}
