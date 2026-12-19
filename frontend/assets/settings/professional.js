/* F. Professional settings (only for accounts with a professional role): business name, services, locations, availability, verification status. */
Settings.register({ id: "professional", title: "Professional", visible: ctx => ctx.isPro, async render(root, ctx) {
  const { h, $, busy, toast, showApiError } = UI; let d;
  try { d = await Bedrock.api("/users/professional-profile"); } catch (e) { root.append(h("div", { class: "banner" }, e.message)); return; }
  const p = d.profile, svc = ProWidgets.tagEditor("p_services", "Services offered", ctx.opts.services, p.services), areas = ProWidgets.tagEditor("p_areas", "Service locations", ctx.opts.provinces, p.service_areas);
  const name = h("input", { id: "p_name", value: p.business_name, maxlength: 120 }), av = h("select", { id: "p_av" }); UI.fillSelect(av, [{ value: "accepting", label: "Accepting projects" }, { value: "limited", label: "Limited availability" }, { value: "not_accepting", label: "Not accepting projects" }], p.availability);
  const f = h("form", { class: "card", novalidate: true }, h("h2", {}, "Professional settings"), Settings.field("p_name", "Business name", name), Settings.field("p_av", "Availability", av), svc.el, areas.el,
    h("p", { class: "mut" }, "Portfolio, qualifications and registration details are managed in ", h("a", { href: "profile.html" }, "My profile"), "."), h("button", { class: "btn primary", id: "p-save", type: "submit" }, "Save professional settings"));
  const verif = h("div"); const draw = () => verif.replaceChildren(ProWidgets.verificationPanel(d.verification)); draw();
  f.addEventListener("submit", async e => { e.preventDefault(); busy($("#p-save", f), true, "Saving…");
    try { d = await Bedrock.api("/users/professional-profile", { method: "PATCH", body: { business_name: name.value.trim(), availability: av.value, services: svc.get(), service_areas: areas.get() } }); draw(); toast(d.reset_verification.length ? "Saved. Verification reset for: " + d.reset_verification.join(", ") + "." : "Saved."); }
    catch (x) { showApiError(x, f, $("#banner")); toast(x.message, true); } busy($("#p-save", f), false); });
  root.append(f, verif);
} });
