/* Sign-up page: loads the lists from the backend, validates, registers via POST /auth/register, signs the new user in, then goes to onboarding. */
(() => {
  const { $, h, err, clearErrors, showApiError, busy, pwToggle } = UI;
  const f = $("#f"), banner = $("#banner"); let sending = false, opts = null;
  Blueprint.start($("#bp")); pwToggle($("#password")); pwToggle($("#confirm_password"));

  function typeBox(t) { return h("label", { class: "type" }, h("input", { type: "checkbox", name: "account_types", value: t.key }), h("div", {}, h("b", {}, t.label), h("small", {}, t.hint))); }
  function syncProvince() {
    const zw = $("#country").value === "Zimbabwe";
    UI.fillSelect($("#province"), zw ? [{ value: "", label: "Choose province" }, ...opts.provinces.map(p => ({ value: p, label: p }))] : [{ value: "", label: "Not applicable" }]);
    $("#province").disabled = !zw;
  }
  (async () => {
    try {
      opts = await Bedrock.api("/meta/options", { auth: false });
      UI.fillSelect($("#country"), opts.countries, "Zimbabwe"); syncProvince(); $("#country").onchange = syncProvince;
      opts.account_types.filter(t => t.kind === "customer").forEach(t => $("#t-customer").append(typeBox(t)));
      opts.account_types.filter(t => t.kind === "professional").forEach(t => $("#t-professional").append(typeBox(t)));
    } catch (e) { banner.textContent = e.message; $("#go").disabled = true; }
  })();

  const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  function validate() {
    clearErrors(f); let first = null, failed = false; const bad = (id, m) => { err(id, m); failed = true; first = first || $("#" + id) || f.querySelector("[name=" + id + "]"); };
    const v = id => $("#" + id).value.trim();
    if (!v("first_name")) bad("first_name", "Enter your first name."); if (!v("last_name")) bad("last_name", "Enter your last name.");
    if (!v("email")) bad("email", "Enter your email address."); else if (!EMAIL.test(v("email"))) bad("email", "Enter a valid email address, like name@example.com.");
    const digits = v("phone").replace(/\D/g, "").length; if (!v("phone")) bad("phone", "Enter your phone number."); else if (digits < 7 || !/^\+?[0-9 ()\-]+$/.test(v("phone"))) bad("phone", "Enter a valid phone number, for example +263 77 123 4567.");
    if ($("#country").value === "Zimbabwe" && !$("#province").value) bad("province", "Choose your province."); if (!v("city")) bad("city", "Enter your city or town.");
    if (!f.querySelector("[name=account_types]:checked")) bad("account_types", "Choose at least one option.");
    if (!/^[A-Za-z0-9][A-Za-z0-9._-]{2,29}$/.test(v("username"))) bad("username", "Use 3 to 30 letters, numbers, dots, dashes or underscores.");
    const pw = $("#password").value; if (pw.length < 12) bad("password", "Use at least 12 characters.");
    if (!$("#confirm_password").value) bad("confirm_password", "Type your password again."); else if ($("#confirm_password").value !== pw) bad("confirm_password", "The passwords do not match.");
    if (!$("#accept_terms").checked) bad("accept_terms", "Please accept the Terms and Privacy Policy to continue.");
    if (first) first.focus(); return !failed;
  }
  f.addEventListener("submit", async e => {
    e.preventDefault(); if (sending) return; banner.textContent = ""; if (!validate()) return;   // one submission at a time
    sending = true; const btn = $("#go"); busy(btn, true, "Creating your account…");
    const v = id => $("#" + id).value.trim();
    try {
      const r = await Bedrock.api("/auth/register", { method: "POST", auth: false, body: {
        first_name: v("first_name"), last_name: v("last_name"), username: v("username"), email: v("email"), phone: v("phone"), password: $("#password").value, confirm_password: $("#confirm_password").value,
        country: $("#country").value, province: $("#province").value, city: v("city"), accept_terms: true, account_types: [...f.querySelectorAll("[name=account_types]:checked")].map(i => i.value) } });
      const lg = await Bedrock.api("/auth/login", { method: "POST", auth: false, body: { identifier: v("username"), password: $("#password").value } });
      Bedrock.setToken(lg.access_token, false);
      f.hidden = true; banner.hidden = true; $("#done").hidden = false; $("#done-h").textContent = "Welcome to BEDROCK, " + v("first_name") + "."; $("#done-a").href = r.next; $("#done-h").parentElement.scrollIntoView();
      setTimeout(() => { location.href = r.next; }, 1600);
    } catch (x) { showApiError(x, f, banner); sending = false; busy(btn, false); }
  });
})();
