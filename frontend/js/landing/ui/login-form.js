// Log in. DEMO ONLY: it checks the fields, then explains that nobody was signed in.
// The app screens are not connected to the API yet (see README "Not built yet").
import { $ } from "../../shared/dom.js";
import { DASHBOARDS_URL } from "../choices.js";
import { closeDialog, showResult } from "./account-dialog.js";

export const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function initLoginForm() {
  $("#lgf").onsubmit = (e) => {
    e.preventDefault();
    const email = $("#em").value.trim();
    const password = $("#pw").value;
    const error = $("#er");

    if (!EMAIL_PATTERN.test(email)) {
      error.textContent = "Enter a valid email address, for example name@example.com.";
      $("#em").focus();
      return;
    }
    if (password.length < 8) {
      error.textContent = "Enter your password.";
      $("#pw").focus();
      return;
    }
    error.textContent = "";
    $("#pw").value = "";

    const message = document.createElement("p");
    message.textContent =
      "This landing scene is only a demo login. Sign in on the BEDROCK account page to use your real account, projects and BEDROCK SUPPLY.";
    const link = document.createElement("a");
    link.href = "login.html?next=supply.html";
    link.textContent = "Go to the BEDROCK sign-in page";
    const demo = document.createElement("a");
    demo.href = DASHBOARDS_URL;
    demo.target = "_blank";
    demo.rel = "noopener";
    demo.textContent = "Open the demo dashboards with sample accounts";
    demo.style.display = "block";
    demo.style.marginTop = "8px";
    const close = document.createElement("button");
    close.textContent = "Close";
    close.style.marginTop = "12px";
    close.onclick = closeDialog;
    showResult(message, link, demo, document.createElement("br"), close);
    close.focus();
  };
}
