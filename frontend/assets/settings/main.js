/* Settings runner: loads everything from the backend, draws the section list, and shows one section at a time (#general, #appearance, ...). */
(() => {
  const { $, h } = UI; let ctx;
  $("#out").onclick = e => { e.preventDefault(); Bedrock.signOut(); };
  const visible = () => Settings.sections.filter(s => !s.visible || s.visible(ctx));
  function nav(cur) { $("#nav").replaceChildren(...visible().map(s => h("a", { href: "#" + s.id, "aria-current": s.id === cur ? "page" : null }, s.title))); }
  async function show() {
    const list = visible(), id = location.hash.slice(1), s = list.find(x => x.id === id) || list[0];
    nav(s.id); const root = $("#panel"); root.replaceChildren(); await s.render(root, ctx); document.title = s.title + " · Settings · BEDROCK";
  }
  Settings.refreshNav = () => nav((location.hash.slice(1)) || "general");
  addEventListener("hashchange", show);
  (async () => {
    const me = await Bedrock.requireAuth();
    try {
      const [profile, prefs, notes, opts, account, roles] = await Promise.all(["/users/profile", "/users/preferences", "/users/notifications", "/meta/options", "/users/account", "/users/roles"].map(p => Bedrock.api(p, { auth: p !== "/meta/options" })));
      ctx = { me, profile, prefs, notes, opts, account, roles, isPro: roles.selected.some(k => roles.available.find(a => a.key === k).kind === "professional") };
      Bedrock.applyPrefs(prefs); await show();
    } catch (e) { $("#banner").textContent = e.message; }
  })();
})();
