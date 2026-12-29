import json
import sqlite3
from fastapi import APIRouter, Body, Depends, HTTPException
from app.auth import Principal, get_db, require_role
from app.db import tx
from app.ledger import audit, insert_entry
from app.validation import RowError, validate_row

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