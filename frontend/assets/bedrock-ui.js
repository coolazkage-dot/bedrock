/* Small UI helpers shared by all account pages. Text is always inserted with textContent (no HTML injection). */
window.UI = (() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  function h(tag, attrs = {}, ...kids) {  // h("button", {class:"btn", onclick:fn}, "Save")
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === "class") e.className = v; else if (k === "text") e.textContent = v; else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else if (k === "value") e.value = v; else if (k === "checked") e.checked = !!v; else e.setAttribute(k, v === true ? "" : v);
    }
    for (const c of kids.flat()) if (c != null && c !== false) e.append(c.nodeType ? c : document.createTextNode(String(c)));
    return e;
  }
  const err = (id, msg) => { const e = $("#" + id + "-err"), i = $("#" + id); if (e) e.textContent = msg || ""; if (i) msg ? i.setAttribute("aria-invalid", "true") : i.removeAttribute("aria-invalid"); };
  const clearErrors = root => { $$(".err", root).forEach(e => { e.textContent = ""; }); $$("[aria-invalid]", root).forEach(i => i.removeAttribute("aria-invalid")); };
  function showApiError(e, root = document, banner) {  // field errors next to fields, anything else in the banner
    let shown = false; for (const [f, m] of Object.entries(e.fields || {})) if ($("#" + f.split(".")[0], root)) { err(f.split(".")[0], m); shown = true; }
    if (!shown && banner) banner.textContent = e.message; else if (shown) $("[aria-invalid=true]", root)?.focus();
  }
  function busy(btn, on, label) {
    if (on) { btn.dataset.label = btn.textContent; btn.disabled = true; btn.textContent = ""; btn.append(h("span", { class: "spin", "aria-hidden": "true" }), label || "Please wait…"); }
    else { btn.disabled = false; btn.textContent = btn.dataset.label || btn.textContent; }
  }
  function pwToggle(input) {
    const b = h("button", { type: "button", "aria-label": "Show password", "aria-pressed": "false" }, "Show");
    b.onclick = () => { const s = input.type === "password"; input.type = s ? "text" : "password"; b.textContent = s ? "Hide" : "Show"; b.setAttribute("aria-pressed", String(s)); b.setAttribute("aria-label", (s ? "Hide" : "Show") + " password"); };
    input.parentElement.append(b);
  }
  let tt; function toast(msg, bad) {
    $(".toast")?.remove(); const t = h("div", { class: "toast" + (bad ? " bad" : ""), role: "status" }, msg); document.body.append(t); clearTimeout(tt); tt = setTimeout(() => t.remove(), 4000);
  }
  const fillSelect = (sel, items, cur) => { sel.replaceChildren(...items.map(i => { const v = typeof i === "string" ? i : i.value, l = typeof i === "string" ? i : i.label; return h("option", { value: v, selected: v === cur, disabled: i.disabled }, l); })); };
  const initials = n => (n || "?").trim().split(/\s+/).slice(0, 2).map(w => w[0]).join("").toUpperCase();
  function avatar(profile, cls = "") { return profile.avatar ? h("img", { class: "avatar " + cls, src: profile.avatar, alt: "" }) : h("span", { class: "avatar " + cls, "aria-hidden": "true" }, initials(profile.display_name)); }
  // shrink a chosen picture in the browser so it is small enough to store (JPEG, longest side `max` px)
  function shrinkImage(file, max = 256, q = .85) {
    return new Promise((res, rej) => {
      if (!/^image\/(png|jpeg|webp)$/.test(file.type)) return rej(new Error("Choose a PNG, JPEG or WebP picture."));
      const img = new Image(), url = URL.createObjectURL(file);
      img.onload = () => { const k = Math.min(1, max / Math.max(img.width, img.height)), c = document.createElement("canvas"); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
        c.getContext("2d").drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url); res(c.toDataURL("image/jpeg", q)); };
      img.onerror = () => rej(new Error("That file could not be read as a picture.")); img.src = url;
    });
  }
  return { $, $$, h, err, clearErrors, showApiError, busy, pwToggle, toast, fillSelect, initials, avatar, shrinkImage };
})();
