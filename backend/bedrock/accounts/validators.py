"""Tiny field validators. Every failure raises HTTP 422 with {"field", "message"} so forms can show it next to the field."""
import re
from fastapi import HTTPException

def fail(field, msg, code=422): raise HTTPException(code, {"field": field, "message": msg})

def text(mx, mn=0):
    def v(f, x):
        x = "" if x is None else x
        if not isinstance(x, str): fail(f, "This must be text.")
        x = x.strip()
        if len(x) < mn: fail(f, "This field is required." if mn <= 1 else f"Please enter at least {mn} characters.")
        if len(x) > mx: fail(f, f"Please keep this under {mx} characters.")
        return x
    return v
def choice(opts):
    def v(f, x):
        if x not in opts: fail(f, "Choose one of: " + ", ".join(map(str, opts)) + ".")
        return x
    return v
def boolean(f, x):
    if not isinstance(x, bool): fail(f, "This must be true or false.")
    return x
def integer(lo, hi, nullable=True):
    def v(f, x):
        if x in (None, "") and nullable: return None
        if isinstance(x, bool) or not isinstance(x, int) or not lo <= x <= hi: fail(f, f"Enter a whole number from {lo} to {hi}.")
        return x
    return v
def phone(required=False):
    def v(f, x):
        x = text(25)(f, x)
        if not x and not required: return ""
        if not re.fullmatch(r"\+?[0-9 ()\-]{7,25}", x) or sum(c.isdigit() for c in x) < 7:
            fail(f, "Enter a valid phone number, for example +263 77 123 4567.")
        return x
    return v
def username(f, x):
    x = text(40)(f, x).lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,29}", x):
        fail(f, "Use 3 to 30 letters, numbers, dots, dashes or underscores, starting with a letter or number.")
    return x
def url(mx=300):
    def v(f, x):
        x = text(mx)(f, x)
        if x and not re.fullmatch(r"https?://[^\s]+", x): fail(f, "Enter a web address starting with http:// or https://.")
        return x
    return v
def image(mx):  # small image sent as a data URL (the browser shrinks it first); "" means none
    def v(f, x):
        x = "" if x is None else x
        if x == "": return ""
        if not isinstance(x, str) or not re.fullmatch(r"data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+", x): fail(f, "Use a PNG, JPEG or WebP image.")
        if len(x) > mx: fail(f, "That image is too large. Choose a smaller one.")
        return x
    return v
def strings(max_items, max_len, allowed=None):
    def v(f, x):
        if not isinstance(x, list) or len(x) > max_items: fail(f, f"Provide a list of at most {max_items} items.")
        out = []
        for i in x:
            i = text(max_len)(f, i)
            if allowed is not None and i not in allowed: fail(f, f"'{i}' is not an allowed value.")
            if i and i not in out: out.append(i)
        return out
    return v
def objects(max_items, shape):  # shape: {key: validator}; unknown keys are dropped
    def v(f, x):
        if not isinstance(x, list) or len(x) > max_items: fail(f, f"Provide at most {max_items} entries.")
        out = []
        for row in x:
            if not isinstance(row, dict): fail(f, "Each entry must be an object.")
            out.append({k: fn(f"{f}.{k}", row.get(k)) for k, fn in shape.items()})
        return out
    return v

def apply_patch(target, data, rules):
    """Validate every key in `data` against `rules` and set it on `target`. Returns the list of keys that actually changed."""
    if not isinstance(data, dict): fail("body", "Send a JSON object.")
    for k in data:
        if k not in rules: fail(k, "Unknown field.")
    changed = []
    for k, val in data.items():
        new = rules[k](k, val)
        if getattr(target, k) != new: changed.append(k)
        setattr(target, k, new)
    return changed
