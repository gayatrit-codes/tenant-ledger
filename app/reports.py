import sqlite3
from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from app.auth import Principal, get_db, require_role

router = APIRouter()

BALANCE_SQL = """
SELECT currency,
       SUM(CASE WHEN type = 'deposit' THEN amount_minor ELSE -amount_minor END
           * CASE WHEN reverses_id IS NULL THEN 1 ELSE -1 END) AS minor
FROM entries
WHERE firm_id = ? AND client_ref = ? AND occurred_on <= ? AND record_status = 'A'
GROUP BY currency
"""

@router.get("/clients/{client_ref}/balance")
def balance(client_ref: str, as_of: str | None = None,
            p: Principal = Depends(require_role("reader", "writer", "approver")),
            db: sqlite3.Connection = Depends(get_db)):
    try:
        day = date.fromisoformat(as_of) if as_of else date.today()
    except ValueError:
        raise HTTPException(422, "as_of must be YYYY-MM-DD")
    rows = db.execute(BALANCE_SQL, (p.firm_id, client_ref, day.isoformat())).fetchall()
    return {"client_ref": client_ref, "as_of": day.isoformat(),
            "balances": {r["currency"]: str((Decimal(r["minor"]) / 100).quantize(Decimal("0.01")))
                         for r in rows}}