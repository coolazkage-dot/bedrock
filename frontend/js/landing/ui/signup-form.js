// Create an account: validates the form, then calls the backend's POST /auth/register.
import { $, el } from "../../shared/dom.js";
import { errorMessage, postJson } from "../../shared/api.js";
import { CATEGORY_LABEL } from "../../shared/categories.js";
import { closeDialog, showMode, showResult } from "./account-dialog.js";
import { EMAIL_PATTERN } from "./login-form.js";

/** What the backend expects (see backend/bedrock/schemas.py Registration). */
function registrationBody(email, password) {
  if ($("#su-type").value == "professional") {
    return { email, password, workspace: "professional", category: $("#su-cat").value };
  }
  return { email, password, workspace: "customer", role: "homeowner" };
}

/** Returns an error sentence, or "" when the form is fine. */
function validate(email, password, confirm) {
  if (!EMAIL_PATTERN.test(email)) return ["Enter a valid email address, for example name@example.com.", "#su-em"];
  if (password.length < 12) return ["Use at least 12 characters.", "#su-pw"];
  if (password.length > 128) return ["Passwords have at most 128 characters.", "#su-pw"];
  if (password != confirm) return ["The two passwords do not match.", "#su-pw2"];
  return ["", null];
}

function showSuccess(email) {
  const login = el("button", "Go to log in");
  login.style.marginTop = "12px";
  login.onclick = () => {
    showMode("login");
    $("#em").value = email;
    $("#pw").focus();
  };
  const close = el("button", "Close");
  close.style.margin = "12px 0 0 8px";
  close.onclick = closeDialog;
  showResult(
    el("p", "Account created for " + email + "."),
    el(
      "p",
      "Your account is saved in the backend. For the full sign-up (several account types, username, terms), use the dedicated account page.",
      "note",
    ),
    el("a", { href: "signup.html", style: "display:inline-block;margin-top:12px" }, "Open the full sign-up page"),
    document.createElement("br"),
    login,
    close,
  );
  login.focus();
}

async function submit(e) {
  e.preventDefault();
  const email = $("#su-em").value.trim();
  const password = $("#su-pw").value;
  const error = $("#su-er");

  const [problem, field] = validate(email, password, $("#su-pw2").value);
  if (problem) {
    error.textContent = problem;
    $(field).focus();
    return;
  }
  error.textContent = "";

  const button = $("#su-go");
  button.disabled = true;
  try {
    const { ok, status, data } = await postJson("/auth/register", registrationBody(email, password));
    if (ok) {
      ["#su-pw", "#su-pw2"].forEach((selector) => ($(selector).value = ""));
      showSuccess(email);
    } else if (status == 409) {
      error.textContent = "That email is already registered. Try logging in instead.";
    } else {
      error.textContent = errorMessage(data, "Could not create the account (error " + status + ").");
    }
  } catch {
    error.textContent =
      "Could not reach the BEDROCK server at " + window.BEDROCK.API_BASE + ". Is the backend running?";
  } finally {
    button.disabled = false;
  }
}

export function initSignUpForm() {
  Object.entries(CATEGORY_LABEL).forEach(([value, label]) => {
    const option = el("option", label);
    option.value = value;
    $("#su-cat").append(option);
  });
  // professionals also choose a category
  $("#su-type").onchange = () => ($("#su-catbox").hidden = $("#su-type").value != "professional");
  $("#suf").onsubmit = submit;
}
