/* My Profile page: personal details, avatar, communication methods. Professional section is in profile-pro.js. */
(() => {
  const { $, h, err, clearErrors, showApiError, busy, toast } = UI; let prof, opts, saving = false;
  const IDS = ["first_name", "last_name", "display_name", "username", "phone", "country", "province", "city", "bio"];
  $("#out").onclick = e => { e.preventDefault(); Bedrock.signOut(); };

  function head() {
    const file = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp", class: "sr", id: "pic" });
    file.onchange = async () => { if (!file.files[0]) return; try { const img = await UI.shrinkImage(file.files[0], 256); prof = await Bedrock.api("/users/profile", { method: "PATCH", body: { avatar: img } }); head(); toast("Profile picture updated."); } catch (e) { toast(e.message, true); } };
    const rm = h("button", { type: "button", class: "btn sm ghost", onclick: async () => { prof = await Bedrock.api("/users/profile", { method: "PATCH", body: { avatar: "" } }); head(); toast("Picture removed."); } }, "Remove picture");
    $("#head").replaceChildren(UI.avatar(prof, "lg"), h("div", { style: "flex:1;min-width:200px" }, h("h1", { style: "margin:0" }, prof.display_name), h("div", { class: "mut" }, prof.username ? "@" + prof.username : "No username yet. Add one below."),
      h("div", { style: "margin-top:8px;display:flex;gap:8px;flex-wrap:wrap" }, h("label", { class: "btn sm", for: "pic", tabindex: "0", onkeydown: e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); file.click(); } } }, prof.avatar ? "Change picture" : "Add picture"), file, prof.avatar ? rm : null)));
  }
  function provinceList() { const zw = $("#country").value === "Zimbabwe"; UI.fillSelect($("#province"), zw ? [{ value: "", label: "Choose province" }, ...opts.provinces] : [{ value: "", label: "Not applicable" }], zw ? prof.province : ""); $("#province").disabled = !zw; }
  function fill() {
    IDS.forEach(k => { if (k !== "country" && k !== "province") $("#" + k).value = prof[k] || ""; }); $("#email").value = prof.email;
    UI.fillSelect($("#country"), opts.countries, prof.country); provinceList(); $("#country").onchange = provinceList;
    $("#comm_methods").replaceChildren(...opts.comm_methods.map(m => h("label", { class: "chip" }, h("input", { type: "checkbox", value: m, checked: prof.comm_methods.includes(m) }), h("span", {}, { email: "Email", phone: "Phone call", whatsapp: "WhatsApp", in_app: "In the app" }[m] || m))));
    $("#types").replaceChildren(...prof.account_types.map(t => h("span", { class: "tag" }, opts.account_types.find(x => x.key === t)?.label || t)), prof.account_types.length ? "" : h("span", { class: "mut" }, "None yet."));
    const c = () => { $("#bio-count").textContent = $("#bio").value.length + " / 600"; }; $("#bio").oninput = c; c();
  }
  $("#pf").addEventListener("submit", async e => {
    e.preventDefault(); if (saving) return; clearErrors($("#pf")); $("#banner").textContent = "";
    const body = {}; IDS.forEach(k => { body[k] = $("#" + k).value.trim(); }); body.comm_methods = [...$("#comm_methods").querySelectorAll("input:checked")].map(x => x.value);
    if (!body.first_name) return err("first_name", "Enter your first name.");
    saving = true; busy($("#save"), true, "Saving…");
    try { prof = await Bedrock.api("/users/profile", { method: "PATCH", body }); head(); fill(); toast("Profile saved."); } catch (x) { showApiError(x, $("#pf"), $("#banner")); }
    saving = false; busy($("#save"), false);
  });
  (async () => {
    await Bedrock.requireAuth(); Bedrock.loadPrefs().catch(() => {});
    try { [prof, opts] = await Promise.all([Bedrock.api("/users/profile"), Bedrock.api("/meta/options", { auth: false })]); head(); fill();
      try { await ProfilePro.mount($("#pro"), opts); } catch (e) { if (e.status !== 403) throw e; }   // 403 = no professional account type: section stays hidden
    } catch (e) { $("#banner").textContent = e.message; }
  })();
})();
