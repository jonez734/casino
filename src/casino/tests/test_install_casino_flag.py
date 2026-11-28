"""casino's install provides the CASINO member flag, idempotently, so a fresh database can grant casino_member.

Mirrors empyre's EMPYRE flag. The insert is the one row casino owns in engine.member_flag; default false.
"""

import importlib
import inspect

startup_main = importlib.import_module("casino.startup.main")


def test_the_install_inserts_the_casino_flag_once_and_idempotently():
    src = inspect.getsource(startup_main.main)
    assert src.count("insert into engine.member_flag") == 1
    assert "'CASINO'" in src
    assert "on conflict (name) do nothing" in src
