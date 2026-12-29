from datetime import date
from decimal import Decimal, InvalidOperation

CURRENCIES = {"INR", "USD", "EUR", "GBP"}
TYPES = {"deposit", "withdrawal", "fee", "transfer"}
CORE = ["external_id", "client_ref", "type", "amount", "currency", "occurred_on"]

class RowError(ValueError):
    pass

def validate_row(raw: dict, today: date | None = None) -> dict:
    today = today or date.today()
    clean = {}
    for col in CORE:
        v = raw.get(col)
        if v is None or str(v).strip() == "":
            raise RowError(f"missing {col}")
        clean[col] = str(v).strip()
    clean["type"] = clean["type"].lower()
    clean["currency"] = clean["currency"].upper()
    if clean["type"] not in TYPES:
        raise RowError("unknown type")
    if clean["currency"] not in CURRENCIES:
        raise RowError("unknown currency")
    try:
        amt = Decimal(clean["amount"])
    except InvalidOperation:
        raise RowError("amount is not a number")
    if not amt.is_finite() or amt <= 0:
        raise RowError("amount must be positive")
    if amt.as_tuple().exponent < -2:
        raise RowError("amount has more than 2 decimals")
    if amt > Decimal("1000000000"):
        raise RowError("amount too large")
    clean["amount_minor"] = int(amt * 100)
    try:
        d = date.fromisoformat(clean["occurred_on"])
    except ValueError:
        raise RowError("bad date, use YYYY-MM-DD")
    if d > today:
        raise RowError("date is in the future")
    clean["occurred_on"] = d.isoformat()
    clean["extra"] = {k: v for k, v in raw.items() if k not in CORE}
    return clean