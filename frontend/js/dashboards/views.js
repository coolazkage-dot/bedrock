// The content area for each menu item. Each function returns a <div>.
// `rerender` redraws the whole dashboard after the data changes.
import { el } from "../shared/dom.js";
import { CATEGORY_LABEL, VERIFICATION_LABELS } from "./data.js";
import { state } from "./state.js";

const card = () => el("div", null, "card");

function homeView() {
  const box = el("div");
  const k = card();
  k.append(
    el("h2", "Welcome to BEDROCK"),
    el("p", "Your vision. Your land. Your building. One platform."),
    el("p", "Next steps: 1 Find land. 2 Describe your building. 3 Find a professional and request quotations.", "note"),
  );
  box.append(k);
  return box;
}

/** Customer: ask a category of professional for quotations, and see the replies. */
function findProfessionalsView(rerender) {
  const box = el("div");
  const form = card();
  const category = el("select");
  Object.entries(CATEGORY_LABEL).forEach(([key, label]) => {
    const option = el("option", label);
    option.value = key;
    category.append(option);
  });
  category.setAttribute("aria-label", "Professional type");

  const text = el("textarea");
  text.placeholder = "Describe what you need, for example: build a 3-bedroom house in Gweru";
  text.setAttribute("aria-label", "Request");
  const message = el("div", null, "note");
  const send = el("button", "Request quotations", "p");
  send.onclick = () => {
    if (text.value.trim().length < 5) {
      message.textContent = "Please describe what you need in at least a few words.";
      return;
    }
    state.enquiries.push({ id: state.nextEnquiryId++, cat: category.value, msg: text.value.trim(), q: [] });
    rerender();
  };
  form.append(
    el("h2", "Request quotations"),
    category,
    text,
    send,
    message,
    el(
      "p",
      "Your request goes to professionals of that type. They see your request but not your name or contact details.",
      "note",
    ),
  );
  box.append(form);

  const list = card();
  list.append(el("h2", "My requests"));
  if (!state.enquiries.length) list.append(el("p", "None yet.", "note"));
  state.enquiries.forEach((enquiry) => {
    const row = el("div");
    row.append(el("b", CATEGORY_LABEL[enquiry.cat] + ": " + enquiry.msg));
    if (!enquiry.q.length) row.append(el("div", "Waiting for quotations.", "note"));
    enquiry.q.forEach((quote) => {
      const line = el("div", "$" + quote.amt.toLocaleString("en-US") + " from " + quote.by + ". " + quote.note);
      line.append(document.createElement("br"), el("span", "Registered account only. Not verified.", "tag"));
      row.append(line);
    });
    row.style.marginBottom = "10px";
    list.append(row);
  });
  box.append(list);
  return box;
}

/** Professional: see requests for your categories and reply with a price. */
function quotationsView(rerender) {
  const box = el("div");
  const list = card();
  list.append(el("h2", "Incoming quotation requests"));
  const mine = state.enquiries.filter((e) => state.user.cats.includes(e.cat));
  if (!mine.length) {
    list.append(
      el(
        "p",
        "No requests for your category yet. Sign in as a customer, send one, and come back (use the switch if you have both workspaces).",
        "note",
      ),
    );
  }
  mine.forEach((enquiry) => {
    const row = el("div");
    row.append(
      el("b", "Request #" + enquiry.id + " (" + CATEGORY_LABEL[enquiry.cat] + "): " + enquiry.msg),
      el("div", "Customer details are hidden until you are selected.", "note"),
    );
    const price = el("input");
    price.type = "number";
    price.min = "1";
    price.placeholder = "Your price (USD)";
    price.setAttribute("aria-label", "Price");
    const note = el("input");
    note.placeholder = "Note";
    note.setAttribute("aria-label", "Note");
    const send = el("button", "Send quotation", "p");
    const message = el("div", null, "note");
    send.onclick = () => {
      if (!(+price.value > 0)) {
        message.textContent = "Enter a price above 0.";
        return;
      }
      enquiry.q.push({ amt: +price.value, note: note.value, by: state.user.name });
      rerender();
    };
    row.append(price, note, send, message);
    row.style.marginBottom = "12px";
    list.append(row);
  });
  box.append(list);
  return box;
}

/** Professional: verification status. Only an administrator can mark steps as done. */
function businessProfileView() {
  const box = el("div");
  const k = card();
  k.append(el("h2", "Verification status"));
  state.user.cats.forEach((category) => {
    k.append(el("b", CATEGORY_LABEL[category]), document.createElement("br"), el("span", "Registered account", "tag"));
    VERIFICATION_LABELS.forEach((label) => k.append(el("span", label + ": not yet", "tag")));
  });
  k.append(
    el(
      "p",
      "Only a BEDROCK administrator can mark a step as verified, after checking real evidence. Registering never does it automatically.",
      "note",
    ),
  );
  box.append(k);
  return box;
}

function linkCard(title, text, href, label) {
  const box = el("div");
  const k = card();
  const a = el("a", label, "p");
  a.href = href;
  a.style.display = "inline-block";
  a.style.padding = "10px 16px";
  a.style.background = "var(--gold)";
  a.style.color = "#0b2545";
  a.style.fontWeight = "600";
  a.style.textDecoration = "none";
  k.append(el("h2", title), el("p", text, "note"), a);
  box.append(k);
  return box;
}

function placeholderView(title, isPriority) {
  const box = el("div");
  const k = card();
  k.append(
    el("h2", title),
    el(
      "p",
      (isPriority ? "This is a priority tool for your profession. " : "") +
        "This section is a placeholder in the dashboard prototype. The working versions so far are in the Architect and Land pages.",
      "note",
    ),
  );
  box.append(k);
  return box;
}

export function viewFor(name, priorityItems, rerender) {
  if (name == "Home") return homeView();
  if (name == "Find professionals" && state.workspace == "customer") return findProfessionalsView(rerender);
  if (name == "Quotations & tenders") return quotationsView(rerender);
  if (name == "Business profile") return businessProfileView();
  if (name == "BEDROCK Supply") return linkCard("BEDROCK Supply", "Discover construction products from Zimbabwean suppliers, compare prices, manage project materials and request quotations.", "supply.html", "Open BEDROCK SUPPLY");
  if (name == "My projects") return linkCard("My projects", "Create a project and manage its materials list with products, prices and delivery tracking.", "supply.html#materials", "Open project materials");
  if (name == "My account") return linkCard("My account", "Sign in to the real BEDROCK account to manage your profile, roles, settings and preferences.", "login.html?next=dashboards.html", "Go to BEDROCK sign-in");
  return placeholderView(name, priorityItems.includes(name));
}
