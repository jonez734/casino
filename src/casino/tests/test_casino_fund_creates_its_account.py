"""casino --install funds casino_bank from zoid6_bank. The app account must be created first: install_app_account only moves
money between existing accounts, so a fresh database with no casino_bank row failed the funding step."""

from unittest.mock import MagicMock, patch

from casino import bank_install


def test_fund_app_creates_the_casino_account_before_funding_it():
    order = []
    svc = MagicMock()
    svc.get_balance.return_value = 9_000_000
    svc.account.get_or_create.side_effect = lambda *a, **k: order.append("create")
    svc.install_app_account.side_effect = lambda *a, **k: (order.append("fund") or {"success": True})
    with patch.object(bank_install.bank, "BankService", return_value=svc):
        result = bank_install.fund_app(MagicMock(), allocation={"pool": 10_000_000, "apps": {"casino": 100_000}})
    assert result["success"] is True
    svc.account.get_or_create.assert_called_once_with("casino_bank", 0)
    assert order == ["create", "fund"]


def test_fund_app_creates_the_account_on_a_fresh_database_then_funds_it():
    """The regression: on a database with no casino_bank, fund_app must not fail before creating it."""
    svc = MagicMock()
    svc.get_balance.return_value = 9_000_000
    svc.install_app_account.side_effect = lambda app, amt, pool: (
        {"success": True} if svc.account.get_or_create.called else {"success": False, "message": "no bank account named casino_bank"}
    )
    with patch.object(bank_install.bank, "BankService", return_value=svc):
        result = bank_install.fund_app(MagicMock(), allocation={"pool": 10_000_000, "apps": {"casino": 100_000}})
    assert result["success"] is True


def test_the_casino_account_is_created_as_tokens_not_credits():
    """Casino's accounts are tokens (handbook casino-tokens-accounts). The bank defaults new accounts to credits, so the
    account's currency is set. zoid6's pool (zoid6_bank) is shared and stays credits."""
    svc = MagicMock()
    svc.get_balance.return_value = 9_000_000
    svc.install_app_account.return_value = {"success": True}
    with patch.object(bank_install.bank, "BankService", return_value=svc):
        bank_install.fund_app(MagicMock(), allocation={"pool": 10_000_000, "apps": {"casino": 100_000}})
    svc.account.set_currency.assert_called_once_with("casino_bank", "tokens")
