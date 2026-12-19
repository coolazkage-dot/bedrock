// BEDROCK Architect design tools: editable room dimensions, saved designs and revisions,
// concept comparison and a link to the full BEDROCK Estimate page.
// All output is a preliminary concept from rule-based templates. It is not a construction
// drawing, not structurally checked and not approved by any authority.
import { $ } from "../shared/dom.js";
import { el as h, api, errorText, isSignedIn, toast, money } from "../platform/core.js";
import { CONCEPTS } from "./concepts.js";
import { estimateCost, footprintArea } from "./costing.js";
import { state, currentDesign } from "./state.js";

const hooks = { onRender: () => {}, onLocation: () => {} };
let draftName = "";
let draftProjectId = "";
let renderSeq = 0;
let projectsCache = null;

export function initDesignTools(next = {}) {
  Object.assign(hooks, next);
}

/** Convert a saved brief (backend or workspace shape) to the workspace brief keys. */
export function briefFromSaved(saved) {
  const b = saved || {};
  return {
    beds: b.beds ?? b.bedrooms ?? 3,
    baths: b.baths ?? b.bathrooms ?? 2,
    garage: b.garage ?? 0,
    pool: !!(b.pool ?? (Array.isArray(b.requirements) && b.requirements.includes("Swimming pool"))),
    solar: !!(b.solar ?? (b.energy && b.energy.solar)),
    balcony: !!(b.balcony ?? (Array.isArray(b.requirements) && b.requirements.includes("Balcony"))),
    closet: !!(b.closet ?? b.walk_in_closet),
    entertain: !!(b.entertain ?? b.entertainment_area),
    budget: b.budget ?? null,
    loc: b.loc || b.town || "Harare",
    quality: b.quality || "standard",
    style: b.style || b.stylePreference || "contemporary",
    roofPreference: b.roofPreference || b.roof_preference || "gable",
    wallsPreference: b.wallsPreference || b.walls_preference || "bricks",
  };
}

function validLayout(layout) {
  return !!layout && Array.isArray(layout.rooms) && layout.rooms.length > 0 && typeof layout.width === "number" && typeof layout.depth === "number";
}

function applySavedDesign(design, saved) {
  design.brief = { ...design.brief, ...briefFromSaved(saved.brief) };
  design.roof = saved.roof || design.roof;
  design.style = saved.style || design.style;
  if (validLayout(saved.layout)) {
    design.customLayout = JSON.parse(JSON.stringify(saved.layout));
    design.customRoomEdits = true;
  } else {
    design.customLayout = null;
    design.customRoomEdits = false;
  }
  design.savedId = saved.id;
  design.savedName = saved.name || "";
  design.savedNotes = saved.notes || "";
  draftName = design.savedName;
  state.pickedTown = design.brief.loc;
  hooks.onLocation(design.brief.loc);
}

function roomEditor(design, layout) {
  const card = h("div", { class: "card" });
  card.append(h("h3", {}, "Editable floor plan: room dimensions"));
  card.append(h("p", { class: "note" }, "Change a width or depth in metres and press Tab or click outside the field. The 2D plan, 3D model, floor area and conceptual cost update from the same room data. Rooms are kept on the simple template grid; doors, walls and stair positions are not recalculated."));
  const wrap = h("div", { style: { overflowX: "auto" } });
  const table = h("table");
  table.append(h("tr", {}, ["Room", "Floor", "Width (m)", "Depth (m)", "Area (m²)", ""].map((t) => h("th", {}, t))));
  layout.rooms.forEach((room, index) => {
    const wInput = h("input", { type: "number", min: "1.5", max: "30", step: "0.1", value: room.w, "aria-label": `Width of ${room.name}` });
    const dInput = h("input", { type: "number", min: "1.5", max: "30", step: "0.1", value: room.d, "aria-label": `Depth of ${room.name}` });
    const apply = () => {
      const w = Number(wInput.value);
      const d = Number(dInput.value);
      if (!(w >= 1.5 && d >= 1.5 && w <= 30 && d <= 30)) { toast("Room dimensions must be between 1.5 m and 30 m.", true); return; }
      const clone = JSON.parse(JSON.stringify(validLayout(design.customLayout) ? design.customLayout : layout));
      clone.rooms[index].w = w;
      clone.rooms[index].d = d;
      clone.width = Math.round(Math.max(...clone.rooms.map((r) => r.x + r.w)) * 10) / 10;
      clone.depth = Math.round(Math.max(...clone.rooms.map((r) => r.y + r.d)) * 10) / 10;
      design.customLayout = clone;
      design.customRoomEdits = true;
      hooks.onRender();
    };
    wInput.onchange = apply;
    dInput.onchange = apply;
    table.append(h("tr", {},
      h("td", {}, room.name), h("td", {}, room.floor ? "Upper" : "Ground"),
      h("td", {}, wInput), h("td", {}, dInput), h("td", {}, (room.w * room.d).toFixed(1)), h("td", {})));
  });
  wrap.append(table);
  card.append(wrap);
  if (design.customRoomEdits) {
    card.append(h("p", { class: "note" }, "Custom room dimensions are active for this concept. The generated layout is kept until you reset it."));
    card.append(h("div", { class: "row" }, h("button", { class: "link-btn", style: { color: "var(--ink)", border: "1px solid var(--ln)", padding: "6px 10px" }, onclick: () => {
      design.customLayout = null;
      design.customRoomEdits = false;
      hooks.onRender();
    } }, "Reset to the generated plan")));
  }
  return card;
}

