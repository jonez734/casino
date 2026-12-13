"""CasinoBankService.exchange: casino uses a fixed 1:1 rate and refuses non-positive amounts.

Mirrors empyre's EmpyreBankService. The rate is not per player: every exchange passes (1, 1) to
bbsengine6's BankService.exchange, and a non-positive or non-integer amount never reaches the ledger.
"""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from casino.services.bank import CasinoBankService, CASINO_EXCHANGE_RATIO


def test_the_casino_rate_is_a_fixed_one_to_one():
    assert CASINO_EXCHANGE_RATIO == (1, 1)


def test_exchange_passes_the_fixed_rate_to_bbsengine6():
    with patch("casino.services.bank.BankModule") as cls:
        cls.return_value.exchange.return_value = {"success": True}
        svc = CasinoBankService(SimpleNamespace(debug=False))
        svc.exchange("jam", 4, to="tokens", token_moniker="jam_credits")
    cls.return_value.exchange.assert_called_once_with(
        "jam", 4, to="tokens", ratio=(1, 1), token_moniker="jam_credits"
    )


@pytest.mark.parametrize("amount", [0, -1, 2.5, True, "4"])
def test_a_non_positive_or_non_integer_amount_is_refused_before_the_ledger(amount):
    with patch("casino.services.bank.BankModule") as cls:
        svc = CasinoBankService(SimpleNamespace(debug=False))
        result = svc.exchange("jam", amount, to="tokens", token_moniker="jam_credits")
    assert result["success"] is False
    cls.return_value.exchange.assert_not_called()


def test_a_table_bank_account_is_created_as_tokens_not_credits():
    """Casino's table accounts are tokens (handbook casino-tokens-accounts). The runtime insert must set the currency, or
    the bank default (credits) applies and the account is wrong from its first use."""
    from unittest.mock import MagicMock

    from casino.services import bank as bank_mod

    svc = bank_mod.BankService.__new__(bank_mod.BankService)
    svc.args = SimpleNamespace()
    svc._pool = None
    cur = MagicMock()
    cur.fetchone.side_effect = [None, None, None]
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    cm = MagicMock()
    cm.__enter__.return_value = conn
    cm.__exit__.return_value = False
    with patch.object(bank_mod.dal_table, "get_table", return_value={"ownermoniker": "zz_owner"}), \
         patch.object(bank_mod.casino_conn, "connect", return_value=cm), \
         patch.object(bank_mod, "Account") as acct_cls:
        acct_cls.return_value.ensure.return_value = {"id": 7}
        svc._get_or_create_account("zz_table")
    # The account is created by bbsengine6 with the tokens currency; casino does not write the account row itself.
    assert acct_cls.return_value.ensure.call_args.kwargs.get("currency") == "tokens"
    raw = [c.args[0] for c in cur.execute.call_args_list if "INSERT INTO bank.__account" in c.args[0]]
    assert not raw, "casino must not write bank.__account itself"
