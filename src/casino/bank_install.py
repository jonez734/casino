"""casino's share of zoid6's install-time bank allocation, and the step that funds casino_bank with it.

The pool and per-app amounts are zoid6's (zoid6.json, bank_accounts). casino reads its own amount from there and funds
casino_bank from zoid6_bank through bbsengine6's install_app_account, which is idempotent. The step refuses first
when zoid6_bank has no pool, which means ``zoid6 --install`` has not run.
"""

from __future__ import annotations

import argparse

from bbsengine6 import bank, io

APP = "casino"
POOL_ACCOUNT = "zoid6_bank"


def zoid6_allocation() -> dict:
    from zoid6 import bank_allocation

    return bank_allocation.load()


def amount_for(app: str, allocation: dict | None = None) -> int:
    alloc = allocation if allocation is not None else zoid6_allocation()
    return int(alloc["apps"][app])


def fund_app(args: argparse.Namespace, *, allocation: dict | None = None) -> dict:
    alloc = allocation if allocation is not None else zoid6_allocation()
    svc = bank.BankService(args)
    if svc.get_balance(POOL_ACCOUNT) <= 0:
        io.echo(f"{APP} --install: {POOL_ACCOUNT} has no pool; run 'zoid6 --install' first", level="error")
        return {"success": False, "message": "zoid6 --install has not run"}
    # install_app_account moves money between existing accounts only, so casino_bank is created (zero balance) before it is
    # funded. get_or_create leaves an existing account alone, so a rerun funds nothing.
    svc.account.get_or_create(f"{APP}_bank", 0)
    svc.account.set_currency(f"{APP}_bank", "tokens")
    result = svc.install_app_account(APP, amount_for(APP, alloc), pool=POOL_ACCOUNT)
    if not result.get("success"):
        io.echo(f"{APP} --install: bank funding failed: {result.get('message')}", level="error")
        return {"success": False, "message": result.get("message", "funding failed")}
    return result

