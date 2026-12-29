def test_missing_or_bad_key_is_rejected(ctx):
    client, _ = ctx
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"X-API-Key": "nope"}).status_code == 401

def test_key_maps_to_its_own_firm_and_role(ctx):
    client, keys = ctx
    a = client.get("/me", headers={"X-API-Key": keys["nb_writer"]}).json()
    b = client.get("/me", headers={"X-API-Key": keys["hl_writer"]}).json()
    assert a["username"] == "nb_writer" and a["role"] == "writer"
    assert a["firm_id"] != b["firm_id"]