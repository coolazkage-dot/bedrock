// BEDROCK AI page: project-aware chat, conversations, clearly labelled modes and sources.
import { $, el, api, errorText, isSignedIn, toast, money, dateText, sourceLabels, renderAccountLinks } from "../platform/core.js";

const EXAMPLES = [
  "What can I build on this land?",
  "What materials would I need for a three-bedroom house in Gweru?",
  "What is the estimated cost of this project?",
  "Where can I find cement suppliers near Bulawayo?",
  "Are cheaper roofing alternatives available?",
  "What professionals would I need for a house build?",
  "What should happen next in my construction project?",
  "Why is my project exceeding its budget?",
  "What is a bill of quantities?",
  "How do I maintain my roof and gutters?",
];

const state = { conversationId: null, projectId: null, listingId: null, busy: false };
const messages = $("#messages");

function addUserMessage(text) {
  const box = el("div", { class: "msg user" });
  box.append(el("div", { style: { whiteSpace: "pre-wrap" } }, text));
  messages.append(box);
  return box;
}

function sourceList(sources) {
  if (!sources || !sources.length) return null;
  const wrap = el("div", { class: "structured-box" });
  wrap.append(el("h4", {}, "Sources and labels for this answer"));
  const ul = el("ul", { class: "source-list" });
  sources.forEach((s) => {
    const li = el("li");
    li.append(el("span", { class: "badge src-" + s.type }, sourceLabels[s.type] || s.type), " ", s.detail || "");
    ul.append(li);
  });
  wrap.append(ul);
  return wrap;
}

function table(rows, headers) {
  const tableNode = el("table");
  const head = el("tr");
  headers.forEach((h) => head.append(el("th", {}, h)));
  tableNode.append(head);
  rows.forEach((cells) => {
    const tr = el("tr");
    cells.forEach((c) => tr.append(el("td", {}, c && c.nodeType ? c : String(c ?? "—"))));
    tableNode.append(tr);
  });
  const wrap = el("div", { class: "table-wrap" });
  wrap.append(tableNode);
  return wrap;
}

