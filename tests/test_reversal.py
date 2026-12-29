def h(keys, user):
    return {"X-API-Key": keys[user]}

def make(client, keys, ext="T1", typ="deposit", amt="100.00", day="2026-01-10", cur="INR", user="nb_writer"):
    body = {"external_id": ext, "client_ref": "c1", "type": typ, "amount": amt,
            "currency": cur, "occurred_on": day}
    return client.post("/entries", json=body, headers=h(keys, user)).json()["id"]

def test_reverse_adds_opposite_entry_and_keeps_original(ctx):
    client, keys = ctx
    eid = make(client, keys)
    r = client.post(f"/entries/{eid}/reverse", json={"reason": "typo"}, headers=h(keys, "nb_writer"))
    assert r.status_code == 201
    orig = client.get(f"/entries/{eid}", headers=h(keys, "nb_reader")).json()
    rev = client.get(f"/entries/{r.json()['id']}", headers=h(keys, "nb_reader")).json()
    assert orig["record_status"] == "A" and orig["amount_minor"] == 10000
    assert rev["reverses_id"] == eid and rev["extra"] == {"reason": "typo"}

def test_cannot_reverse_twice_or_reverse_a_reversal(ctx):
    client, keys = ctx
    eid = make(client, keys)
    first = client.post(f"/entries/{eid}/reverse", headers=h(keys, "nb_writer")).json()["id"]
    assert client.post(f"/entries/{eid}/reverse", headers=h(keys, "nb_writer")).status_code == 409
    assert client.post(f"/entries/{first}/reverse", headers=h(keys, "nb_writer")).status_code == 409

def test_other_firm_cannot_reverse(ctx):
    client, keys = ctx
    eid = make(client, keys)
    assert client.post(f"/entries/{eid}/reverse", headers=h(keys, "hl_writer")).status_code == 404

def test_reader_cannot_reverse(ctx):
    client, keys = ctx
    eid = make(client, keys)
    assert client.post(f"/entries/{eid}/reverse", headers=h(keys, "nb_reader")).status_code == 403