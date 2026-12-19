// BEDROCK Professionals directory: search, public profile detail, and quotation enquiry.
import { $, el, api, errorText, isSignedIn, toast, notice, select, renderAccountLinks } from "../platform/core.js";
import { TOWN_NAMES } from "../shared/towns.js";

let meta = { categories: [], specialisations: [], availability: [] };
let currentList = [];

function optionPairs(items, emptyLabel) {
  return [[ "", emptyLabel || "Any" ], ...items];
}

async function loadMeta() {
  const r = await api("/professionals/meta", { auth: false });
  if (r.ok) meta = r.data;
  $("#pro-category").replaceChildren(...optionPairs(meta.categories.map((c) => [c.value, c.label]), "Any profession").map(([value, label]) => el("option", { value }, label)));
  $("#pro-town").replaceChildren(...optionPairs(TOWN_NAMES.map((t) => [t, t]), "Any town / service area").map(([value, label]) => el("option", { value }, label)));
  $("#pro-spec").replaceChildren(...optionPairs(meta.specialisations.map((s) => [s, s]), "Any specialisation").map(([value, label]) => el("option", { value }, label)));
  $("#pro-avail").replaceChildren(...[["", "Any availability"], ...meta.availability.map((a) => [a, a.replace(/_/g, " ")])].map(([value, label]) => el("option", { value }, label)));
}

function renderCard(p) {
  const card = el("article", { class: "card pro-card" });
  const top = el("div", { class: "actions", style: { marginTop: "0" } });
  top.append(el("h3", { style: { margin: "0", flex: "1 1 auto" } }, p.business_name || p.display_name || "Professional"));
  top.append(el("span", { class: "badge " + (p.verified ? "verified" : "unverified") }, p.verified ? "Some steps verified" : "Registered account only"));
  card.append(top);
  if (p.business_name && p.display_name) card.append(el("div", { class: "meta-line" }, "Contact name: " + p.display_name));
  const categories = (p.categories || []).map((c) => c.label + (c.verified_steps.length ? ` (verified: ${c.verified_steps.join(", ")})` : "")).join(" · ");
  card.append(el("div", { class: "meta-line" }, categories));
  card.append(el("div", { class: "meta-line" }, [p.city, p.province].filter(Boolean).join(", ") + (p.experience_years != null ? ` · ${p.experience_years} years' experience` : "")));
  if (p.service_areas && p.service_areas.length) card.append(el("div", { class: "meta-line" }, "Service areas: " + p.service_areas.join(", ")));
  if (p.specialisations && p.specialisations.length) card.append(el("div", { class: "meta-line" }, "Specialisations: " + p.specialisations.join(", ")));
  if (p.availability) card.append(el("div", { class: "meta-line" }, "Availability: " + p.availability.replace(/_/g, " ")));
  if (p.bio) card.append(el("p", { class: "small" }, p.bio));
  const actions = el("div", { class: "actions" });
  actions.append(el("button", { class: "btn small primary", type: "button", onclick: () => openProfile(p.user_id) }, "View profile"));
  card.append(actions);
  return card;
}

function renderResults(list) {
  currentList = list;
  const box = $("#pro-results");
  box.replaceChildren();
  $("#pro-count").textContent = `${list.length} professional(s) found`;
  if (!list.length) {
    box.append(notice("No public professional profiles match these filters. Professionals can create an account and complete their profile in Profile.", "warn"));
    return;
  }
  list.forEach((p) => box.append(renderCard(p)));
}

async function search(event) {
  if (event) event.preventDefault();
  const params = new URLSearchParams();
  const map = { "pro-q": "q", "pro-category": "category", "pro-town": "town", "pro-spec": "specialisation", "pro-avail": "availability" };
  Object.entries(map).forEach(([id, key]) => { const v = $(`#${id}`).value.trim(); if (v) params.set(key, v); });
  if ($("#pro-verified").checked) params.set("verified_only", "true");
  $("#pro-count").textContent = "Searching…";
  try {
    const r = await api("/professionals?" + params, { auth: false });
    if (!r.ok) { $("#pro-results").replaceChildren(notice(errorText(r.data, "Could not load professionals."), "bad")); return; }
    renderResults(r.data.professionals || []);
  } catch (error) {
    $("#pro-results").replaceChildren(notice(error.message, "bad"));
  }
}

function safeUrl(url) {
  return typeof url === "string" && /^https?:\/\//i.test(url) ? url : null;
}