function renderStructured(data) {
  const s = data.structured || {};
  const parts = [];
  const intent = data.intent;

  if (intent === "materials" || intent === "design_materials") {
    if (Array.isArray(s.materials) && s.materials.length) {
      const box = el("div", { class: "structured-box" });
      box.append(el("h4", {}, "Materials and estimated costs (preliminary)"));
      if (s.project) box.append(el("p", { class: "mut" }, `Model: ${s.project.bedrooms || 3} bedrooms, ${s.project.floor_area_m2} m², ${s.project.town}, roof: ${s.project.roof_type || "gable"} / ${s.project.roof_material || "metal_sheets"}.`));
      const rows = s.materials.slice(0, 20).map((m) => {
        const req = m.requirement || {};
        const product = m.recommended_product;
        const productCell = product ? el("a", { href: "supply.html#product=" + product.id }, product.name) : "No matching product";
        return [req.name || "", `${req.quantity_with_waste ?? ""} ${req.unit || ""}`, m.estimated_total_display || "Price unavailable", productCell];
      });
      box.append(table(rows, ["Material", "Quantity incl. waste", "Estimated total", "Matched product"]));
      if (s.totals && s.totals.total) {
        const t = s.totals.total;
        box.append(el("p", {}, el("strong", {}, "Estimated material total: "), t.total === null ? "Not combined (see subtotals by currency)" : money(t.total, t.currency)));
      }
      const links = el("div", { class: "actions" });
      links.append(el("a", { class: "btn small ghost", href: "supply.html#materials" }, "Open project materials"), el("a", { class: "btn small ghost", href: "estimate.html" }, "Open detailed estimate"));
      box.append(links);
      parts.push(box);
    }
  }

  if (intent === "products" || intent === "suppliers") {
    const list = s.products || s.suppliers || [];
    if (Array.isArray(list) && list.length) {
      const box = el("div", { class: "structured-box" });
      box.append(el("h4", {}, intent === "products" ? `${list.length} product record(s) found` : `${list.length} supplier record(s) found`));
      const ul = el("ul", { class: "source-list" });
      list.slice(0, 10).forEach((item) => {
        const li = el("li");
        if (intent === "products") {
          li.append(el("a", { href: "supply.html#product=" + item.id }, item.name || ""), ` — ${item.price_display || "Price unavailable"} / ${item.unit || ""}`, item.is_demo ? el("span", { class: "badge demo" }, "DEMO DATA") : "");
        } else {
          const sup = item.supplier || item;
          li.append(el("a", { href: "supply.html#supplier=" + sup.id }, sup.business_name || ""), ` — ${sup.town || ""}`, el("span", { class: "badge " + (sup.verification_status === "verified" ? "verified" : "unverified") }, "Verification: " + (sup.verification_status || "unverified")));
        }
        ul.append(li);
      });
      box.append(ul);
      parts.push(box);
    }
  }

  if (intent === "budget_analysis" && s.budget_analysis) {
    const b = s.budget_analysis;
    const box = el("div", { class: "structured-box" });
    box.append(el("h4", {}, "Budget analysis from saved records"));
    const dl = el("dl", { class: "kv" });
    dl.append(el("dt", {}, "Estimate total"), el("dd", {}, money(b.total, b.currency)));
    if (b.budget) dl.append(el("dt", {}, "Stored budget"), el("dd", {}, money(b.budget.amount, b.budget.currency)));
    dl.append(el("dt", {}, "Status"), el("dd", {}, b.status ? b.status.replace(/_/g, " ") : "not compared"));
    if (b.variance !== null && b.variance !== undefined) dl.append(el("dt", {}, "Variance"), el("dd", {}, money(b.variance, b.currency)));
    box.append(dl);
    if (b.top_cost_drivers && b.top_cost_drivers.length) {
      box.append(el("h4", {}, "Largest cost lines"));
      box.append(table(b.top_cost_drivers.map((d) => [d.item_description, d.group, money(d.total_price, d.currency), d.confidence]), ["Line", "Group", "Total", "Confidence"]));
    }
    box.append(el("p", { class: "mut" }, "From the latest saved estimate. It compares a preliminary estimate with the stored budget; it is not an audit of actual spending."));
    parts.push(box);
  }

  if (intent === "land") {
    const box = el("div", { class: "structured-box" });
    box.append(el("h4", {}, "Land record and checks needed"));
    if (s.listing) {
      const l = s.listing;
      box.append(el("p", {}, el("strong", {}, l.title || ("Listing #" + l.id)), ` · ${l.town}, ${l.province || ""}`));
      box.append(el("p", { class: "mut" }, `Verification: ${l.verification_label || l.verification_status || "unverified"}. Price: ${money(l.price, l.currency)}. Size: ${Math.round(l.size_m2 || 0).toLocaleString()} m².`));
      box.append(el("div", { class: "actions" }, el("a", { class: "btn small ghost", href: "listings.html?open=" + l.id }, "Open listing record")));
    } else {
      box.append(el("p", { class: "mut" }, "No listing record was selected or visible to you. Unverified listings are not exposed."));
    }
    if (Array.isArray(s.checks_needed)) {
      box.append(el("h4", {}, "What to check before you rely on the stand"));
      const ul = el("ul", { class: "source-list" });
      s.checks_needed.forEach((c) => ul.append(el("li", {}, c)));
      box.append(ul);
    }
    parts.push(box);
  }

  if (intent === "professionals" && s.directory) {
    const box = el("div", { class: "structured-box" });
    box.append(el("h4", {}, "Typical professionals and registered directory matches"));
    s.directory.forEach((d) => {
      box.append(el("p", {}, el("strong", {}, d.label), ` — ${d.registered_count} registered account(s) in this category.`));
      (d.professionals || []).forEach((p) => {
        const line = el("div", { class: "small" });
        line.append(el("a", { href: "professionals.html?open=" + p.user_id }, p.business_name || p.display_name || "Professional"), p.city ? ` · ${p.city}` : "", " ", p.verified_steps && p.verified_steps.length ? el("span", { class: "badge verified" }, "Verified steps: " + p.verified_steps.join(", ")) : el("span", { class: "badge unverified" }, "Registered account only"));
        box.append(line);
      });
    });
    box.append(el("div", { class: "actions" }, el("a", { class: "btn small ghost", href: "professionals.html" }, "Open Professionals")));
    parts.push(box);
  }

  if (intent === "next_steps" && Array.isArray(s.next_steps)) {
    const box = el("div", { class: "structured-box" });
    box.append(el("h4", {}, "Suggested next steps"));
    const ul = el("ul", { class: "source-list" });
    s.next_steps.forEach((step) => ul.append(el("li", {}, step)));
    box.append(ul);
    parts.push(box);
  }

  if (intent === "maintenance" && Array.isArray(s.checklist)) {
    const box = el("div", { class: "structured-box" });
    box.append(el("h4", {}, "Maintenance checklist (general guidance)"));
    const ul = el("ul", { class: "source-list" });
    s.checklist.forEach((step) => ul.append(el("li", {}, step)));
    box.append(ul);
    parts.push(box);
  }

  if (intent === "timeline" && Array.isArray(s.timeline_guidance)) {
    const box = el("div", { class: "structured-box" });
    box.append(el("h4", {}, "Preliminary timeline guidance"));
    const ul = el("ul", { class: "source-list" });
    s.timeline_guidance.forEach((step) => ul.append(el("li", {}, step)));
    box.append(ul);
    parts.push(box);
  }

  if (intent === "term" && s.definition) {
    parts.push(el("div", { class: "structured-box" }, el("h4", {}, "Term: " + s.term), el("p", {}, s.definition)));
  }

  if (Array.isArray(s.suggestions) && s.suggestions.length) {
    const ul = el("ul", { class: "source-list" });
    s.suggestions.forEach((step) => ul.append(el("li", {}, step)));
    parts.push(el("div", { class: "structured-box" }, el("h4", {}, "Try asking"), ul));
  }
  return parts;
}

