"""Casino creates its table bank accounts through bbsengine6's Account.ensure, with the tokens currency.

The account row is written by bbsengine6 (one place for the currency rule), not by a raw INSERT in casino. The table
mapping rows are written on the same connection, after the account exists.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from casino.services import bank as casino_bank


def _service():
    with patch.object(casino_bank, "BankModule"):
        return casino_bank.BankService(SimpleNamespace(debug=False, databasename="zoid6test"))


@pytest.mark.unit
def test_the_account_is_created_through_bbsengine6_ensure_with_tokens():
    svc = _service()
    conn = MagicMock()
    with patch.object(casino_bank, "casino_conn") as cc, \
         patch.object(casino_bank, "dal_table") as dt, \
         patch.object(svc, "_get_bank_account_id", return_value=None), \
         patch.object(casino_bank, "Account") as acct_cls:
        cc.connect.return_value.__enter__.return_value = conn
        dt.get_table.return_value = {"ownermoniker": "jam_credits"}
        acct_cls.return_value.ensure.return_value = {"id": 42}
        svc._get_or_create_account("jam")
    acct_cls.return_value.ensure.assert_called_once()
    call = acct_cls.return_value.ensure.call_args
    assert call.args[0] == "jam_credits"
    assert call.kwargs.get("currency") == "tokens"


@pytest.mark.unit
def test_an_existing_owner_account_is_not_recreated():
    svc = _service()
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    with patch.object(casino_bank, "casino_conn") as cc, \
         patch.object(casino_bank, "dal_table") as dt, \
         patch.object(svc, "_get_bank_account_id", return_value=None), \
         patch.object(casino_bank, "Account") as acct_cls:
        cc.connect.return_value.__enter__.return_value = conn
        dt.get_table.return_value = {"ownermoniker": "jam_credits"}
        acct_cls.return_value.ensure.return_value = {"id": 42}
        svc._get_or_create_account("jam")
    # ensure is idempotent: it returns the existing account, so casino never issues its own account INSERT.
    sqls = [c.args[0] for c in cur.execute.call_args_list]
    assert not any("insert into bank.__account" in s.lower() for s in sqls)


@pytest.mark.unit
def test_the_account_is_created_on_the_same_connection_as_the_table_mapping():
    svc = _service()
    conn = MagicMock()
    with patch.object(casino_bank, "casino_conn") as cc, \
         patch.object(casino_bank, "dal_table") as dt, \
         patch.object(svc, "_get_bank_account_id", return_value=None), \
         patch.object(casino_bank, "Account") as acct_cls:
        cc.connect.return_value.__enter__.return_value = conn
        dt.get_table.return_value = {"ownermoniker": "jam_credits"}
        acct_cls.return_value.ensure.return_value = {"id": 42}
        svc._get_or_create_account("jam")
    assert acct_cls.return_value.ensure.call_args.kwargs.get("conn") is conn
