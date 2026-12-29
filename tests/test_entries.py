import pytest

GOOD = {"external_id": "T1", "client_ref": "c-100", "type": "deposit",
        "amount": "125.50", "currency": "inr", "occurred_on": "2026-01-15"}

def h(keys, user):
    return {"X-API-Key": keys[user]}

def test_create_and_read_back(ctx):
    client, keys = ctx
    r = client.post("/entries", json=GOOD, headers=h(keys, "nb_writer"))
    assert r.status_code == 201
    got = client.get(f"/entries/{r.json()['id']}", headers=h(keys, "nb_reader")).json()
    assert got["amount_minor"] == 12550 and got["currency"] == "INR"

def test_other_firm_cannot_see_entry(ctx):
    client, keys = ctx
    eid = client.post("/entries", json=GOOD, headers=h(keys, "nb_writer")).json()["id"]
    assert client.get(f"/entries/{eid}", headers=h(keys, "hl_writer")).status_code == 404

def test_reader_cannot_write(ctx):
    client, keys = ctx
    assert client.post("/entries", json=GOOD, headers=h(keys, "nb_reader")).status_code == 403

@pytest.mark.parametrize("change", [
    {"amount": "-5"}, {"amount": "0"}, {"amount": "abc"}, {"amount": "1.234"},
    {"currency": "XYZ"}, {"type": "gift"}, {"occurred_on": "2999-01-01"},
    {"occurred_on": "15/01/2026"}, {"external_id": ""}])
def test_bad_rows_rejected(ctx, change):
    client, keys = ctx
    r = client.post("/entries", json={**GOOD, **change}, headers=h(keys, "nb_writer"))
    assert r.status_code == 422

def test_duplicate_external_id_is_per_firm(ctx):
    client, keys = ctx
    assert client.post("/entries", json=GOOD, headers=h(keys, "nb_writer")).status_code == 201
    assert client.post("/entries", json=GOOD, headers=h(keys, "nb_writer")).status_code == 409
    assert client.post("/entries", json=GOOD, headers=h(keys, "hl_writer")).status_code == 201