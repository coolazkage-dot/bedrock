/* Professional section of My Profile: business, experience, qualifications, registration, services, areas, portfolio, availability.
   Saves to PATCH /users/professional-profile. Shows submitted vs verified (see pro-widgets.js). */
window.ProfilePro = (() => {
  const { $, h, busy, toast, showApiError } = UI;
  async function mount(root, opts) {
    let data = await Bedrock.api("/users/professional-profile"), p = data.profile, saving = false; root.hidden = false;
    const text = (id, label, val, extra = {}) => h("div", { class: "field" }, h("label", { for: id }, label), h("input", { id, value: val ?? "", ...extra }), h("div", { class: "err", id: id + "-err", role: "alert" }));
    const sel = (id, label, list, cur) => { const s = h("select", { id }); UI.fillSelect(s, list, cur); return h("div", { class: "field" }, h("label", { for: id }, label), s, h("div", { class: "err", id: id + "-err", role: "alert" })); };
    const svc = ProWidgets.tagEditor("services", "Services offered", opts.services, p.services), areas = ProWidgets.tagEditor("service_areas", "Service areas", opts.provinces, p.service_areas), spec = ProWidgets.tagEditor("specialisations", "Specialisations", [], p.specialisations);
    let quals = p.qualifications.map(x => ({ ...x })), port = p.portfolio.map(x => ({ ...x }));
    const qBox = h("div"), pBox = h("div");
    const drawQ = () => qBox.replaceChildren(...quals.map((q, n) => h("div", { class: "row3", style: "align-items:end" },
      h("div", { class: "field" }, h("label", { for: "qt" + n }, "Qualification"), h("input", { id: "qt" + n, value: q.title, oninput: e => { q.title = e.target.value; } })),
      h("div", { class: "field" }, h("label", { for: "qi" + n }, "Institution"), h("input", { id: "qi" + n, value: q.institution || "", oninput: e => { q.institution = e.target.value; } })),
      h("div", { class: "field", style: "display:flex;gap:8px;align-items:end" }, h("div", { style: "flex:1" }, h("label", { for: "qy" + n }, "Year"), h("input", { id: "qy" + n, type: "number", value: q.year ?? "", oninput: e => { q.year = e.target.value === "" ? null : Number(e.target.value); } })),
        h("button", { type: "button", class: "btn sm danger", "aria-label": "Remove qualification " + (n + 1), onclick: () => { quals.splice(n, 1); drawQ(); } }, "Remove")))));
    const drawP = () => pBox.replaceChildren(...port.map((it, n) => { const file = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp", "aria-label": "Picture for portfolio item " + (n + 1) });
      file.onchange = async () => { try { it.image = await UI.shrinkImage(file.files[0], 640, .78); drawP(); } catch (e) { toast(e.message, true); } };
      return h("div", { class: "card", style: "background:var(--sf2)" }, h("div", { class: "row" }, h("div", { class: "field" }, h("label", { for: "pt" + n }, "Project title"), h("input", { id: "pt" + n, maxlength: 80, value: it.title, oninput: e => { it.title = e.target.value; } })),
        h("div", { class: "field" }, h("label", { for: "pu" + n }, "Link (optional)"), h("input", { id: "pu" + n, placeholder: "https://", value: it.url || "", oninput: e => { it.url = e.target.value; } }))),
        h("div", { class: "field" }, h("label", { for: "pd" + n }, "Description"), h("textarea", { id: "pd" + n, maxlength: 400, oninput: e => { it.description = e.target.value; }, value: it.description || "" })),
        it.image ? h("img", { src: it.image, alt: "", style: "max-width:240px;border-radius:6px;display:block;margin-bottom:8px" }) : null,
        h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" }, file, it.image ? h("button", { type: "button", class: "btn sm ghost", onclick: () => { it.image = ""; drawP(); } }, "Remove picture") : null, h("button", { type: "button", class: "btn sm danger", onclick: () => { port.splice(n, 1); drawP(); } }, "Remove item"))); }));
    drawQ(); drawP();
    const verif = h("div"), draw = () => verif.replaceChildren(ProWidgets.verificationPanel(data.verification));
    draw();
    const form = h("form", { class: "card", novalidate: true }, h("h2", {}, "Professional profile"),
      h("div", { class: "note" }, "Everything on this form is your own statement. It is shown as ", h("b", {}, "submitted"), " until BEDROCK verifies it. If you change a verified detail, that verification step is reset."),
      h("h3", {}, "Business"), h("div", { class: "row" }, text("business_name", "Business name", p.business_name, { maxlength: 120 }), sel("business_type", "Business type", opts.business_types.map(b => ({ value: b, label: b[0].toUpperCase() + b.slice(1) })), p.business_type)),
      h("div", { class: "row" }, text("business_registration_no", "Company registration number (if any)", p.business_registration_no, { maxlength: 60 }), text("website", "Website", p.website, { placeholder: "https://", maxlength: 300 })),
      h("h3", {}, "Experience and availability"), h("div", { class: "row" }, text("experience_years", "Years of experience", p.experience_years, { type: "number", min: 0, max: 70 }),
        sel("availability", "Currently accepting projects?", [{ value: "accepting", label: "Yes, accepting projects" }, { value: "limited", label: "Limited availability" }, { value: "not_accepting", label: "Not at the moment" }], p.availability)),
      h("h3", {}, "Professional registration"), h("div", { class: "row" }, text("registration_body", "Registration body", p.registration_body, { placeholder: "e.g. Zimbabwe Institute of Architects", maxlength: 120 }), text("registration_number", "Registration number", p.registration_number, { maxlength: 60 })),
      h("h3", {}, "Qualifications"), qBox, h("button", { type: "button", class: "btn sm ghost", onclick: () => { if (quals.length < 20) { quals.push({ title: "", institution: "", year: null }); drawQ(); } } }, "+ Add qualification"),
      h("h3", { style: "margin-top:18px" }, "Services and areas"), svc.el, areas.el, spec.el,
      h("h3", {}, "Portfolio"), pBox, h("button", { type: "button", class: "btn sm ghost", onclick: () => { if (port.length < 12) { port.push({ title: "", description: "", url: "", image: "" }); drawP(); } } }, "+ Add portfolio item"),
      h("div", { style: "margin-top:18px" }, h("button", { class: "btn primary", type: "submit", id: "save-pro" }, "Save professional profile")));
    form.addEventListener("submit", async e => {
      e.preventDefault(); if (saving) return; UI.clearErrors(form); const v = id => $("#" + id, form).value.trim();
      const body = { business_name: v("business_name"), business_type: v("business_type"), business_registration_no: v("business_registration_no"), website: v("website"), experience_years: v("experience_years") === "" ? null : Number(v("experience_years")),
        availability: v("availability"), registration_body: v("registration_body"), registration_number: v("registration_number"), services: svc.get(), service_areas: areas.get(), specialisations: spec.get(),
        qualifications: quals.filter(q => q.title.trim()).map(q => ({ title: q.title.trim(), institution: (q.institution || "").trim(), year: q.year })), portfolio: port.filter(i => i.title.trim()).map(i => ({ title: i.title.trim(), description: (i.description || "").trim(), url: (i.url || "").trim(), image: i.image || "" })) };
      saving = true; const b = $("#save-pro", form); busy(b, true, "Saving…");
      try { data = await Bedrock.api("/users/professional-profile", { method: "PATCH", body }); draw(); toast(data.reset_verification.length ? "Saved. Verification was reset for: " + data.reset_verification.join(", ") + "." : "Professional profile saved."); }
      catch (x) { showApiError(x, form, $("#banner")); toast(x.message, true); }
      saving = false; busy(b, false);
    });
    root.replaceChildren(verif, form);
  }
  return { mount };
})();
