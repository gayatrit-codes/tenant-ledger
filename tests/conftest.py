import pytest
from fastapi.testclient import TestClient
from app.db import connect
from app.main import create_app
from app.seed import seed

@pytest.fixture
def ctx(tmp_path):
    path = str(tmp_path / "t.db")
    app = create_app(path)
    conn = connect(path)
    keys = seed(conn)
    conn.close()
    return TestClient(app), keys