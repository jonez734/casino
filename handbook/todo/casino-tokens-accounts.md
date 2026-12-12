# Casino setup creates accounts as tokens

Status: done in code. casino_bank (install) is created as tokens (casino 21a07e1, bbsengine6 cd395b2). Table accounts created at runtime are tokens (casino 089daba). Existing live rows need one jam update: see Live.
Casino's own accounts must be `tokens`; `jam` stays `credits`.

Facts:
- `bank.__account.currency` is `citext not null default 'credits'` (bbsengine6 `3e84b3b`, applied to live `zoid6`).
- Empyre's install sets its accounts to `coins` (`bank_install.set_empyre_currency`).
- Casino setup does not yet set `tokens`, so its accounts are created as `credits`.

- [x] In the casino repo, make the account create path set `currency = 'tokens'` for casino accounts.
- [x] Leave `jam` as `credits`: it is shared by casino and empyre.
- [x] Add a test that a new casino account is `tokens`.
- [x] Runtime table accounts (`services/bank.py`, `_get_or_create_account`) are created as `tokens` (casino 089daba, test: test_casino_bank_service).
- [ ] Existing casino accounts on live: convert the ones still in `credits` (see Live). The role `opencode` cannot read bank.__account, so the list is taken as `jam`.
- [ ] Verify on `zoid6test`.

## Live

- [ ] As jam, list casino's accounts and their currency (read-only):
      `select moniker, currency, balance from bank.__account where moniker = 'casino_bank' or moniker in (select table_moniker from casino.__bank_table) order by 1;`
- [ ] As jam: back up `bank`, then convert the casino-owned accounts still in `credits`. Each is one account the casino install or
      a table created before 089daba; `jam` (shared with empyre) is not one of them. Example for casino_bank:
      `update bank.__account set currency = 'tokens' where moniker = 'casino_bank';`
- [ ] Verify with `scripts/check-empyre-bringup.sql`, and the table accounts with the query above.
