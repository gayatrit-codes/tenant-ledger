from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from tests.test_files import CSV, up

def test_parallel_uploads_never_double_load(ctx):
    client, keys = ctx

    def send(i):
        c = TestClient(client.app)
        text = CSV + f"X{i},c9,deposit,1.00,INR,2026-01-10\n"  # each file is different
        return up(c, keys, f"finance_2026_12_01_07{30 + i:02d}00.csv", text).json()

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(send, range(8)))
    # A1 and A3 appear in all 8 files but must be stored once; plus 8 unique X rows
    assert sum(r["loaded"] for r in results) == 10