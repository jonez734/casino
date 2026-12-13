# raw SQL to database.insert / update / upsert: casino scan

Same goal and rules as `empyre/handbook/todo/raw-sql-to-database-helpers.md` and
`bbsengine6/handbook/todo/raw-sql-to-database-helpers.md`. Read those first for the helper limits.

## What is different in casino

- Casino uses **no** `database.insert` / `update` / `upsert` in production (0 call sites). Every row write is raw SQL.
- It has two data-access layers: `src/casino/dal/` (cursor SQL) and `src/casino/dal/aiosql/` (aiosql-loaded SQL).
  A conversion must pick one layer per module and not split a single write across both.
- Casino's bank writes go through its own `services/bank.py` (9 statements) and `BankService`, not bbsengine6's
  `bank` module. Changing the money path needs its own plan; see section B.

## Classification

### A. Convertible after review (single row, single key, caller's conn)

- [ ] `dal/table.py` (5), `dal/game.py` (5), `dal/bet.py` (7): review each statement. Convert plain single-row
      inserts and single-key updates. Leave any with `on conflict`, a multi-row `values`, or a conditional `where`.
- [ ] `services/bots.py` (2): review; likely single-row.

### B. Needs a helper extension, or stays raw (money and settlement)

- [ ] `services/bank.py` (9): casino's bank writes, including the table-account path (`_get_or_create_account`).
      These move money. Do not convert in the same pass as anything else. Decide first whether casino's bank should
      use bbsengine6's `bank.account.ensure` (currency `tokens`), then convert.
- [ ] `dal/aiosql/*` (`table` 4, `game` 4, `bet` 2): aiosql statements live in `.sql` files loaded by name. Converting
      them means changing the loader, not the call site. Separate plan.
- [ ] `on conflict` writes: needs the same `insert(..., on_conflict=...)` extension as bbsengine6 and empyre.

### C. Not row writes (leave as they are)

- `test_data.py` (4): `GRANT`, `DROP ROLE`. Role administration, and test-only helpers. Leave.

### D. Tests (not production)

- `tests/` writes (about 60 statements) use raw SQL to seed fixtures. Leave them raw: a test that seeds through the
  same helper it tests proves nothing. Convert only where a helper is itself under test.

## Safety rules

- Money and settlement writes (`services/bank.py`, the `dal` settle paths) are high risk. Convert them with a test that
  pins the ledger rows, and never in a combined change.
- A write that must stop the caller on failure cannot use `update()` on the pool path (it returns `False` without
  raising). Use a passed `conn` and check the result.

## Order

1. Review A (`dal/table.py`, `dal/game.py`, `dal/bet.py`, `services/bots.py`), one module per commit.
2. Decide the casino bank path (B), with the owner, before any money write changes.
3. Helper extension (`on_conflict`, `where`) in bbsengine6, shared with empyre.
4. Re-run the casino suite against its saved baseline after each commit.

## Status

- [ ] scan complete (this file)
- [ ] A reviewed and converted
- [ ] B decided (bank path, aiosql loader)
- [ ] helper extension available (bbsengine6)
