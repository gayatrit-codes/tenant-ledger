import hashlib
import json

def row_hash(clean: dict) -> str:
    keys = ("external_id", "client_ref", "type", "amount_minor", "currency", "occurred_on")
    payload = {k: clean[k] for k in keys}
    payload["extra"] = clean["extra"]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def insert_entry(conn, firm_id, clean, file_id, load_type, reverses_id=None) -> int:
    cur = conn.execute(
        """INSERT INTO entries (firm_id, file_id, external_id, client_ref, type, amount_minor,
                                currency, occurred_on, extra, row_hash, load_type, reverses_id)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (firm_id, file_id, clean["external_id"], clean["client_ref"], clean["type"],
         clean["amount_minor"], clean["currency"], clean["occurred_on"],
         json.dumps(clean["extra"], sort_keys=True), row_hash(clean), load_type, reverses_id))
    return cur.lastrowid

def audit(conn, firm_id, actor, action, detail="") -> None:
    conn.execute("INSERT INTO audit_log (firm_id, actor, action, detail) VALUES (?,?,?,?)",
                 (firm_id, actor, action, detail))