function addAssistantMessage(data) {
  const box = el("div", { class: "msg assistant" });
  const modeBadge = data.mode === "ai_provider"
    ? el("span", { class: "badge ai" }, `AI-generated by ${data.provider} (${data.model || "model"})`)
    : el("span", { class: "badge rule" }, "Rule-based DEMO MODE — not a language model");
  const head = el("div", { class: "actions", style: { marginTop: "0" } });
  head.append(modeBadge, el("span", { class: "badge" }, "Intent: " + (data.intent || "general")));
  if (data.fallback_reason && data.mode !== "ai_provider") head.append(el("span", { class: "badge warn" }, "External provider unavailable — fallback used"));
  box.append(head);
  box.append(el("div", { class: "msg-answer" }, data.answer || ""));
  box.append(el("p", { class: "mut small" }, data.label || ""));
  renderStructured(data).forEach((part) => box.append(part));
  const src = sourceList(data.sources);
  if (src) box.append(src);
  if (data.assumptions && data.assumptions.length) {
    const details = el("details", { class: "structured-box" });
    details.append(el("summary", {}, "Unverified assumptions and notes for this answer"));
    const ul = el("ul", { class: "source-list" });
    data.assumptions.forEach((a) => ul.append(el("li", {}, a)));
    details.append(ul);
    box.append(details);
  }
  if (data.conversation_id) box.append(el("p", { class: "mut small" }, "Saved to conversation #" + data.conversation_id + "."));
  messages.append(box);
  box.scrollIntoView({ behavior: "smooth", block: "end" });
}

async function ask(text) {
  if (state.busy) return;
  state.busy = true;
  $("#ask-btn").disabled = true;
  $("#ask-status").textContent = "Thinking…";
  addUserMessage(text);
  const body = { question: text, allow_external_processing: Boolean($("#external-ai-consent")?.checked) };
  if (state.projectId) body.project_id = Number(state.projectId);
  if (state.listingId) body.listing_id = Number(state.listingId);
  if (state.conversationId && isSignedIn()) body.conversation_id = state.conversationId;
  try {
    const response = await api("/ai/ask", { method: "POST", body });
    if (!response.ok) {
      messages.append(el("div", { class: "msg assistant" }, el("div", { class: "notice bad" }, errorText(response.data, "Could not answer."))));
    } else {
      const data = response.data;
      if (data.conversation_id) state.conversationId = data.conversation_id;
      addAssistantMessage(data);
      if (isSignedIn()) await loadConversations();
    }
  } catch (error) {
    messages.append(el("div", { class: "msg assistant" }, el("div", { class: "notice bad" }, error.message)));
  } finally {
    state.busy = false;
    $("#ask-btn").disabled = false;
    $("#ask-status").textContent = "";
  }
}

async function loadProviders() {
  const box = $("#provider-status");
  try {
    const r = await api("/ai/providers", { auth: false });
    if (!r.ok) { box.textContent = "Provider status unavailable."; return; }
    const d = r.data;
    box.replaceChildren();
    if (d.external_provider_ready) {
      const primary = d.providers.find((p) => p.name === d.primary);
      box.append(el("strong", {}, "External AI provider: ready. "), `Mode: ${d.primary}${primary && primary.model ? " (" + primary.model + ")" : ""}. Fallback: ${d.fallback.join(" → ")}.`);
      box.append(el("div", { class: "mut small" }, d.mode_note));
      box.append(el("div", { class: "mut small" }, "External processing is never used unless you opt in for an individual question."));
    } else {
      box.append(el("strong", {}, "No external AI provider configured. "), "Answers use the built-in rule-based engine (DEMO MODE). Rule-based answers are not language-model answers.");
      box.append(el("div", { class: "mut small" }, "To connect a provider, set BEDROCK_AI_PROVIDER, BEDROCK_AI_MODEL, BEDROCK_AI_API_KEY and BEDROCK_AI_BASE_URL in the backend environment. Keys stay on the server."));
    }
  } catch (error) {
    box.textContent = error.message;
  }
}

