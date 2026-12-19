/* D. Account: change email, phone, password; manage account roles; creation date and status; request deletion. */
Settings.register({ id: "account", title: "Account", render(root, ctx) {
  const { h, $, busy, toast, showApiError, clearErrors, pwToggle } = UI, acc = ctx.account;
  const when = iso => new Date(iso).toLocaleDateString("en-GB", { timeZone: ctx.prefs.timezone, day: "numeric", month: "long", year: "numeric" });
  const pwBox = (id, ac) => { const i = h("input", { id, type: "password", autocomplete: ac }); const w = h("div", { class: "pw" }, i); setTimeout(() => pwToggle(i)); return w; };
  const form = (title, kids, onSubmit, label) => { const f = h("form", { class: "card", novalidate: true }, h("h2", {}, title), kids, h("button", { class: "btn primary", type: "submit" }, label)); f.addEventListener("submit", async e => { e.preventDefault(); clearErrors(f); const b = f.querySelector("button[type=submit]"); busy(b, true, "Saving…"); try { await onSubmit(f); } catch (x) { showApiError(x, f, $("#banner")); toast(x.message, true); } busy(b, false); }); return f; };

  root.append(h("div", { class: "card" }, h("h2", {}, "Your account"), h("p", {}, h("b", {}, "Created: "), when(acc.created_at)), h("p", {}, h("b", {}, "Status: "), h("span", { class: acc.status === "active" ? "tag ok" : "tag sub", id: "status" }, acc.status === "active" ? "Active" : "Deletion requested")),
    h("p", { class: "mut" }, "For accounts made before profiles existed, the creation date is when the account record was first opened.")));

  root.append(form("Change email", [Settings.field("new_email", "New email address", h("input", { id: "new_email", type: "email", autocomplete: "email", value: "" }), "Current: " + acc.email), Settings.field("e_password", "Current password", pwBox("e_password", "current-password"))],
    async () => { const r = await Bedrock.api("/users/account/email", { method: "POST", body: { new_email: $("#new_email").value.trim(), password: $("#e_password").value } }); ctx.account.email = r.email; ctx.profile.email = r.email; $("#new_email").value = ""; $("#e_password").value = ""; toast("Email changed to " + r.email + "."); }, "Change email"));

  root.append(form("Change phone number", [Settings.field("phone", "Phone number", h("input", { id: "phone", type: "tel", autocomplete: "tel", value: ctx.profile.phone }))],
    async () => { ctx.profile = await Bedrock.api("/users/profile", { method: "PATCH", body: { phone: $("#phone").value.trim() } }); toast("Phone number saved."); }, "Save phone number"));

  root.append(form("Change password", [Settings.field("current_password", "Current password", pwBox("current_password", "current-password")), Settings.field("new_password", "New password", pwBox("new_password", "new-password"), "At least 12 characters. Other devices are signed out."), Settings.field("confirm_password", "Confirm new password", pwBox("confirm_password", "new-password"))],
    async () => { if ($("#new_password").value.length < 12) throw Object.assign(new Error("Use at least 12 characters."), { fields: { new_password: "Use at least 12 characters." } }); if ($("#new_password").value !== $("#confirm_password").value) throw Object.assign(new Error("The passwords do not match."), { fields: { confirm_password: "The passwords do not match." } });
      const r = await Bedrock.api("/users/account/password", { method: "POST", body: { current_password: $("#current_password").value, new_password: $("#new_password").value } }); Bedrock.setToken(r.access_token, Bedrock.remembered());
      ["current_password", "new_password", "confirm_password"].forEach(i => { $("#" + i).value = ""; }); toast("Password changed. Other devices were signed out."); }, "Change password"));

  // account roles
  const sel = new Set(ctx.roles.selected), group = k => ctx.roles.available.filter(t => t.kind === k).map(t => h("label", { class: "type" }, h("input", { type: "checkbox", value: t.key, checked: sel.has(t.key) }), h("div", {}, h("b", {}, t.label), h("small", {}, t.hint))));
  const rf = h("form", { class: "card", novalidate: true, id: "roles" }, h("h2", {}, "Account roles"), h("p", { class: "mut" }, "You can hold several roles on one account. Professional roles add a professional workspace."),
    h("div", { class: "lbl" }, "Personal"), h("div", { class: "types" }, group("customer")), h("div", { class: "lbl", style: "margin-top:12px" }, "Professional"), h("div", { class: "types" }, group("professional")), h("div", { class: "err", id: "account_types-err", role: "alert" }),
    h("div", { class: "note", style: "margin-top:12px" }, "Adding a professional role does not make you verified. A role that already has verified steps cannot be removed here. Contact support."), h("button", { class: "btn primary", type: "submit", id: "r-save" }, "Save roles"));
  rf.addEventListener("submit", async e => { e.preventDefault(); clearErrors(rf); busy($("#r-save", rf), true, "Saving…");
    try { ctx.roles = await Bedrock.api("/users/roles", { method: "PUT", body: { account_types: [...rf.querySelectorAll("input:checked")].map(i => i.value) } }); toast("Roles saved."); ctx.isPro = ctx.roles.selected.some(k => ctx.roles.available.find(a => a.key === k).kind === "professional"); Settings.refreshNav(); }
    catch (x) { showApiError(x, rf, $("#banner")); toast(x.message, true); } busy($("#r-save", rf), false); });
  root.append(rf);

  // deletion
  const del = h("div", { class: "card" }, h("h2", {}, "Delete account"));
  const draw = () => { del.replaceChildren(h("h2", {}, "Delete account"));
    if (acc.status === "deletion_requested") { del.append(h("div", { class: "banner okk" }, "Deletion requested on " + when(acc.deletion_requested_at) + ". An administrator will contact you before anything is deleted."), h("button", { class: "btn", type: "button", onclick: async () => { try { await Bedrock.api("/users/account/delete-request", { method: "DELETE" }); acc.status = "active"; acc.deletion_requested_at = null; $("#status").textContent = "Active"; $("#status").className = "tag ok"; draw(); toast("Request cancelled."); } catch (e) { toast(e.message, true); } } }, "Cancel deletion request")); return; }
    del.append(h("p", { class: "mut" }, "This sends a deletion request. Nothing is removed until a BEDROCK administrator has contacted you."));
    const f = h("form", { novalidate: true, hidden: true }, Settings.field("d_password", "Confirm with your password", pwBox("d_password", "current-password")), Settings.field("d_reason", "Reason (optional)", h("textarea", { id: "d_reason", maxlength: 500 })), h("button", { class: "btn danger", type: "submit", id: "d-go" }, "Send deletion request"));
    f.addEventListener("submit", async e => { e.preventDefault(); clearErrors(f); busy($("#d-go", f), true, "Sending…"); try { const r = await Bedrock.api("/users/account/delete-request", { method: "POST", body: { password: $("#d_password").value, reason: $("#d_reason").value } }); acc.status = r.status; acc.deletion_requested_at = new Date().toISOString(); $("#status").textContent = "Deletion requested"; $("#status").className = "tag sub"; draw(); } catch (x) { showApiError(x, f, $("#banner")); busy($("#d-go", f), false); } });
    del.append(h("button", { class: "btn danger", type: "button", onclick: e => { f.hidden = false; e.target.hidden = true; $("#d_password").focus(); } }, "Request account deletion"), f); };
  draw(); root.append(del);
} });
