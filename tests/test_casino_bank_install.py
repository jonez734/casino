"""casino --install funds casino_bank from zoid6_bank. allocate() moves money between existing accounts only, so the
install creates casino_bank first (Account.get_or_create on svc.account, zero balance), then funds it.

The guard test checks the real BankService and Account classes, so a wrong call path fails here rather than at install.
"""

import importlib
from unittest.mock import MagicMock, patch

bank_install = importlib.import_module("casino.bank_install")


def test_the_app_account_is_created_before_it_is_funded():
    svc = MagicMock()
    svc.get_balance.return_value = 10_000_000
    order = []
    svc.account.get_or_create.side_effect = lambda *a, **k: order.append("create") or {"moniker": "casino_bank"}
    svc.install_app_account.side_effect = lambda *a, **k: order.append("fund") or {"success": True}
    with patch.object(bank_install.bank, "BankService", return_value=svc):
        result = bank_install.fund_app(MagicMock(), allocation={"pool": 1, "apps": {"casino": 100_000}})
    svc.account.get_or_create.assert_called_once_with("casino_bank", 0)
    assert order == ["create", "fund"]
    assert result["success"] is True


def test_no_pool_refuses_before_creating_anything():
    svc = MagicMock()
    svc.get_balance.return_value = 0
    with patch.object(bank_install.bank, "BankService", return_value=svc):
        result = bank_install.fund_app(MagicMock(), allocation={"pool": 1, "apps": {"casino": 1}})
    assert result["success"] is False
    svc.account.get_or_create.assert_not_called()
    svc.install_app_account.assert_not_called()


def test_the_account_call_path_exists_on_the_real_service():
    from bbsengine6.bank import bank as bank_mod

    assert not hasattr(bank_mod.BankService, "get_or_create")
    assert hasattr(bank_mod.Account, "get_or_create")