async function loadProjects() {
  const sel = $("#project");
  const hint = $("#project-hint");
  if (!isSignedIn()) {
    hint.textContent = "Sign in to use a saved project, design, estimate and materials list as context, and to keep conversation history.";
    return;
  }
  const r = await api("/projects");
  if (!r.ok) return;
  sel.replaceChildren(el("option", { value: "" }, "No project (general questions)"));
  r.data.forEach((p) => {
    const option = el("option", { value: p.id }, `${p.name} (${p.town})`);
    if (String(p.id) === String(state.projectId)) option.selected = true;
    sel.append(option);
  });
  hint.textContent = r.data.length ? "Pick a project to give the assistant your saved design, estimate and materials context." : "You have no project yet. Create one in Project materials or BEDROCK Estimate to use project context.";
}

async function loadConversations() {
  const box = $("#conversations");
  if (!isSignedIn()) { box.replaceChildren(el("p", { class: "mut small" }, "Sign in to save and reopen conversations.")); return; }
  const r = await api("/ai/conversations");
  if (!r.ok) return;
  box.replaceChildren();
  if (!r.data.length) { box.append(el("p", { class: "mut small" }, "No saved conversations yet.")); return; }
  r.data.forEach((c) => {
    const btn = el("button", { type: "button", class: "conv-btn" + (c.id === state.conversationId ? " on" : ""), onclick: () => openConversation(c.id) }, c.title || ("Conversation #" + c.id));
    btn.append(el("div", { class: "mut small" }, `${c.mode === "ai_provider" ? "AI provider" : "Rule-based"}${c.project_id ? " · project #" + c.project_id : ""} · ${dateText(c.updated_at)}`));
    box.append(btn);
  });
}

async function openConversation(id) {
  const r = await api("/ai/conversations/" + id);
  if (!r.ok) { toast(errorText(r.data, "Could not open conversation."), true); return; }
  const c = r.data;
  state.conversationId = c.id;
  state.projectId = c.project_id || null;
  $("#project").value = c.project_id ? String(c.project_id) : "";
  messages.replaceChildren(el("div", { class: "notice" }, `Conversation: ${c.title || "#" + c.id}. Mode: ${c.mode === "ai_provider" ? "AI provider" : "rule-based DEMO"}.`));
  c.messages.forEach((m) => {
    if (m.role === "user") {
      addUserMessage(m.content);
    } else {
      const meta = m.meta || {};
      const box = el("div", { class: "msg assistant" });
      box.append(el("span", { class: "badge " + (meta.mode === "ai_provider" ? "ai" : "rule") }, meta.mode === "ai_provider" ? `AI-generated by ${meta.provider || "provider"}` : "Rule-based DEMO MODE"));
      box.append(el("div", { class: "msg-answer" }, m.content || ""));
      const src = sourceList(meta.sources);
      if (src) box.append(src);
      messages.append(box);
    }
  });
  await loadConversations();
}

function newChat() {
  state.conversationId = null;
  messages.replaceChildren(el("div", { class: "notice" }, "New conversation. Ask a question below."));
  loadConversations();
}

function init() {
  renderAccountLinks($("#account"));
  const params = new URLSearchParams(location.search);
  if (params.get("listing_id")) { state.listingId = Number(params.get("listing_id")); $("#listing").value = state.listingId; }
  if (params.get("project_id")) state.projectId = Number(params.get("project_id"));
  const examples = $("#examples");
  EXAMPLES.forEach((text) => examples.append(el("button", { type: "button", class: "chip-btn", onclick: () => { $("#question").value = text; $("#question").focus(); } }, text)));
  $("#project").addEventListener("change", (e) => {
    state.projectId = e.target.value ? Number(e.target.value) : null;
    if (state.projectId && state.conversationId) { state.conversationId = null; newChat(); }
  });
  $("#listing").addEventListener("change", (e) => { state.listingId = e.target.value ? Number(e.target.value) : null; });
  $("#ask-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const text = $("#question").value.trim();
    if (text.length < 2) return;
    $("#question").value = "";
    ask(text);
  });
  $("#question").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("#ask-form").requestSubmit();
  });
  $("#new-chat").addEventListener("click", newChat);
  loadProviders();
  loadProjects();
  loadConversations();
}

init();
