/* B. Appearance: theme, accent colour, density, reduced motion. Every change is applied to this page at once and saved to the database. */
Settings.register({ id: "appearance", title: "Appearance", render(root, ctx) {
  const { h } = UI, ACC = { turquoise: "#2EC4B6", gold: "#F5B82E", orange: "#E8751A", blue: "#4C8DF6", violet: "#8B6CF0" };
  const change = async (patch, undo) => { const before = { ...ctx.prefs }; Bedrock.applyPrefs({ ...ctx.prefs, ...patch }); if (!(await Settings.savePrefs(ctx, patch))) Bedrock.applyPrefs(before); };
  root.append(h("div", { class: "card" }, h("h2", {}, "Appearance"),
    Settings.seg("theme", "Theme", [["light", "Light"], ["dark", "Dark"], ["system", "Match my device"]], ctx.prefs.theme, v => change({ theme: v })),
    Settings.seg("accent", "Accent colour", ctx.opts.accents.map(a => [a, a[0].toUpperCase() + a.slice(1), h("i", { class: "sw", style: "background:" + ACC[a] })]), ctx.prefs.accent, v => change({ accent: v })),
    Settings.seg("density", "Interface density", [["comfortable", "Comfortable"], ["compact", "Compact"]], ctx.prefs.density, v => change({ density: v })),
    Settings.sw("rm", "Reduce motion", "Turns off animations such as the blueprint background. BEDROCK also follows your device's reduce-motion setting.", ctx.prefs.reduced_motion, (on, el) => change({ reduced_motion: on })),
    h("div", { class: "note" }, "These settings are saved to your account, so they follow you to other devices.")));
} });
