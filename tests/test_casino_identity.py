"""casino's message identity: the install creates casino:message, after the objects and before the bank step."""

import inspect
from unittest.mock import patch

from casino import __main__ as entry


def test_the_identity_is_casinos_namespaced_moniker():
    from bbsengine6.member import lib as member_lib

    assert member_lib.app_identity_moniker("casino") == "casino:message"


def test_the_install_creates_the_identity_before_the_bank_step():
    src = inspect.getsource(entry._run_install)
    assert "ensure_casino_identity" in src
    assert src.index("ensure_casino_identity") < src.index("bank_install.fund_app")


def test_the_identity_step_calls_the_bbsengine6_helper(monkeypatch):
    called = []
    monkeypatch.setattr("bbsengine6.member.lib.ensure_app_identity", lambda args, app, **k: called.append(app) or f"{app}:message")
    from casino import identity

    identity.ensure_casino_identity(None, pool=None)
    assert called == ["casino"]
