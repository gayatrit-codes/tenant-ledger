import secrets
from app.auth import hash_key
from app.db import connect, init_db

DEMO = [("Northbridge", [("nb_writer", "writer"), ("nb_approver", "approver"), ("nb_reader", "reader")]),
        ("Harborline", [("hl_writer", "writer")])]

def seed(conn) -> dict:
    keys = {}
    for firm_name, users in DEMO:
        firm_id = conn.execute("INSERT INTO firms(name) VALUES (?)", (firm_name,)).lastrowid
        for username, role in users:
            key = secrets.token_urlsafe(24)
            conn.execute("INSERT INTO api_keys(key_hash, firm_id, username, role) VALUES (?,?,?,?)",
                         (hash_key(key), firm_id, username, role))
            keys[username] = key
    return keys

if __name__ == "__main__":
    conn = connect()
    init_db(conn)
    for user, key in seed(conn).items():
        print(user, key)