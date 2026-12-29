import sqlite3, pytest
from app.db import connect, init_db

def test_entries_are_append_only(tmp_path):
    c = connect(str(tmp_path / "t.db")); init_db(c)
    c.execute("INSERT INTO firms(id,name) VALUES (1,'A')")
    c.execute("""INSERT INTO entries(firm_id,external_id,client_ref,type,amount_minor,
                 currency,occurred_on,row_hash,load_type)
                 VALUES (1,'e1','c1','deposit',100,'INR','2026-01-01','h','NEW')""")
    with pytest.raises(sqlite3.DatabaseError):
        c.execute("DELETE FROM entries")
    with pytest.raises(sqlite3.DatabaseError):
        c.execute("UPDATE entries SET amount_minor = 5")
    c.execute("UPDATE entries SET record_status = 'D'") #only status change