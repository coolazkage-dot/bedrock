/* G. Help and support: help centre, FAQ, and three real forms (contact support, report a problem, submit feedback) saved via POST /users/support. */
Settings.register({ id: "help", title: "Help and support", render(root, ctx) {
  const { h, $, busy, toast, showApiError, clearErrors } = UI;
  const FAQ = [["How do I become a verified professional?", "Choose a professional role, then fill in your professional profile. A BEDROCK administrator checks your evidence step by step (identity, business, qualifications, registration, portfolio). Nothing is verified automatically. Contact support to start a check."],
    ["Why can't professionals see my name?", "Quotation requests show the need, not your identity or contact details. You decide whether to share them after you choose a professional."],
    ["Can I use BEDROCK as a customer and a professional?", "Yes. Add a professional role in Settings, Account, then use Switch Workspace in the account menu. You do not need a second account."],
    ["Are the prices real?", "The design and estimate tools use sample rates and are labelled as such. Treat them as a conceptual guide, not a bill of quantities."],
    ["How do I change my email, phone number or password?", "Settings, Account. Changing your password signs out your other devices."],
    ["How do I delete my account?", "Settings, Account, Request account deletion. An administrator will contact you before anything is removed."],
    ["I forgot my password.", "On the sign-in page choose Forgot password and enter your email or username."]];
  root.append(h("div", { class: "card" }, h("h2", {}, "Help centre"), h("p", {}, "Quick links:"), h("ul", {}, h("li", {}, h("a", { href: "profile.html" }, "Complete my profile")), h("li", {}, h("a", { href: "#account" }, "Manage my account roles")), h("li", {}, h("a", { href: "dashboards.html" }, "Go to my dashboard")), h("li", {}, h("a", { href: "terms.html" }, "Terms and privacy")))),
    h("div", { class: "card" }, h("h2", {}, "Frequently asked questions"), FAQ.map(([q, a]) => h("details", {}, h("summary", {}, q), h("p", {}, a)))));
  const KINDS = [["contact", "Contact support", "How can we help?"], ["problem", "Report a problem", "What went wrong? Say what you clicked and what you expected."], ["feedback", "Submit feedback", "What would make BEDROCK better for you?"]];
  let kind = "contact", sending = false;
  const tabs = h("div", { class: "seg", role: "group", "aria-label": "Message type" }, KINDS.map(([k, l]) => h("label", {}, h("input", { type: "radio", name: "k", value: k, checked: k === kind, onchange: () => { kind = k; $("#s_msg").placeholder = KINDS.find(x => x[0] === k)[2]; } }), h("span", {}, l))));
  const f = h("form", { class: "card", novalidate: true }, h("h2", {}, "Get in touch"), tabs, h("div", { style: "height:var(--gap)" }), Settings.field("s_subject", "Subject (optional)", h("input", { id: "s_subject", maxlength: 140 })),
    Settings.field("s_msg", "Message", h("textarea", { id: "s_msg", maxlength: 3000, placeholder: KINDS[0][2] })), h("button", { class: "btn primary", type: "submit", id: "s-go" }, "Send"));
  f.addEventListener("submit", async e => { e.preventDefault(); if (sending) return; clearErrors(f); const m = $("#s_msg").value.trim(); if (m.length < 5) return UI.err("s_msg", "Please write at least a few words.");
    sending = true; busy($("#s-go"), true, "Sending…");
    try { await Bedrock.api("/users/support", { method: "POST", body: { kind, subject: $("#s_subject").value.trim(), message: m } }); $("#s_msg").value = ""; $("#s_subject").value = ""; toast("Thank you. Your message has been sent to the BEDROCK team."); }
    catch (x) { toast(x.message, true); } sending = false; busy($("#s-go"), false); });
  root.append(f);
} });
