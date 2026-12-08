# casino_bank is populated from zoid6_bank

Status: open. The funding step exists, but it has not been run successfully on zoid6, and it has the same gap empyre had.

## Current state

- [x] `zoid6_bank` holds 9,900,000 on zoid6 (`zoid6 --install` issued 10,000,000; empyre took 100,000).
- [ ] `casino_bank` does not exist on zoid6. `bank.__account` has no row for it.
- [x] `src/casino/bank_install.py` funds `casino_bank` from `zoid6_bank` for the amount in zoid6's
      `bank_accounts.apps.casino` (100,000 in `zoid6.json`).

## Defect

`fund_app` calls `svc.install_app_account(...)` without creating the account first. `allocate()` moves money between
existing accounts only, so a fresh database fails with "no bank account named casino_bank". empyre had this defect and
was fixed in `9b1cf8a` by calling `svc.account.get_or_create(...)` before funding.

## To do

- [ ] Add `svc.account.get_or_create(f"{APP}_bank", 0)` to `fund_app`, after the pool check and before
      `install_app_account`. The call lives on `svc.account`, not on `BankService`.
- [ ] Test first: a fund with an empty `casino_bank` creates it, then funds it. Use a guard that checks the real
      `BankService` / `Account` classes so a mock cannot hide a wrong call path.
- [ ] Run `casino --install` as a superuser, after `zoid6 --install` and `empyre --install`, and confirm
      `casino_bank` holds 100,000 and `zoid6_bank` holds 9,800,000.
- [ ] Confirm `casino --install` is idempotent: a rerun funds nothing more.

## Notes

- Install order: `zoid6 --install`, then `empyre --install` and `casino --install`. Both app installs need the pool.
- The pool and amounts come from zoid6's config, not from casino's.
