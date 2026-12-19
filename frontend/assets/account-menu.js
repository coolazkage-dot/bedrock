/* Avatar + dropdown for the dashboards: My Profile, Account Settings, Switch Workspace, Help and Support, Sign Out.
   Usage: AccountMenu.mount(containerElement, { profile, workspace, canSwitch, onSwitch(targetWorkspace) }) */
window.AccountMenu = (() => {
  const { h, avatar } = UI;
  function mount(box, o) {
    box.replaceChildren(); const target = o.workspace === "professional" ? "customer" : "professional";
    const btn = h("button", { type: "button", "aria-haspopup": "menu", "aria-expanded": "false", "aria-label": "Account menu for " + o.profile.display_name }, avatar(o.profile), h("span", { class: "sr" }, "Account"), "▾");
    const items = [h("a", { href: "profile.html", role: "menuitem" }, "My Profile"), h("a", { href: "settings.html", role: "menuitem" }, "Account Settings")];
    if (o.canSwitch) items.push(h("button", { type: "button", role: "menuitem", onclick: () => { close(); o.onSwitch(target); } }, "Switch Workspace → " + (target === "professional" ? "Professional" : "Customer")));
    items.push(h("a", { href: "settings.html#help", role: "menuitem" }, "Help and Support"), h("button", { type: "button", role: "menuitem", onclick: () => Bedrock.signOut() }, "Sign Out"));
    const pop = h("div", { class: "pop", role: "menu", hidden: true }, h("div", { class: "who" }, h("b", {}, o.profile.display_name), h("span", { class: "mut" }, (o.workspace === "professional" ? "Professional" : "Customer") + " workspace")), items);
    const close = () => { pop.hidden = true; btn.setAttribute("aria-expanded", "false"); };
    const open = () => { pop.hidden = false; btn.setAttribute("aria-expanded", "true"); items[0].focus(); };
    btn.onclick = () => (pop.hidden ? open() : close());
    box.addEventListener("keydown", e => { if (e.key === "Escape") { close(); btn.focus(); } if (!pop.hidden && (e.key === "ArrowDown" || e.key === "ArrowUp")) { e.preventDefault(); const i = items.indexOf(document.activeElement); items[(i + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length].focus(); } });
    document.addEventListener("click", e => { if (!box.contains(e.target)) close(); });
    box.classList.add("amenu"); box.append(btn, pop);
  }
  return { mount };
})();