async function openProfile(userId) {
  const holder = $("#pro-detail");
  holder.replaceChildren(el("div", { class: "card" }, el("p", { class: "mut" }, "Loading profile…")));
  try {
    const r = await api("/professionals/" + userId);
    if (!r.ok) { holder.replaceChildren(el("div", { class: "card" }, notice("Profile not found or not public.", "bad"))); return; }
    const p = r.data;
    const card = el("article", { class: "card" });
    card.append(el("h2", {}, p.business_name || p.display_name || "Professional"));
    card.append(el("div", { class: "actions", style: { marginTop: "0" } },
      el("span", { class: "badge " + (p.verified ? "verified" : "unverified") }, p.verified ? "Some steps verified" : "Registered account only"),
      el("span", { class: "badge" }, p.availability ? "Availability: " + p.availability.replace(/_/g, " ") : "Availability unknown")));
    card.append(el("p", { class: "mut" }, p.note));

    const dl = el("dl", { class: "kv" });
    dl.append(el("dt", {}, "Contact name"), el("dd", {}, p.display_name || "not given"));
    dl.append(el("dt", {}, "Location"), el("dd", {}, [p.city, p.province, p.country].filter(Boolean).join(", ") || "not given"));
    dl.append(el("dt", {}, "Business type"), el("dd", {}, p.business_type || "individual"));
    dl.append(el("dt", {}, "Experience"), el("dd", {}, p.experience_years != null ? p.experience_years + " years (self-reported)" : "not given"));
    dl.append(el("dt", {}, "Service areas"), el("dd", {}, (p.service_areas || []).join(", ") || "not given"));
    dl.append(el("dt", {}, "Services"), el("dd", {}, (p.services || []).join(", ") || "not given"));
    dl.append(el("dt", {}, "Specialisations"), el("dd", {}, (p.specialisations || []).join(", ") || "not given"));
    if (p.email) dl.append(el("dt", {}, "Email"), el("dd", {}, p.email));
    if (p.phone) dl.append(el("dt", {}, "Phone"), el("dd", {}, p.phone));
    if (p.website) {
      const url = safeUrl(p.website);
      dl.append(el("dt", {}, "Website"), el("dd", {}, url ? el("a", { href: url, target: "_blank", rel: "noopener" }, url) : p.website));
    }
    card.append(dl);

    if (p.bio) { card.append(el("h3", {}, "About")); card.append(el("p", {}, p.bio)); }

    card.append(el("h3", {}, "Categories and verification"));
    (p.categories || []).forEach((c) => {
      const block = el("div", { class: "structured-box" });
      block.append(el("strong", {}, c.label || c.category));
      if (c.verified_steps.length) {
        block.append(el("div", {}, el("span", { class: "badge verified" }, "Verified steps recorded by an administrator: " + c.verified_steps.join(", "))));
      } else {
        block.append(el("div", {}, el("span", { class: "badge unverified" }, "Registered account only — no verification steps recorded")));
      }
      card.append(block);
    });

    if (p.qualifications && p.qualifications.length) {
      card.append(el("h3", {}, "Qualifications (self-submitted, not checked unless verified)"));
      const ul = el("ul");
      p.qualifications.forEach((q) => ul.append(el("li", {}, `${q.title || "Qualification"}${q.institution ? " — " + q.institution : ""}${q.year ? " (" + q.year + ")" : ""}`)));
      card.append(ul);
    }

    if (p.portfolio_restricted) card.append(notice("Portfolio is visible to signed-in members only.", "warn"));
    else if (p.portfolio && p.portfolio.length) {
      card.append(el("h3", {}, "Portfolio (self-submitted)"));
      const grid = el("div", { class: "cards" });
      p.portfolio.forEach((item) => {
        const box = el("div", { class: "card tight" });
        box.append(el("strong", {}, item.title || "Project"), el("p", { class: "mut small" }, item.description || ""));
        const url = safeUrl(item.url);
        if (url) box.append(el("a", { href: url, target: "_blank", rel: "noopener" }, "Open link"));
        if (item.image && /^data:image\//.test(item.image)) box.append(el("img", { src: item.image, alt: item.title || "Portfolio image", style: { maxWidth: "100%", borderRadius: "6px", marginTop: "6px" } }));
        grid.append(box);
      });
      card.append(grid);
    }

    // Enquiry form (existing backend /enquiries expects a customer workspace token).
    const form = el("form", { class: "card tight" });
    form.append(el("h3", {}, "Request a quotation"));
    if (!isSignedIn()) {
      form.append(el("p", { class: "mut" }, "Sign in as a customer to send a quotation request. Professionals do not see your identity until you choose them."));
      form.append(el("a", { class: "btn small primary", href: "login.html?next=" + encodeURIComponent("professionals.html?open=" + userId) }, "Log in"));
    } else {
      const category = el("select", { "aria-label": "Professional category" });
      (p.categories || []).forEach((c) => category.append(el("option", { value: c.category }, c.label || c.category)));
      const kind = el("select", { "aria-label": "Request kind" });
      [["quotation", "Request a quotation"], ["information", "Ask for information"]].forEach(([v, label]) => kind.append(el("option", { value: v }, label)));
      const message = el("textarea", { placeholder: "Describe your project, town, size and timeline.", required: true, minlength: "5" });
      const msg = el("div", { class: "mut" });
      form.append(
        el("label", { class: "field" }, "Category", category),
        el("label", { class: "field" }, "Type", kind),
        el("label", { class: "field" }, "Message", message),
        el("div", { class: "actions" }, el("button", { class: "btn primary", type: "submit" }, "Send request")),
        msg,
      );
      form.onsubmit = async (event) => {
        event.preventDefault();
        msg.textContent = "Sending…";
        try {
          const res = await api("/enquiries", { method: "POST", body: { category: category.value, kind: kind.value, message: message.value.trim(), to_user_id: userId } });
          if (!res.ok) { msg.textContent = errorText(res.data, "Could not send the request."); return; }
          msg.textContent = `Request #${res.data.id} sent. The professional sees the request without your identity. Replies appear in your workspace enquiries.`;
          message.value = "";
          toast("Quotation request sent.");
        } catch (error) { msg.textContent = error.message; }
      };
    }
    card.append(form);
    card.append(el("div", { class: "actions" }, el("button", { class: "btn small ghost", type: "button", onclick: () => holder.replaceChildren() }, "Close profile")));
    holder.replaceChildren(card);
    card.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    holder.replaceChildren(el("div", { class: "card" }, notice(error.message, "bad")));
  }
}

async function init() {
  renderAccountLinks($("#account"));
  await loadMeta();
  $("#pro-filters").addEventListener("submit", search);
  const open = new URLSearchParams(location.search).get("open");
  await search();
  if (open) openProfile(Number(open));
}

init();
