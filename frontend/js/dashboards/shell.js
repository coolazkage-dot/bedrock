// Sign-in picker and the dashboard frame (sidebar + switch + sign out).
import { $, el } from "../shared/dom.js";
import { CATEGORY_LABEL, CUSTOMER_NAV, DEMO_USERS, PRIORITY, PRO_NAV } from "./data.js";
import { state } from "./state.js";
import { viewFor } from "./views.js";

/** The first screen: choose a demo account. */
export function showPicker() {
  state.user = null;
  $("#sw").replaceChildren();
  $("#who").textContent = "";
  document.body.className = "";
  const app = $("#app");
  app.replaceChildren();

  const grid = el("div", null, "pick");
  const intro = el("div", null, "card");
  intro.style.gridColumn = "1/-1";
  intro.append(
    el("h2", "How will you use BEDROCK?"),
    el(
      "p",
      'Choose a demo account. In the real system you pick one of two options at registration: "I want to find land, design or build a property" or "I am a building, property or construction professional".',
      "note",
    ),
  );
  grid.append(intro);

  Object.entries(DEMO_USERS).forEach(([key, user]) => {
    const box = el("div", null, "card");
    const description = user.cats.length
      ? (user.both ? "Both workspaces: customer and " : "Professional workspace: ") +
        user.cats.map((c) => CATEGORY_LABEL[c]).join(", ")
      : "Customer workspace";
    const open = el("button", "Open dashboard", "p");
    open.onclick = () => signIn(key);
    box.append(el("b", user.name), el("p", description, "note"), open);
    grid.append(box);
  });
  app.append(grid);
}

function signIn(key) {
  state.user = DEMO_USERS[key];
  state.workspace = state.user.cats.length && !state.user.both ? "professional" : "customer";
  state.view = "";
  showDashboard();
}

/** Header buttons: workspace switch (only for users with both) and sign out. */
function renderHeaderButtons() {
  const holder = $("#sw");
  holder.replaceChildren();
  if (state.user.both) {
    const toggle = el(
      "button",
      state.workspace == "customer" ? "Switch to professional workspace" : "Switch to customer workspace",
      "sw",
    );
    toggle.onclick = () => {
      state.workspace = state.workspace == "customer" ? "professional" : "customer";
      state.view = "";
      showDashboard();
    };
    holder.append(toggle);
  }
  const signOut = el("button", "Sign out", "sw");
  signOut.style.marginLeft = "6px";
  signOut.onclick = showPicker;
  holder.append(signOut);
}

export function showDashboard() {
  const isPro = state.workspace == "professional";
  const app = $("#app");
  app.replaceChildren();
  document.body.className = isPro ? "pro" : "";
  $("#who").textContent = state.user.name + " · " + (isPro ? "Professional" : "Customer") + " dashboard";
  renderHeaderButtons();

  // Professionals see their profession's tools first, then everything else.
  const priorityItems = isPro ? [...new Set(state.user.cats.flatMap((c) => PRIORITY[c]))] : [];
  const menu = isPro ? [...new Set([...priorityItems, ...PRO_NAV])] : CUSTOMER_NAV;
  if (!state.view) state.view = menu[0];

  const frame = el("div", null, "shell");
  const sidebar = el("nav", null, "sb");
  sidebar.setAttribute("aria-label", "Main");
  menu.forEach((name) => {
    const button = el("button", name, (name == state.view ? "on " : "") + (priorityItems.includes(name) ? "top" : ""));
    button.onclick = () => {
      state.view = name;
      showDashboard();
    };
    sidebar.append(button);
  });
  const main = el("main");
  main.append(viewFor(state.view, priorityItems, showDashboard));
  frame.append(sidebar, main);
  app.append(frame);
}
