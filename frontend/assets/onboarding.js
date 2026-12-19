/* Onboarding engine: shows one step at a time, saves each step to PUT /users/onboarding/{kind}.
   Professional answers are ALSO written into the real professional profile (PATCH /users/professional-profile). */
(() => {
  const { $, h, err, clearErrors, busy } = UI; const q = new URLSearchParams(location.search);
  let kind, steps, opts, i = 0, data = {}, saving = false, summary;

  const fieldEl = (f, val) => {
    const lab = h("label", { for: f.id }, f.label), wrap = h("div", { class: "field" });
    let inp;
    if (f.type === "chips") {
      const list = typeof f.options === "string" ? opts[f.options] : f.options, cur = Array.isArray(val) ? val : [];
      wrap.append(h("div", { class: "lbl", id: f.id + "-l" }, f.label), h("div", { class: "chips", role: "group", "aria-labelledby": f.id + "-l", id: f.id }, list.map(o => h("label", { class: "chip" }, h("input", { type: "checkbox", value: o, checked: cur.includes(o) }), h("span", {}, o)))));
    } else {
      if (f.type === "textarea") inp = h("textarea", { id: f.id, placeholder: f.placeholder, maxlength: 500, value: val || "" });
      else if (f.type === "select") { inp = h("select", { id: f.id }); const list = typeof f.options === "string" ? opts[f.options] : f.options; UI.fillSelect(inp, [{ value: "", label: "Choose…" }, ...list.map(o => typeof o === "string" ? { value: o, label: o } : o)], val || ""); }
      else inp = h("input", { id: f.id, type: f.type, placeholder: f.placeholder, min: f.min, max: f.max, value: val ?? "", inputmode: f.type === "number" ? "numeric" : null });
      wrap.append(lab, inp);
    }
    wrap.append(h("div", { class: "err", id: f.id + "-err", role: "alert" })); return wrap;
  };
  const read = f => f.type === "chips" ? [...$("#" + f.id).querySelectorAll("input:checked")].map(x => x.value) : f.type === "number" ? ($("#" + f.id).value === "" ? "" : Number($("#" + f.id).value)) : $("#" + f.id).value.trim();

  function render() {
    const s = steps[i]; $("#kicker").textContent = (kind === "professional" ? "Professional setup" : "Customer setup") + " · step " + (i + 1) + " of " + steps.length;
    $("#steps").replaceChildren(...steps.map((_, n) => h("li", { class: n <= i ? "on" : "" })));
    $("#title").textContent = s.title; $("#lead").textContent = s.lead; $("#fields").replaceChildren(...s.fields.map(f => fieldEl(f, data[f.id])));
    $("#back").hidden = i === 0; $("#next").textContent = i === steps.length - 1 ? "Finish" : "Next"; clearErrors($("#f")); $("#title").focus();
  }
  async function toProfile(s, vals) {  // professional answers go into the real professional profile
    const p = {};
    for (const k of ["services", "service_areas", "registration_body", "registration_number", "business_name", "availability"]) if (k in vals && vals[k] !== "" && vals[k] !== undefined) p[k] = vals[k];
    if (vals.experience_years !== undefined && vals.experience_years !== "") p.experience_years = vals.experience_years;
    const cur = (await Bedrock.api("/users/professional-profile")).profile;
    if (vals.q_title) { const quals = cur.qualifications.slice(); if (!quals.some(x => x.title === vals.q_title)) quals.push({ title: vals.q_title, institution: vals.q_institution || "", year: vals.q_year === "" ? null : vals.q_year }); p.qualifications = quals; }
    if (vals.portfolio_url) { const pf = cur.portfolio.slice(); if (!pf.some(x => x.url === vals.portfolio_url)) pf.push({ title: "Portfolio link", description: "", url: vals.portfolio_url, image: "" }); p.portfolio = pf; if (!cur.website) p.website = vals.portfolio_url; }
    if (Object.keys(p).length) await Bedrock.api("/users/professional-profile", { method: "PATCH", body: p });
  }
  async function save(skipStep, done) {
    if (saving) return; clearErrors($("#f")); $("#banner").textContent = ""; const s = steps[i], vals = {};
    if (!skipStep) s.fields.forEach(f => { vals[f.id] = read(f); });
    saving = true; const btn = $("#next"); busy(btn, true, "Saving…");
    try {
      if (!skipStep && kind === "professional") await toProfile(s, vals);
      Object.assign(data, vals);
      await Bedrock.api("/users/onboarding/" + kind, { method: "PUT", body: { data: vals, step: Math.min(i + 1, steps.length), completed: done } });
      if (done) return finish(); i++; render();
    } catch (e) { UI.showApiError(e, $("#f"), $("#banner")); }
    saving = false; busy(btn, false);
  }
  function finish() {
    $("#f").hidden = true; $("#steps").hidden = true; $("#kicker").hidden = true; $("#end").hidden = false;
    $("#end-p").textContent = kind === "professional" ? "Your professional profile has been started. Add credentials and portfolio pictures from your profile. They show as submitted until BEDROCK verifies them." : "Your preferences are saved. You can change them any time in Settings.";
    const other = kind === "professional" ? "customer" : "professional";
    if (summary && summary[other] === "pending") { const a = $("#other"); a.hidden = false; a.textContent = other === "professional" ? "Also set up my professional profile" : "Also set up my customer profile"; a.href = "onboarding.html?kind=" + other; }
    $("#end h1").focus?.();
  }
  $("#f").addEventListener("submit", e => { e.preventDefault(); save(false, i === steps.length - 1); });
  $("#skip").onclick = () => (i === steps.length - 1 ? save(true, true) : save(true, false));
  $("#back").onclick = () => { i--; render(); };
  $("#skipall").onclick = async e => { e.preventDefault(); try { await Bedrock.api("/users/onboarding/" + kind, { method: "PUT", body: { skipped: true, step: i } }); } catch {} location.href = "dashboards.html"; };

  (async () => {
    const me = await Bedrock.requireAuth(); Bedrock.loadPrefs().catch(() => {});
    try {
      [opts, summary] = await Promise.all([Bedrock.api("/meta/options", { auth: false }), Bedrock.api("/users/onboarding")]);
      kind = q.get("kind") || (me.workspace === "professional" ? "professional" : "customer");
      if (summary[kind] === "not_applicable") kind = summary.customer !== "not_applicable" ? "customer" : "professional";
      steps = OnboardingSteps[kind]; const st = await Bedrock.api("/users/onboarding/" + kind); data = st.data || {}; i = Math.min(st.step || 0, steps.length - 1);
      if (st.state === "done") return finish(); render();
    } catch (e) { $("#banner").textContent = e.message; $("#f").hidden = true; }
  })();
})();
