/* Settings shell. Each section file calls Settings.register({id, title, visible(ctx), render(root, ctx)}).
   ctx = { me, profile, prefs, notes, opts, account, roles, isPro }. Section order = order of the <script> tags in settings.html. */
window.Settings = (() => {
  const { h, toast } = UI, sections = [];
  const register = s => sections.push(s);
  // save one or more preferences (PATCH /users/preferences); on failure the old value is put back by the caller
  async function savePrefs(ctx, patch, quiet) {
    try { ctx.prefs = await Bedrock.api("/users/preferences", { method: "PATCH", body: patch }); Bedrock.applyPrefs(ctx.prefs); if (!quiet) toast("Saved."); return true; }
    catch (e) { toast(e.message, true); return false; }
  }
  const sw = (id, label, desc, checked, onchange) => h("label", { class: "switch", for: id }, h("span", {}, h("b", { style: "display:block;font-weight:600" }, label), desc ? h("span", { class: "mut" }, desc) : null), h("input", { id, type: "checkbox", role: "switch", checked, onchange: e => onchange(e.target.checked, e.target) }));
  const seg = (name, label, items, cur, onchange) => h("fieldset", { style: "border:0;padding:0;margin:0 0 var(--gap)" }, h("legend", { class: "lbl" }, label), h("div", { class: "seg" }, items.map(([v, l, extra]) =>
    h("label", {}, h("input", { type: "radio", name, value: v, checked: v === cur, onchange: () => onchange(v) }), h("span", {}, extra || null, l)))));
  const field = (id, label, input, hint) => h("div", { class: "field" }, h("label", { for: id }, label), input, hint ? h("div", { class: "hint" }, hint) : null, h("div", { class: "err", id: id + "-err", role: "alert" }));
  return { sections, register, savePrefs, sw, seg, field };
})();
