import hashlib
import sqlite3
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from app.auth import Principal, get_db, require_role
from app.db import tx
from app.files import MAX_BYTES, FileError, parse_filename, parse_rows
from app.ledger import audit, insert_entry, row_hash
from app.validation import RowError, validate_row

router = APIRouter()

@router.post("/files")
def upload_file(file: UploadFile, p: Principal = Depends(require_role("writer")),
                db: sqlite3.Connection = Depends(get_db)):
    data = file.file.read(MAX_BYTES + 1)
    try:
        if len(data) > MAX_BYTES:
            raise FileError("file too large")
        file_key, ts, ext = parse_filename(file.filename)
        rows = parse_rows(data, ext)
    except FileError as e:
        with tx(db):
            audit(db, p.firm_id, p.username, "file.rejected", f"{file.filename}: {e}")
        raise HTTPException(400, str(e))

    sha = hashlib.sha256(data).hexdigest()
    result = {"loaded": 0, "duplicates": 0, "rejected": [], "conflicts": []}
    with tx(db):  # one writer at a time, so check-then-insert can't race
        same = db.execute("SELECT id FROM files WHERE firm_id = ? AND sha256 = ?",
                          (p.firm_id, sha)).fetchone()
        if same:
            audit(db, p.firm_id, p.username, "file.resent_identical", file.filename)
            return {"file_id": same["id"], "status": "identical file already loaded, nothing done"}
        earlier = db.execute(
            "SELECT 1 FROM files WHERE firm_id = ? AND file_key = ? "
            "AND substr(business_ts, 1, 10) = ? AND status = 'LOADED'",
            (p.firm_id, file_key, ts.date().isoformat())).fetchone()
        load_type = "ADDED" if earlier else "NEW"
        file_id = db.execute(
            "INSERT INTO files (firm_id, file_key, business_ts, sha256, status, load_type, uploaded_by) "
            "VALUES (?,?,?,?,?,?,?)",
            (p.firm_id, file_key, ts.isoformat(), sha, "LOADED", load_type, p.username)).lastrowid
        for n, raw in enumerate(rows, start=1):
            try:
                clean = validate_row(raw)
            except RowError as e:
                result["rejected"].append({"row": n, "reason": str(e)})
                continue
            existing = db.execute(
                "SELECT row_hash FROM entries WHERE firm_id = ? AND external_id = ? AND record_status = 'A'",
                (p.firm_id, clean["external_id"])).fetchone()
            if existing is None:
                insert_entry(db, p.firm_id, clean, file_id, load_type)
                result["loaded"] += 1
            elif existing["row_hash"] == row_hash(clean):
                result["duplicates"] += 1
            else:
                result["conflicts"].append({"row": n, "external_id": clean["external_id"],
                                            "reason": "same id, different data; needs approval"})
        audit(db, p.firm_id, p.username, "file.loaded",
              f"{file.filename} ({load_type}): loaded {result['loaded']}, duplicates {result['duplicates']}, "
              f"rejected {len(result['rejected'])}, conflicts {len(result['conflicts'])}")
    return {"file_id": file_id, "load_type": load_type, **result}