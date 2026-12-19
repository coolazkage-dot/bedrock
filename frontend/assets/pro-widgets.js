/* Widgets shared by My Profile and Settings > Professional: tag editor and the verification panel. */
window.ProWidgets = (() => {
  const { h } = UI;
  // chips for suggested values plus anything the person adds. get() returns the ticked values.
  function tagEditor(id, label, suggestions, selected) {
    const all = [...new Set([...(suggestions || []), ...(selected || [])])], box = h("div", { class: "chips", role: "group", "aria-labelledby": id + "-l", id });
    const add = v => box.append(h("label", { class: "chip" }, h("input", { type: "checkbox", value: v, checked: (selected || []).includes(v) || v === add.last }), h("span", {}, v)));
    all.forEach(v => add(v));
    const inp = h("input", { id: id + "-new", placeholder: "Add your own…", maxlength: 60, "aria-label": "Add your own to " + label }), btn = h("button", { type: "button", class: "btn sm ghost" }, "Add");
    const doAdd = () => { const v = inp.value.trim(); if (!v) return; if ([...box.querySelectorAll("input")].some(x => x.value.toLowerCase() === v.toLowerCase())) { inp.value = ""; return; } add.last = v; add(v); add.last = null; inp.value = ""; };
    btn.onclick = doAdd; inp.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); doAdd(); } });
    const el = h("div", { class: "field" }, h("div", { class: "lbl", id: id + "-l" }, label), box, h("div", { style: "display:flex;gap:8px;margin-top:8px;max-width:420px" }, inp, btn), h("div", { class: "err", id: id + "-err", role: "alert" }));
    return { el, get: () => [...box.querySelectorAll("input:checked")].map(x => x.value) };
  }
  const STEP = { identity: "Identity", business: "Business details", qualifications: "Qualifications", registration: "Professional registration", portfolio: "Portfolio" };
  const STATE = { verified: ["tag ok", "Verified by BEDROCK"], submitted: ["tag sub", "Submitted by you, not yet verified"], not_submitted: ["tag no", "Not submitted"] };
  function verificationPanel(rows, note) {
    return h("div", { class: "card", id: "verif" }, h("h2", {}, "Verification status"),
      h("p", { class: "mut" }, "What you submit and what BEDROCK has verified are kept apart. A step turns green only after a BEDROCK administrator has checked real evidence."),
      rows.map(r => h("div", { style: "margin-bottom:12px" }, h("b", {}, r.label), h("div", {}, h("span", { class: "tag" }, "Registered account"),
        Object.entries(r.steps).map(([k, s]) => h("span", { class: STATE[s][0], title: STEP[k] + ": " + STATE[s][1] }, STEP[k] + ": " + STATE[s][1]))))),
      h("p", { class: "mut" }, note || "To start a check, send the details through ", h("a", { href: "settings.html#help" }, "Contact support"), "."));
  }
  return { tagEditor, verificationPanel };
})();
