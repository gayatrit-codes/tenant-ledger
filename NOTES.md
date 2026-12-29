1. Built: firm isolation (API key gives the firm; other firms get 404), bulk upload with per-row errors, duplicate protection, append-only ledger with audit log, reversals, balance as of a date.
2. Money is whole cents (max 2 decimals), currencies never mixed. Entries can't be edited or deleted: database triggers enforce it.
3. Duplicates: same file is a no-op, same id in a later file is skipped, per firm. Concurrent uploads are serialised by a write lock.
4. Reversals are dated the day they're made, so balances already reported for past dates don't change.
5. Risk: a changed row for an existing id is reported as a conflict and NOT loaded. The approval/email flow isn't built.
6. Skipped: transfers (rejected), approvals, soft-delete of a whole day's file, column schema registry (extra columns are kept per row), summaries, rate limits, export.
7. Not checked: overdrafts, unusually large amounts. API keys have no expiry or rotation.
8. Uploaded file bytes aren't stored, only their hash.
9. At 100x: SQLite has one writer, and big files are processed inside one request. Move to Postgres, background ingest with a queue, batch inserts, indexes on (firm, client, date).
10. Reports and balances read all active rows, so they need indexes and pre-aggregation at scale.
