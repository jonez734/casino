# casino: move install and bank writes onto bbsengine6 helpers

**Status: DEFERRED.** No casino change starts until you say so. The empyre and bbsengine6 work comes first.

Companion to `raw-sql-to-database-helpers.md` (the row-write scan) and `casino-tokens-accounts.md` (the live currency
step). Settled rules, from the empyre and bbsengine6 work:

- bbsengine6 is agnostic. It names no game and no bank account. Casino passes its own pool and amount.
- `install_app_account` takes a required `pool` (the zoid6 default is being removed from bbsengine6).
- Writes that must stop the install use `raise_on_error=True`.
- A passed `conn` is used as given: nothing inside a helper commits or rolls back a session it did not open.

## 1. Bank install on the bbsengine6 helpers

- [ ] casino's `bank_install` (`src/casino/bank_install.py`) funds `casino_bank` through
      `BankService.install_app_account(app, amount, pool=<pool>, conn=conn)` with an explicit pool, not a default
- [ ] the amount comes from zoid6's config (`bank_accounts`), passed in; casino reads no zoid6 config itself
- [ ] the pool precheck is the shared helper (`has_pool`), once bbsengine6 provides it; until then, keep casino's check
- [ ] casino's accounts are created with `Account.ensure(..., currency="tokens")` (already true for table accounts)
- [ ] tests first: funded on the passed conn; a refused transfer fails the step; a rerun moves nothing
- [ ] depends on bbsengine6: required `pool` on `install_app_account` (step 1 of the bbsengine6 todo)

## 2. Account creation: one writer

- [x] table bank accounts go through `Account.ensure` (a609a1c)
- [ ] confirm no other casino path writes `bank.__account` by hand: `rg "insert into bank.__account" src/casino`

## 3. Raw SQL row writes (see `raw-sql-to-database-helpers.md`)

Section A, one module per commit, converted to `database.insert` / `update` with `raise_on_error=True`:

- [ ] `dal/table.py` (5 writes): review, convert single-row inserts and single-key updates
- [ ] `dal/game.py` (5 writes): review, convert
- [ ] `dal/bet.py` (7 writes): review, convert
- [ ] `services/bots.py` (2 writes): review, convert

Section B, after the bbsengine6 helper options exist (`on_conflict="nothing"`, `where` / `where_not` on update):

- [ ] `on conflict` writes in casino, converted to `insert(..., on_conflict="nothing", conflict=...)`
- [ ] guarded updates, converted to `update(..., where_not=...)`

Section C, stays raw (not row writes or test fixtures):

- [ ] `test_data.py` role grants and drops (`GRANT`, `DROP ROLE`)
- [ ] test fixtures in `tests/` (seeding through the helper under test proves nothing)

## 4. Money path (decide first; do not combine with anything)

- [ ] `services/bank.py` `_transfer` and `_record_transaction` (raw balance updates and ledger inserts) duplicate
      bbsengine6's transfer rules. Decide: move to `allocate`, or to `add_funds` / `remove_funds`, or keep raw.
- [ ] if moved: ledger tests first (the ledger rows settlement reads must not change shape)
- [ ] settlement paths in `dal` are high risk; convert with tests that pin the ledger rows

## 5. aiosql layer

- [ ] `dal/aiosql/*` (table 4, game 4, bet 2 writes) loads SQL by name. Converting means changing the loader.
      Separate plan. Do not convert these with section 3.

## 6. Live database (run by jam or zoid6, not opencode)

- [ ] `casino_bank` currency to `tokens`, after a backup of `bank`. See `casino-tokens-accounts.md`.
- [ ] after bbsengine6 `migrate_shop_datecreated.sql` is applied, re-run the casino install check

## 7. Known gaps and baselines

- [ ] `playingcarddata` is not installed in this environment, so `src/casino/tests/test_tk_card_names.py` cannot be
      collected. Install it or exclude it, and record which.
- [ ] record a casino baseline before any change: the full failure id list, saved under `captures/`. Known
      pre-existing failures include `test_full_hand_flow` (poker) and `test_second_user_can_join_existing_table`.
      Entries that fail only in the full run (order-dependent) are noted separately.

## Verification for every item

- [ ] casino suite compared against the saved baseline; no new failure ids
- [ ] bbsengine6 suite unchanged (8 known pre-existing failures)
- [ ] each change in its own commit, explicit paths, nothing pushed