function compareTable() {
  const card = h("div", { class: "card" });
  card.append(h("h3", {}, "Compare the three concepts"));
  const table = h("table");
  table.append(h("tr", {}, ["Concept", "Floor area", "Footprint", "Base build", "Extras", "Contingency 10%", "Total", "Against budget"].map((t) => h("th", {}, t))));
  state.designs.forEach((design) => {
    const c = estimateCost(design);
    const budget = design.brief.budget;
    let verdict = "No budget given";
    if (budget) verdict = c.total > budget ? `Over by ${money(c.total - budget, "USD")}` : `Under by ${money(budget - c.total, "USD")}`;
    table.append(h("tr", {},
      h("td", {}, `${design.concept.id}. ${design.concept.name}${design === currentDesign() ? " (selected)" : ""}${design.customLayout ? " — edited" : ""}`),
      h("td", {}, Math.round(c.area) + " m²"), h("td", {}, Math.round(footprintArea(c.layout)) + " m²"),
      h("td", {}, money(c.base, "USD")), h("td", {}, money(c.extras, "USD")), h("td", {}, money(c.contingency, "USD")),
      h("td", {}, h("strong", {}, money(c.total, "USD"))), h("td", {}, verdict)));
  });
  card.append(table);
  card.append(h("p", { class: "note" }, "Conceptual estimate using sample rates from costing.js. Preliminary only, not a certified Bill of Quantities. Open BEDROCK Estimate for a line-item estimate with sources, dates, assumptions and confidence."));
  return card;
}

function estimateLink(design, cost) {
  const b = design.brief;
  const params = new URLSearchParams();
  params.set("town", b.loc || "Harare");
  params.set("floor_area_m2", String(Math.max(10, Math.round(cost.area))));
  params.set("bedrooms", String(b.beds || 3));
  params.set("bathrooms", String(b.baths || 2));
  params.set("quality", b.quality || "standard");
  params.set("garage", String(b.garage || 0));
  params.set("roof_type", ["flat", "mono", "hip", "gable"].includes(design.roof) ? design.roof : "gable");
  params.set("roof_material", (b.materialsPreferences && b.materialsPreferences.roofMaterial) || "metal_sheets");
  params.set("walls", b.wallsPreference || "bricks");
  if (b.pool) params.set("pool", "true");
  if (b.solar) params.set("solar", "true");
  if (b.budget) params.set("budget", String(b.budget));
  params.set("name", design.customLayout ? `${design.concept.name} (edited concept)` : design.concept.name);
  if (design.savedProjectId) params.set("project_id", String(design.savedProjectId));
  const card = h("div", { class: "card" });
  card.append(h("h3", {}, "Next steps"),
    h("p", {}, "Carry this preliminary concept into BEDROCK Estimate for material, labour, transport, equipment, professional fee, contingency and timeline lines, each with its source and confidence."),
    h("div", { class: "row" },
      h("a", { class: "link-btn", style: { color: "var(--ink)", border: "1px solid var(--ln)", padding: "7px 12px", textDecoration: "none" }, href: "estimate.html?" + params }, "Open full estimate for this concept"),
      h("a", { class: "link-btn", style: { color: "var(--ink)", border: "1px solid var(--ln)", padding: "7px 12px", textDecoration: "none" }, href: "assistant.html" }, "Ask BEDROCK AI"),
      h("a", { class: "link-btn", style: { color: "var(--ink)", border: "1px solid var(--ln)", padding: "7px 12px", textDecoration: "none" }, href: "professionals.html" }, "Find professionals")));
  return card;
}

