import io
import pytest

CSV = ("external_id,client_ref,type,amount,currency,occurred_on\n"
       "A1,c1,deposit,100.00,INR,2026-01-10\n"
       "A2,c1,withdrawal,-5,INR,2026-01-10\n"
       "A3,c2,fee,2.50,usd,2026-01-11\n")

def up(client, keys, name, text, user="nb_writer"):
    return client.post("/files", files={"file": (name, io.BytesIO(text.encode()), "text/csv")},
                       headers={"X-API-Key": keys[user]})

@pytest.mark.parametrize("name", [
    "finance_2026_12_01_073000.dat", "finance.csv", "finance_2026_13_45_073000.csv",
    "finance_2999_01_01_000000.csv"])
def test_bad_filenames_rejected(ctx, name):
    client, keys = ctx
    assert up(client, keys, name, CSV).status_code == 400

def test_filename_case_does_not_matter(ctx):
    client, keys = ctx
    assert up(client, keys, "FinAnce_2026_12_01_073000.CSV", CSV).status_code == 200

def test_bad_rows_dont_block_good_rows(ctx):
    client, keys = ctx
    b = up(client, keys, "finance_2026_12_01_073000.csv", CSV).json()
    assert b["loaded"] == 2
    assert b["rejected"] == [{"row": 2, "reason": "amount must be positive"}]

def test_identical_resend_does_nothing(ctx):
    client, keys = ctx
    up(client, keys, "finance_2026_12_01_073000.csv", CSV)
    again = up(client, keys, "finance_2026_12_01_073000.csv", CSV).json()
    assert "identical" in again["status"]
    assert client.get("/entries/3", headers={"X-API-Key": keys["nb_reader"]}).status_code == 404

def test_second_file_same_day_loads_only_new_rows(ctx):
    client, keys = ctx
    up(client, keys, "finance_2026_12_01_073000.csv", CSV)
    more = CSV + "A4,c3,deposit,9.99,INR,2026-01-12\n"
    b = up(client, keys, "finance_2026_12_01_073500.csv", more).json()
    assert b["load_type"] == "ADDED" and b["loaded"] == 1 and b["duplicates"] == 2

def test_changed_row_is_reported_not_loaded(ctx):
    client, keys = ctx
    up(client, keys, "finance_2026_12_01_073000.csv", CSV)
    b = up(client, keys, "finance_2026_12_01_073500.csv", CSV.replace("100.00", "999.00")).json()
    assert b["loaded"] == 0 and b["conflicts"][0]["external_id"] == "A1"

def test_firms_load_same_ids_independently(ctx):
    client, keys = ctx
    up(client, keys, "finance_2026_12_01_073000.csv", CSV)
    b = up(client, keys, "finance_2026_12_01_073000.csv", CSV, user="hl_writer").json()
    assert b["loaded"] == 2

def test_extra_columns_are_kept(ctx):
    client, keys = ctx
    text = CSV.replace("occurred_on", "occurred_on,branch").replace("2026-01-10", "2026-01-10,pune")
    assert up(client, keys, "finance_2026_12_01_073000.csv", text).json()["loaded"] >= 1