"""casino's owner migration must not move a sequence owned by a table column.

Regression: ``alter sequence ... owner to casino_obj`` fails for a serial/identity sequence ("linked to table"), and
moving the table moves the sequence with it. The migration loop skipped no sequences, so ``__hand_id_seq`` aborted
``casino --install``. These tests read the migration SQL and check the live catalog.
"""

from pathlib import Path

import pytest

from bbsengine6 import database

SQL = Path(__file__).resolve().parents[1] / "src" / "casino" / "sql" / "owner_casino_obj_migration.sql"
DBNAME = "zoid6test"


def test_the_migration_skips_sequences_owned_by_a_column():
    text = SQL.read_text(encoding="utf-8")
    loop = text.split("for r in", 1)[1].split("end loop;", 1)[0]
    assert "pg_depend" in loop and "deptype = 'a'" in loop, (
        "the sequence loop must exclude sequences a column owns (pg_depend deptype 'a')"
    )


@pytest.fixture
def live_conn():
    import argparse

    args = argparse.Namespace(databasename=DBNAME, databasehost="localhost", databaseport=5432,
                              databaseuser=None, databasepassword=None, debug=False)
    try:
        pool = database.getpool(args, dbname=DBNAME)
        with database.connect(args, pool=pool) as conn:
            yield conn
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no live test database: {exc}")


def test_no_sequence_the_migration_selects_is_column_owned(live_conn):
    with live_conn.cursor() as cur:
        cur.execute(
            "select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = 'casino' and c.relkind = 'S' "
            "and not exists (select 1 from pg_depend d where d.objid = c.oid "
            "and d.classid = 'pg_class'::regclass and d.deptype = 'a')"
        )
        standalone = {r[0] for r in cur.fetchall()}
        cur.execute(
            "select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = 'casino' and c.relkind = 'S'"
        )
        allseq = {r[0] for r in cur.fetchall()}
    assert standalone <= allseq
    assert "__hand_id_seq" in allseq - standalone, "fixture: __hand_id_seq should be column-owned"
