from tests.test_reversal import h, make

def bal(client, keys, user="nb_reader", as_of=None):
    url = "/clients/c1/balance" + (f"?as_of={as_of}" if as_of else "")
    return client.get(url, headers=h(keys, user))

def test_balance_as_of_date(ctx):
    client, keys = ctx
    make(client, keys, "T1", "deposit", "100.00", "2026-01-10")
    make(client, keys, "T2", "withdrawal", "30.00", "2026-02-10")
    assert bal(client, keys, as_of="2026-01-31").json()["balances"] == {"INR": "100.00"}
    assert bal(client, keys, as_of="2026-02-28").json()["balances"] == {"INR": "70.00"}

def test_reversal_changes_today_but_not_past_balances(ctx):
    client, keys = ctx
    eid = make(client, keys, "T1", "deposit", "100.00", "2026-01-10")
    client.post(f"/entries/{eid}/reverse", headers=h(keys, "nb_writer"))
    assert bal(client, keys, as_of="2026-01-31").json()["balances"] == {"INR": "100.00"}
    assert bal(client, keys).json()["balances"] == {"INR": "0.00"}

def test_currencies_are_never_mixed(ctx):
    client, keys = ctx
    make(client, keys, "T1", "deposit", "100.00", cur="INR")
    make(client, keys, "T2", "deposit", "5.00", cur="USD")
    assert bal(client, keys).json()["balances"] == {"INR": "100.00", "USD": "5.00"}

def test_other_firm_sees_nothing(ctx):
    client, keys = ctx
    make(client, keys, "T1", "deposit", "100.00")
    assert bal(client, keys, user="hl_writer").json()["balances"] == {}

def test_bad_as_of_date(ctx):
    client, keys = ctx
    assert bal(client, keys, as_of="31-01-2026").status_code == 422