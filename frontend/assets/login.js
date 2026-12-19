/* Login page: POST /auth/login (email or username), then go to ?next=..., onboarding (first time) or the dashboards. Also the forgot-password panel. */
(() => {
  const { $, err, clearErrors, showApiError, busy, pwToggle } = UI;
  const f = $("#f"), banner = $("#banner"); let sending = false;
  Blueprint.start($("#bp")); pwToggle($("#password"));
  const q = new URLSearchParams(location.search);
  if (q.get("expired")) { banner.textContent = "Your session has ended. Please sign in again."; }
  if (Bedrock.token()) { Bedrock.api("/me").then(() => { location.replace(Bedrock.safeNext(q.get("next")) || "dashboards.html"); }).catch(() => {}); }  // already signed in

  f.addEventListener("submit", async e => {
    e.preventDefault(); if (sending) return; banner.textContent = ""; clearErrors(f);
    const id = $("#identifier").value.trim(), pw = $("#password").value; let bad = false;
    if (!id) { err("identifier", "Enter your email or username."); bad = true; } if (!pw) { err("password", "Enter your password."); bad = true; }
    if (bad) { f.querySelector("[aria-invalid=true]").focus(); return; }
    sending = true; busy($("#go"), true, "Signing in…");
    try {
      const remember = $("#remember").checked;
      const r = await Bedrock.api("/auth/login", { method: "POST", auth: false, body: { identifier: id, password: pw, remember } });
      Bedrock.setToken(r.access_token, remember);
      let dest = Bedrock.safeNext(q.get("next"));
      if (!dest) {  // first time in? offer the short setup for the workspace they will land in
        try { const ob = await Bedrock.api("/users/onboarding"), kind = r.workspace === "professional" ? "professional" : "customer"; dest = ob[kind] === "pending" ? "onboarding.html?kind=" + kind : "dashboards.html"; }
        catch { dest = "dashboards.html"; }
      }
      location.href = dest;
    } catch (x) { banner.textContent = x.message; sending = false; busy($("#go"), false); $("#password").value = ""; $("#password").focus(); }
  });

  const show = forgot => { $("#signin").hidden = forgot; $("#forgot").hidden = !forgot; (forgot ? $("#fid") : $("#identifier")).focus(); };
  $("#to-forgot").onclick = e => { e.preventDefault(); $("#fid").value = $("#identifier").value; show(true); };
  $("#to-signin").onclick = e => { e.preventDefault(); show(false); };
  $("#ff").addEventListener("submit", async e => {
    e.preventDefault(); clearErrors($("#ff")); const id = $("#fid").value.trim(); if (!id) return err("fid", "Enter your email or username.");
    busy($("#fgo"), true, "Sending…");
    try { await Bedrock.api("/auth/forgot-password", { method: "POST", auth: false, body: { identifier: id } });
      const b = $("#fbanner"); b.className = "banner okk"; b.textContent = "If that account exists, a reset link has been sent. Check your email."; }
    catch (x) { $("#fbanner").textContent = x.message; }
    busy($("#fgo"), false);
  });
})();
