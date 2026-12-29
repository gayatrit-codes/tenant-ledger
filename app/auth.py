import hashlib
import sqlite3
from dataclasses import dataclass
from fastapi import Depends, Header, HTTPException, Request
from app.db import connect

def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()

@dataclass
class Principal:
    firm_id: int
    username: str
    role: str

def get_db(request: Request):
    conn = connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()

def get_principal(x_api_key: str | None = Header(default=None),
                  db: sqlite3.Connection = Depends(get_db)) -> Principal:
    if not x_api_key:
        raise HTTPException(401, "missing API key")
    row = db.execute("SELECT firm_id, username, role FROM api_keys WHERE key_hash = ?",
                     (hash_key(x_api_key),)).fetchone()
    if row is None:
        raise HTTPException(401, "invalid API key")
    return Principal(row["firm_id"], row["username"], row["role"])

def require_role(*roles: str):
    def check(p: Principal = Depends(get_principal)) -> Principal:
        if p.role not in roles:
            raise HTTPException(403, "role not allowed")
        return p
    return check