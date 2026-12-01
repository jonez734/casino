"""casino --install funds casino_bank from zoid6's allocation, after the pool exists in zoid6_bank.

It refuses before the bank step when zoid6_bank has no pool. A rerun funds nothing.
"""

import argparse
from unittest.mock import MagicMock, patch

from casino import bank_install


def test_the_amount_comes_from_zoid6s_allocation():
    alloc = {"pool": 10_000_000, "apps": {"empyre": 100_000, "casino": 100_000}}
    assert bank_install.amount_for("casino", alloc) == 100_000


def test_install_refuses_when_zoid6_has_no_pool():
    bank = MagicMock()
    bank.get_balance.return_value = 0
    with patch.object(bank_install.bank, "BankService", return_value=bank):
        result = bank_install.fund_app(argparse.Namespace(debug=False),
                                       allocation={"pool": 10_000_000, "apps": {"casino": 100_000}})
    assert result["success"] is False
    bank.install_app_account.assert_not_called()


def test_install_funds_casino_bank_when_the_pool_exists():
    bank = MagicMock()
    bank.get_balance.return_value = 10_000_000
    bank.install_app_account.return_value = {"success": True}
    with patch.object(bank_install.bank, "BankService", return_value=bank):
        result = bank_install.fund_app(argparse.Namespace(debug=False),
                                       allocation={"pool": 10_000_000, "apps": {"casino": 100_000}})
    assert result["success"] is True
    bank.install_app_account.assert_called_once_with("casino", 100_000, pool="zoid6_bank")
