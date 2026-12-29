import json
import sqlite3
from fastapi import APIRouter, Body, Depends, HTTPException
from app.auth import Principal, get_db, require_role
from app.db import tx
from app.ledger import audit, insert_entry
from app.validation import RowError, validate_row
from datetime import date

router = APIRouter()

@router.post("/entries", status_code=201)
def create_entry(body: dict = Body(...), p: Principal = Depends(require_role("writer")),
                 db: sqlite3.Connection = Depends(get_db)):
    try:
        clean = validate_row(body)
    except RowError as e:
        raise HTTPException(422, str(e))
    try:
        with tx(db):
            entry_id = insert_entry(db, p.firm_id, clean, None, "NEW")
            audit(db, p.firm_id, p.username, "entry.create", f"entry {entry_id}")
    except sqlite3.IntegrityError:
        raise HTTPException(409, "duplicate external_id")
    return {"id": entry_id}

@router.get("/entries/{entry_id}")
def get_entry(entry_id: int, p: Principal = Depends(require_role("reader", "writer", "approver")),
              db: sqlite3.Connection = Depends(get_db)):
    row = db.execute("SELECT * FROM entries WHERE id = ? AND firm_id = ?",
                     (entry_id, p.firm_id)).fetchone()
    if row is None:
        raise HTTPException(404, "not found")  # same answer for "missing" and "other firm's"
    out = dict(row)
    out["extra"] = json.loads(out["extra"])
    return out

@router.post("/entries/{entry_id}/reverse", status_code=201)
def reverse_entry(entry_id: int, body: dict | None = Body(default=None),
                  p: Principal = Depends(require_role("writer")),
                  db: sqlite3.Connection = Depends(get_db)):
    try:
        with tx(db):
            orig = db.execute("SELECT * FROM entries WHERE id = ? AND firm_id = ?",
                              (entry_id, p.firm_id)).fetchone()
            if orig is None:
                raise HTTPException(404, "not found")
            if orig["reverses_id"] is not None:
                raise HTTPException(409, "a reversal can't be reversed")
            if orig["record_status"] != "A":
                raise HTTPException(409, "entry is not active")
            clean = {"external_id": f"REV-{entry_id}", "client_ref": orig["client_ref"],
                     "type": orig["type"], "amount_minor": orig["amount_minor"],
                     "currency": orig["currency"], "occurred_on": date.today().isoformat(),
                     "extra": {"reason": str((body or {}).get("reason", ""))}}
            new_id = insert_entry(db, p.firm_id, clean, None, "NEW", reverses_id=entry_id)
            audit(db, p.firm_id, p.username, "entry.reverse", f"entry {new_id} reverses {entry_id}")
    except sqlite3.IntegrityError:
        raise HTTPException(409, "already reversed")
    return {"id": new_id}