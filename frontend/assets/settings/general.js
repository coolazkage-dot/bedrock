/* A. General: display name, language, country, region, time zone, currency, measurement units. */
Settings.register({ id: "general", title: "General", render(root, ctx) {
  const { h, $, busy, toast, showApiError, clearErrors, fillSelect } = UI, p = ctx.prefs, o = ctx.opts;
  const name = h("input", { id: "display_name", value: ctx.profile.display_name, maxlength: 80 });
  const lang = h("select", { id: "language" }), country = h("select", { id: "country" }), region = h("select", { id: "region" }), tz = h("select", { id: "timezone" }), cur = h("select", { id: "currency" }), units = h("select", { id: "units" });
  fillSelect(lang, o.languages.map(l => ({ value: l.code, label: l.label + (l.available ? "" : " (coming soon)"), disabled: !l.available })), p.language);
  fillSelect(country, o.countries, p.country); fillSelect(tz, o.timezones, p.timezone); fillSelect(cur, o.currencies.map(c => ({ value: c, label: c === "USD" ? "US dollar (USD)" : "Zimbabwe Gold (ZWG)" })), p.currency);
  fillSelect(units, [{ value: "metric", label: "Metric (metres, m²)" }, { value: "imperial", label: "Imperial (feet, sq ft)" }], p.units);
  const regions = () => { const zw = country.value === "Zimbabwe"; fillSelect(region, zw ? [{ value: "", label: "Choose province" }, ...o.provinces] : [{ value: "", label: "Not applicable" }], zw ? p.region : ""); region.disabled = !zw; }; regions(); country.onchange = regions;
  const f = h("form", { class: "card", novalidate: true }, h("h2", {}, "General"),
    Settings.field("display_name", "Display name", name, "How your name appears to other people."),
    h("div", { class: "row" }, Settings.field("language", "Language", lang, "English is the only language available at the moment."), Settings.field("timezone", "Time zone", tz)),
    h("div", { class: "row" }, Settings.field("country", "Country", country), Settings.field("region", "Region / province", region)),
    h("div", { class: "row" }, Settings.field("currency", "Currency preference", cur, "Prices in BEDROCK tools are shown in USD for now. ZWG display needs a live exchange-rate source, so your choice is saved but does not convert amounts yet."), Settings.field("units", "Measurement units", units, "Floor areas and distances in the design tools are metric today.")),
    h("button", { class: "btn primary", id: "g-save", type: "submit" }, "Save general settings"));
  f.addEventListener("submit", async e => {
    e.preventDefault(); clearErrors(f); busy($("#g-save", f), true, "Saving…");
    try {
      if (name.value.trim() !== ctx.profile.display_name) ctx.profile = await Bedrock.api("/users/profile", { method: "PATCH", body: { display_name: name.value.trim() } });
      await Settings.savePrefs(ctx, { language: lang.value, country: country.value, region: region.value, timezone: tz.value, currency: cur.value, units: units.value });
    } catch (x) { showApiError(x, f, $("#banner")); toast(x.message, true); }
    busy($("#g-save", f), false);
  });
  root.append(f);
} });
