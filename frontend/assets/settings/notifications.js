/* C. Notifications: eight switches saved to PATCH /users/notifications. */
Settings.register({ id: "notifications", title: "Notifications", render(root, ctx) {
  const { h, toast } = UI;
  const ITEMS = [["project_updates", "Project updates", "Progress and changes on your projects."], ["new_enquiries", "New enquiries", "Quotation requests that match your services."], ["quotations", "Quotations", "When a professional sends you a price."],
    ["messages", "Messages", "Direct messages from people on BEDROCK."], ["milestones", "Construction milestones", "Stages reached on site."], ["land_updates", "Land listing updates", "New or changed land and property listings."],
    ["maintenance", "Maintenance reminders", "Reminders for upkeep of your property."], ["marketing", "Marketing notifications", "News and offers from BEDROCK. Off unless you turn it on."]];
  root.append(h("div", { class: "card" }, h("h2", {}, "Notifications"),
    h("div", { class: "note" }, "Your choices are saved. Delivery by email, SMS or push is not connected yet in this prototype, so nothing is being sent at the moment."),
    ITEMS.map(([k, l, d]) => Settings.sw("n-" + k, l, d, ctx.notes[k], async (on, el) => {
      try { ctx.notes = await Bedrock.api("/users/notifications", { method: "PATCH", body: { [k]: on } }); toast("Saved."); } catch (e) { el.checked = !on; toast(e.message, true); } }))));
} });
