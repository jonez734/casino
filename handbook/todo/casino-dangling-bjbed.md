# Casino bjbed_a and bjbed_b: dangling player rows

Status: open, needs a decision from the user. The bank accounts were dropped in one transaction; the casino player rows
were not.

Facts:
- Backup of the drop: `backups/zoid6-bjbed-drop.sql`.
- The casino player rows `bjbed_a` and `bjbed_b` still exist, with `membermoniker` pointing at the removed accounts.
- Nothing in the empyre code reads them.

Decision needed: remove the two casino player rows, or relink them to new accounts.

- [ ] User decides: remove, or relink (and to which accounts).
- [ ] Check no casino table references the rows before removing (foreign keys, bets, history).
- [ ] Take a backup of the `casino` schema first.
- [ ] Apply the chosen fix on `zoid6test`, then `zoid6`.
- [ ] Verify no casino row points at a missing bank account.