function saveCard(design, layout, seq) {
  const card = h("div", { class: "card" });
  card.append(h("h3", {}, "Save this design and manage revisions"));
  if (!isSignedIn()) {
    card.append(h("p", { class: "note" }, "Sign in to save designs, keep revisions and link a design to a project."));
    card.append(h("a", { class: "link-btn", style: { color: "var(--ink)", border: "1px solid var(--ln)", padding: "7px 12px", textDecoration: "none" }, href: "login.html?next=index.html" }, "Log in"));
    return card;
  }
  const nameInput = h("input", { type: "text", placeholder: "Design name e.g. Gweru four-bedroom concept B", value: draftName || design.savedName || "", maxlength: "140", "aria-label": "Design name" });
  const projectSelect = h("select", { "aria-label": "Project" });
  projectSelect.append(h("option", { value: "" }, "No project (standalone design)"));
  (projectsCache || []).forEach((p) => {
    const opt = h("option", { value: String(p.id) }, `${p.name} (${p.town})`);
    if (String(p.id) === String(draftProjectId || design.savedProjectId || "")) opt.selected = true;
    projectSelect.append(opt);
  });
  nameInput.oninput = () => { draftName = nameInput.value; };
  projectSelect.onchange = () => { draftProjectId = projectSelect.value; };
  const msg = h("div", { class: "note" });

  async function refreshProjects() {
    try {
      const r = await api("/projects");
      if (r.ok) projectsCache = r.data;
    } catch { projectsCache = []; }
  }

  async function refreshRevisions() {
    if (!design.savedId || seq !== renderSeq) return;
    const revBox = card.querySelector(".dt-revisions");
    if (!revBox) return;
    const r = await api("/designs/" + design.savedId);
    if (seq !== renderSeq) return;
    if (!r.ok) { revBox.replaceChildren(h("p", { class: "note" }, "Could not load revisions.")); return; }
    design.revisions = r.data.revisions || [];
    drawRevisions(revBox);
  }

  function drawRevisions(revBox) {
    revBox.replaceChildren();
    const revisions = design.revisions || [];
    revBox.append(h("h4", {}, `Revisions (${revisions.length})`));
    if (!revisions.length) { revBox.append(h("p", { class: "note" }, "No revisions stored yet.")); return; }
    const table = h("table");
    table.append(h("tr", {}, ["Version", "Saved", "Note", "Action"].map((t) => h("th", {}, t))));
    revisions.slice().reverse().forEach((rev) => {
      table.append(h("tr", {},
        h("td", {}, "v" + rev.version), h("td", {}, String(rev.created_at || "").slice(0, 16).replace("T", " ")), h("td", {}, rev.note || ""),
        h("td", {}, h("button", { class: "link-btn", style: { color: "var(--ink)", border: "1px solid var(--ln)", padding: "3px 8px" }, onclick: async () => {
          const res = await api(`/designs/${design.savedId}/restore/${rev.id}`, { method: "POST" });
          if (!res.ok) { toast(errorText(res.data, "Could not restore the revision."), true); return; }
          applySavedDesign(design, res.data);
          design.revisions = res.data.revisions || [];
          toast(`Restored version ${rev.version}.`);
          hooks.onRender();
        } }, "Restore"))));
    });
    revBox.append(table);
    revBox.append(h("p", { class: "note" }, "Restoring creates a new revision with the earlier content, so no history is lost."));
  }

  const saveButton = h("button", { class: "link-btn", style: { color: "var(--ink)", border: "1px solid var(--ln)", padding: "7px 12px" }, onclick: async () => {
    const name = (nameInput.value || "").trim();
    if (!name) { msg.textContent = "Give the design a name."; return; }
    msg.textContent = "Saving…";
    const body = {
      name, project_id: projectSelect.value ? Number(projectSelect.value) : null,
      concept_id: design.concept.id, concept_name: design.concept.name,
      style: design.brief.style || "contemporary", roof: design.roof,
      brief: JSON.parse(JSON.stringify(design.brief)), layout: JSON.parse(JSON.stringify(layout)),
      notes: design.concept.why || "",
    };
    try {
      let res;
      if (design.savedId) res = await api("/designs/" + design.savedId, { method: "PATCH", body: { ...body, concept_id: body.concept_id, concept_name: body.concept_name, revision_note: "Edited in Architect workspace" } });
      else res = await api("/designs", { method: "POST", body });
      if (!res.ok) { msg.textContent = errorText(res.data, "Could not save the design."); return; }
      design.savedId = res.data.id;
      design.savedName = res.data.name;
      design.savedProjectId = res.data.project_id || null;
      design.revisions = res.data.revisions || [];
      draftName = name;
      msg.textContent = `Saved as design #${res.data.id} (version ${res.data.version}). Preliminary concept only — not a construction drawing.`;
      toast("Design saved.");
      hooks.onRender();
    } catch (error) { msg.textContent = error.message; }
  } }, design.savedId ? "Save new revision of this design" : "Save design");

  const newButton = h("button", { class: "link-btn", style: { color: "var(--ink)", border: "1px solid var(--ln)", padding: "7px 12px" }, onclick: () => {
    design.savedId = null; design.savedName = ""; design.revisions = [];
    draftName = "";
    hooks.onRender();
  } }, "Save as a new design");

  card.append(
    h("div", { class: "row" },
      h("label", { style: { flex: "1 1 220px" } }, "Design name"),
      h("label", { style: { flex: "1 1 180px" } }, "Project")),
    h("div", { class: "row" }, nameInput, projectSelect),
    h("div", { class: "row" }, saveButton, design.savedId ? newButton : null),
    msg,
  );
  const revBox = h("div", { class: "dt-revisions" });
  card.append(revBox);
  if (design.savedId) { revBox.append(h("p", { class: "note" }, "Loading revisions…")); refreshRevisions(); }
  drawRevisions(revBox);
  return card;
}

