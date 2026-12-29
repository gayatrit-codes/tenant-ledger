import os
from fastapi import Depends, FastAPI
from app.auth import Principal, get_principal
from app.db import connect, init_db

def create_app(db_path: str | None = None) -> FastAPI:
    app = FastAPI(title="Tenant Ledger")
    app.state.db_path = db_path or os.environ.get("LEDGER_DB", "ledger.db")
    conn = connect(app.state.db_path)
    init_db(conn)
    conn.close()

    @app.get("/me")
    def me(p: Principal = Depends(get_principal)):
        return {"firm_id": p.firm_id, "username": p.username, "role": p.role}

    return app