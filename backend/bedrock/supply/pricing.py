"""Price labels, stale-price warnings, currency conversion and cost totals.

Rules:
- A missing price is shown as "Price unavailable". It is never filled with a guess.
- Every price carries its source, status, unit, currency and last updated date.
- USD and ZWG are never added together unless an explicit stored conversion rate
  (with its retrieval time) is used. Without a rate, no combined total is given.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select

from .constants import PRICE_STATUS_LABEL, STALE_PRICE_DAYS
from .models import ExchangeRate


def iso(dt: Optional[datetime]):
    return dt.isoformat() + "Z" if dt else None


def now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def price_info(product) -> dict:
    """Describe a product's price honestly, including warnings."""
    warnings = []
    stale = False
    if product.price is None:
        warnings.append("Price unavailable: this supplier has not published a price.")
    if product.last_updated is None:
        stale = True
        warnings.append("Price date unknown: the last updated date was not recorded.")
    elif now_utc() - product.last_updated > timedelta(days=STALE_PRICE_DAYS):
        stale = True
        age_days = (now_utc() - product.last_updated).days
        warnings.append(f"Stale price: last updated {age_days} days ago (older than {STALE_PRICE_DAYS} days). Confirm with the supplier.")
    if product.price_status == "demo":
        warnings.append("Sample demonstration data, not verified market data.")
    if product.availability in ("unknown", "", None):
        warnings.append("Availability not confirmed by the supplier.")
    return {
        "price": product.price,
        "currency": product.currency,
        "unit": product.unit,
        "package_size": product.package_size,
        "price_display": f"{product.currency} {product.price:,.2f}" if product.price is not None else "Price unavailable",
        "price_status": product.price_status,
        "price_status_label": PRICE_STATUS_LABEL.get(product.price_status, product.price_status),
        "is_demo": bool(product.is_demo),
        "source": product.source,
        "source_url": product.source_url,
        "last_updated": iso(product.last_updated),
        "retrieved_at": iso(product.retrieved_at),
        "stale": stale,
        "warnings": warnings,
    }


def latest_rate(db, base: str, quote: str) -> Optional[dict]:
    """The most recent stored rate from `base` to `quote`. None when no rate is stored."""
    if base == quote:
        return {"base": base, "quote": quote, "rate": 1.0, "source": "same currency",
                "fetched_at": iso(now_utc())}
    row = db.scalar(select(ExchangeRate).where(ExchangeRate.base_currency == base,
                                                ExchangeRate.quote_currency == quote)
                    .order_by(ExchangeRate.fetched_at.desc()))
    if not row:
        row = db.scalar(select(ExchangeRate).where(ExchangeRate.base_currency == quote,
                                                    ExchangeRate.quote_currency == base)
                        .order_by(ExchangeRate.fetched_at.desc()))
        if not row or not row.rate:
            return None
        return {"base": base, "quote": quote, "rate": 1.0 / row.rate,
                "source": row.source or "stored exchange rate",
                "fetched_at": iso(row.fetched_at)}
    return {"base": base, "quote": quote, "rate": row.rate,
            "source": row.source or "stored exchange rate", "fetched_at": iso(row.fetched_at)}


def add_amounts(entries, target_currency: Optional[str] = None, db=None) -> dict:
    """Add money amounts safely.

    entries: list of {"amount": number | None, "currency": "USD" | "ZWG", ...}
    Same-currency amounts are added directly. Mixed currencies are converted only
    with an explicit stored rate (with its timestamp). Otherwise no combined total
    is returned and only per-currency subtotals are shown.
    """
    subtotals = {}
    unpriced = 0
    notes = []
    for entry in entries:
        amount = entry.get("amount")
        if amount is None:
            unpriced += 1
            continue
        currency = entry.get("currency") or "USD"
        subtotals[currency] = subtotals.get(currency, 0.0) + amount
    subtotals = {k: round(v, 2) for k, v in subtotals.items()}
    result = {"subtotals": subtotals, "total": None, "currency": None,
              "converted": False, "rates_used": [], "notes": notes, "unpriced_lines": unpriced}
    if unpriced:
        notes.append(f"{unpriced} line(s) have no reliable price (shown as Price unavailable).")
    if not subtotals:
        return result
    if target_currency is None and len(subtotals) == 1:
        only = next(iter(subtotals))
        result.update(total=subtotals[only], currency=only)
        return result
    if target_currency and len(subtotals) == 1:
        only = next(iter(subtotals))
        rate = latest_rate(db, only, target_currency) if db is not None else None
        if rate is None:
            notes.append(f"No conversion rate stored for {only} to {target_currency}. Subtotals are shown per currency only.")
            return result
        result.update(total=round(subtotals[only] * rate["rate"], 2), currency=target_currency,
                      converted=only != target_currency, rates_used=[rate] if only != target_currency else [])
        return result
    target = target_currency
    if target is None and len(subtotals) > 1:
        notes.append("Currencies are not added together without a conversion rate and timestamp. Subtotals are shown per currency.")
        return result
    total = 0.0
    rates_used = []
    for currency, amount in subtotals.items():
        rate = latest_rate(db, currency, target) if db is not None else None
        if rate is None:
            notes.append(f"No conversion rate stored for {currency} to {target}. Combined total is not available.")
            return result
        total += amount * rate["rate"]
        if currency != target:
            rates_used.append(rate)
    result.update(total=round(total, 2), currency=target, converted=bool(rates_used), rates_used=rates_used)
    return result
