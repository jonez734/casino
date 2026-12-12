# Casino role tests need casino's tables on the test database

Status: open. The tests in `src/tests/test_game_member_roles.py` need casino installed on the database they run against.
The rehearsal copy (`zoid6test`) has no casino tables, so they fail there with `relation "casino.player" does not exist`.

- [ ] Run `test_game_member_roles.py` against live `zoid6` once casino is verified, as a read-only run (or on a copy restored from a live backup).
- [ ] If they pass on the copy, record the result here.
- [ ] If casino's tables are missing on the copy, restore the copy from a live backup of the `casino` schema, then rerun.
- [ ] Confirm the casino suite count does not rise above its baseline (105 failures on the rehearsal copy, all from the missing tables).