function myDesignsCard(design, seq) {
  const card = h("div", { class: "card" });
  card.append(h("h3", {}, "My saved designs"));
  const box = h("div");
  card.append(box);
  if (!isSignedIn()) { box.append(h("p", { class: "note" }, "Sign in to load saved designs.")); return card; }
  box.append(h("p", { class: "note" }, "Loading…"));
  api("/designs/mine").then((r) => {
    if (seq !== renderSeq) return;
    box.replaceChildren();
    if (!r.ok) { box.append(h("p", { class: "note" }, "Could not load saved designs.")); return; }
    if (!r.data.length) { box.append(h("p", { class: "note" }, "No saved designs yet.")); return; }
    const table = h("table");
    table.append(h("tr", {}, ["Design", "Concept", "Version", "Updated", "Actions"].map((t) => h("th", {}, t))));
    r.data.forEach((saved) => {
      table.append(h("tr", {},
        h("td", {}, saved.name), h("td", {}, `${saved.concept_id}. ${saved.concept_name}`), h("td", {}, "v" + saved.version),
        h("td", {}, String(saved.updated_at || "").slice(0, 10)),
        h("td", {},
          h("button", { class: "link-btn", style: { color: "var(--ink)", border: "1px solid var(--ln)", padding: "3px 8px", marginRight: "4px" }, onclick: () => {
            applySavedDesign(design, saved);
            design.revisions = [];
            toast(`Loaded "${saved.name}" into the selected concept.`);
            hooks.onRender();
          } }, "Load"),
          h("button", { class: "link-btn", style: { color: "var(--danger)", border: "1px solid var(--ln)", padding: "3px 8px" }, onclick: async () => {
            if (!confirm(`Delete saved design "${saved.name}"? This cannot be undone.`)) return;
            const res = await api("/designs/" + saved.id, { method: "DELETE" });
            if (!res.ok) { toast(errorText(res.data, "Could not delete the design."), true); return; }
            if (design.savedId === saved.id) { design.savedId = null; design.savedName = ""; }
            toast("Design deleted.");
            hooks.onRender();
          } }, "Delete"))));
    });
    box.append(table);
  }).catch(() => { if (seq === renderSeq) box.replaceChildren(h("p", { class: "note" }, "Could not reach the server to load saved designs.")); });
  return card;
}

/** Called from the controller's render cycle. Rebuilds #designtools for the selected concept. */
export function renderDesignTools(design, cost) {
  const holder = $("#designtools");
  if (!holder) return;
  const seq = ++renderSeq;
  holder.replaceChildren();
  holder.append(h("h2", {}, "Design tools"));
  holder.append(h("p", { class: "note" }, "Preliminary concept from rule-based templates (DEMO MODE, no AI model and no CAD kernel). It is editable and associated with a project when saved. It is not a construction drawing, is not structurally checked and has no regulatory approval."));
  if (!design) return;
  const layout = cost.layout;
  holder.append(roomEditor(design, layout));
  holder.append(compareTable());
  holder.append(saveCard(design, layout, seq));
  holder.append(myDesignsCard(design, seq));
  holder.append(estimateLink(design, cost));
  if (isSignedIn() && projectsCache === null) {
    // Load the project list once, then rebuild this panel so the project select fills.
    projectsCache = [];
    api("/projects").then((r) => {
      projectsCache = r.ok ? r.data : [];
      const selected = currentDesign();
      if (selected && $("#designtools") && seq === renderSeq) renderDesignTools(selected, estimateCost(selected));
    }).catch(() => { projectsCache = []; });
  }
}
