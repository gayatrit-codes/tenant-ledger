Tool: Claude (chat). Used to plan the design and draft code for each commit; I ran and tested everything.
Key prompts: plan the stack and edge cases for the ledger challenge; add my own rules (filename format, extra columns, re-sent files); draft each commit with tests.
Corrected/rejected: money stored as whole cents, not floats; dropped transfers rather than count them wrongly; I fixed my own missed router registrations when tests returned 404.
Not taken: the approval/email flow was too big for one hour, so changed rows are only reported.
