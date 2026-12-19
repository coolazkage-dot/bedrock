// Small DOM helpers used by every page.

/** querySelector shortcut. */
export const $ = (selector) => document.querySelector(selector);

/** Create an element. `text` goes in as textContent (never HTML), so user text cannot inject markup. */
export function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

/** Escape a value for use inside an HTML string or attribute. */
export const esc = (value) => String(value).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
