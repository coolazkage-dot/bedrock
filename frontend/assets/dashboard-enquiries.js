/* Real (signed-in) quotation flow for the dashboards, using the existing backend endpoints:
   customers: POST /enquiries, GET /enquiries/mine, GET /enquiries/{id}/quotes.  professionals: GET /pro/enquiries, POST /pro/enquiries/{id}/quote. */
window.Enq = (() => {
  const { h, $, busy, toast } = UI;
  const tags = steps => steps.map(s => h("span", { class: s === "registered account" ? "tag" : "tag ok" }, s === "registered account" ? "Registered account only. Not verified." : s + " verified"));
  function customer(CATL) {
    const root = h("div"), list = h("div", { class: "card" }), sel = h("select", { "aria-label": "Professional type" }, Object.entries(CATL).map(([k, l]) => h("option", { value: k }, l)));
    const ta = h("textarea", { placeholder: "Describe what you need, for example: build a 3-bedroom house in Gweru", "aria-label": "Request", maxlength: 1000 }), msg = h("div", { class: "note" }), b = h("button", { class: "p", type: "button" }, "Request quotations");
    b.onclick = async () => { if (ta.value.trim().length < 5) { msg.textContent = "Please describe what you need in at least a few words."; return; } busy(b, true, "Sending…");
      try { await Bedrock.api("/enquiries", { method: "POST", body: { category: sel.value, message: ta.value.trim() } }); ta.value = ""; msg.textContent = ""; toast("Request sent."); await load(); } catch (e) { msg.textContent = e.message; } busy(b, false); };
    async function load() {
      list.replaceChildren(h("h2", {}, "My requests")); const rows = await Bedrock.api("/enquiries/mine"); if (!rows.length) list.append(h("p", { class: "note" }, "None yet."));
      for (const e of rows) { const q = await Bedrock.api("/enquiries/" + e.id + "/quotes"), d = h("div", { style: "margin-bottom:10px" }, h("b", {}, (CATL[e.category] || e.category) + ": " + e.message));
        if (!q.length) d.append(h("div", { class: "note" }, "Waiting for quotations.")); q.forEach(x => d.append(h("div", {}, "$" + x.amount_usd.toLocaleString("en-US") + " from professional #" + x.professional_id + ". " + (x.note || ""), h("br"), tags(x.verification)))); list.append(d); }
    }
    root.append(h("div", { class: "card" }, h("h2", {}, "Request quotations"), sel, ta, b, msg, h("p", { class: "note" }, "Your request goes to professionals of that type. They see your request but not your name or contact details.")), list);
    load().catch(e => list.append(h("p", { class: "note" }, e.message))); return root;
  }
  function pro(CATL) {
    const card = h("div", { class: "card" }, h("h2", {}, "Incoming quotation requests"));
    (async () => { const rows = await Bedrock.api("/pro/enquiries"); if (!rows.length) card.append(h("p", { class: "note" }, "No requests for your categories yet."));
      rows.forEach(e => { const a = h("input", { type: "number", min: 1, placeholder: "Your price (USD)", "aria-label": "Price" }), n = h("input", { placeholder: "Note", "aria-label": "Note" }), m = h("div", { class: "note" }), b = h("button", { class: "p", type: "button" }, "Send quotation");
        b.onclick = async () => { if (!(+a.value > 0)) { m.textContent = "Enter a price above 0."; return; } busy(b, true, "Sending…"); try { await Bedrock.api("/pro/enquiries/" + e.id + "/quote", { method: "POST", body: { amount_usd: +a.value, note: n.value } }); toast("Quotation sent."); a.value = n.value = ""; m.textContent = ""; } catch (x) { m.textContent = x.message; } busy(b, false); };
        card.append(h("div", { style: "margin-bottom:12px" }, h("b", {}, "Request #" + e.id + " (" + (CATL[e.category] || e.category) + "): " + e.message), h("div", { class: "note" }, "Customer details are hidden until you are selected."), a, n, b, m)); }); })().catch(e => card.append(h("p", { class: "note" }, e.message)));
    return card;
  }
  return { customer, pro };
})();
