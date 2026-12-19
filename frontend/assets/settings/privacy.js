/* E. Privacy: who can see your profile, contact details and portfolio, and how you want to be contacted. */
Settings.register({ id: "privacy", title: "Privacy", render(root, ctx) {
  const { h, toast, fillSelect } = UI, LV = { public: "Anyone", members: "Signed-in BEDROCK members only", private: "Only me" };
  const dd = (id, label, key, hint) => { const s = h("select", { id }); fillSelect(s, ctx.opts.visibility.map(v => ({ value: v, label: LV[v] })), ctx.prefs[key]); s.onchange = async () => { const old = ctx.prefs[key]; if (!(await Settings.savePrefs(ctx, { [key]: s.value }))) s.value = old; }; return Settings.field(id, label, s, hint); };
  const cm = h("div", { class: "chips", role: "group", "aria-labelledby": "cm-l" }, ctx.opts.comm_methods.map(m => h("label", { class: "chip" }, h("input", { type: "checkbox", value: m, checked: ctx.profile.comm_methods.includes(m), onchange: async () => { const v = [...cm.querySelectorAll("input:checked")].map(i => i.value);
    try { ctx.profile = await Bedrock.api("/users/profile", { method: "PATCH", body: { comm_methods: v } }); toast("Saved."); } catch (e) { toast(e.message, true); } } }), h("span", {}, { email: "Email", phone: "Phone call", whatsapp: "WhatsApp", in_app: "In the app" }[m]))));
  root.append(h("div", { class: "card" }, h("h2", {}, "Privacy"), dd("pv", "Who can see my profile", "profile_visibility", "A private profile cannot be opened by anyone else."), dd("pp", "Who can see my portfolio", "portfolio_visibility"),
    h("h3", {}, "Contact information"), Settings.sw("se", "Show my email on my profile", "Off by default.", ctx.prefs.show_email, async (on, el) => { if (!(await Settings.savePrefs(ctx, { show_email: on }))) el.checked = !on; }),
    Settings.sw("sp", "Show my phone number on my profile", "Off by default.", ctx.prefs.show_phone, async (on, el) => { if (!(await Settings.savePrefs(ctx, { show_phone: on }))) el.checked = !on; }),
    h("h3", { style: "margin-top:18px" }, "How I like to be contacted"), h("div", { class: "lbl", id: "cm-l", style: "font-weight:400" }, "Tick all that suit you."), cm,
    h("p", { class: "mut", style: "margin-top:14px" }, "Customers' names and contact details are never shown to professionals who receive a quotation request.")));
} });
