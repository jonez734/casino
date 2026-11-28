from bbsengine6 import database, io

from . import checkcasino


def init(args, **kwargs):
    io.register_emojis(
        {
            "slot": "\U0001f3b0",  # 🎰
            "card": "\U0001f0cf",  # 🃏
            "dice": "\U0001f3b2",  # 🎲
            "spade": "\U00002660",  # ♠
            "heart": "\U00002665",  # ♥
            "diamond": "\U00002666",  # ♦
            "club": "\U00002663",  # ♣
            "chip": "\U0001f0b2",  # 🂲
            "money": "\U0001f4b0",  # 💰
        }
    )
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def main(args, **kwargs):
    with database.context_pool(args) as pool, database.connect(args, pool=pool) as conn:

        # 1. Extensions — citext is required by casino.__player.moniker,
        #    casino.__player.membermoniker, and __bank_player.player_moniker.
        #    Fresh-DB bootstrap crashes on the first table creation without this.
        io.echo("extension {var:valuecolor}citext{var:labelcolor}: ", end="")
        if database.extensionavailable(args, "citext", conn=conn) is False:
            io.echo("not in pg_available_extensions", level="error")
            return False
        if database.extensioninstalled(args, "citext", conn=conn) is False:
            io.echo("install ", end="")
            if database.creatextension(args, "citext", conn=conn) is False:
                io.echo("fail", level="error")
                return False
        io.echo(" ok ", level="ok")

        # 2. Schema — created via schema.sql (which also issues inline GRANTs).
        #    Before importing schema.sql, ensure the ``casino`` schema is
        #    owned by the dedicated ``zoid6`` role so that
        #    ``manage_schema_priv`` (used in step 3 below, also owned by
        #    ``zoid6``) can GRANT on it. See ``checkcasino.py`` for the
        #    rationale and the allow-list gate.
        if checkcasino.main(args, conn=conn) is False:
            io.echo("fail", level="error")
            return False

        io.echo("schema {var:valuecolor}casino{var:labelcolor}: ", end="")
        if database.schemaexists(args, "casino", conn=conn) is False:
            io.echo("import ", end="")
            if (
                database.importsql(args, "schema.sql", conn=conn, package="casino.sql")
                is False
            ):
                io.echo("fail", level="error")
                return False
        io.echo(" ok ", level="ok")

        # 3. Schema privs — hybrid: schema.sql also issues inline GRANTs,
        #    but we re-assert here so privs survive a schema created by any
        #    other path (manual psql, a bootstrap script, etc.).
        #    Roles are assumed to already exist (bbsengine6.checkroles).
        for role in ("web", "term", "sysop", "zoid6", "bed"):
            io.echo(
                f"{{var:labelcolor}}priv casino.{{var:valuecolor}}USAGE"
                f"{{var:labelcolor}} -> {{var:valuecolor}}{role}{{var:labelcolor}}: ",
                end="",
            )
            if (
                database.manage_schema_priv(
                    args, "grant", "usage", "casino", role, conn=conn
                )
                is False
            ):
                io.echo("fail", level="error")
                return False
            io.echo(" ok ", level="ok")

        io.echo(
            f"{{var:labelcolor}}priv casino.{{var:valuecolor}}CREATE"
            f"{{var:labelcolor}} -> {{var:valuecolor}}sysop{{var:labelcolor}}: ",
            end="",
        )
        if (
            database.manage_schema_priv(
                args, "grant", "create", "casino", "sysop", conn=conn
            )
            is False
        ):
            io.echo("fail", level="error")
            return False
        io.echo(" ok ", level="ok")

        # 4. Classes — 26 entries, ordered for FK resolution.
        #    Each (class, sql_file) is checked via classexists and skipped
        #    if already present.  Migration files
        #    (hidden_table_migration.sql, table_shoe_migration.sql) are
        #    deliberately omitted — their columns are already in
        #    table.sql:14-15,19.
        failcount = 0

        classlist: tuple[tuple[str, str], ...] = (
            ("casino.__player", "player.sql"),
            ("casino.player", "player_view.sql"),
            ("casino.__table", "table.sql"),
            ("casino.table", "table_view.sql"),
            ("casino.map_cardtable_player", "map_cardtable_player.sql"),
            ("casino.__game", "game.sql"),
            ("casino.map_game_player", "map_game_player.sql"),
            ("casino.game", "game_view.sql"),
            ("casino.__account", "account.sql"),
            ("casino.account", "account_view.sql"),
            ("casino.__hand", "hand.sql"),
            ("casino.hand", "hand_view.sql"),
            ("casino.__betlog", "betlog.sql"),
            ("casino.betlog", "betlog_view.sql"),
            ("casino.__log", "log.sql"),
            ("casino.log", "log_view.sql"),
            ("casino.__slot_spin", "slots.sql"),
            ("casino.slot_spin", "slot_spin_view.sql"),
            # bank_migration.sql must follow table.sql — its FKs reference
            # casino.__table(moniker) and bank.__account(id).
            ("casino.__bank_table", "bank_table.sql"),
            ("casino.bank_table", "bank_table.sql"),
            ("casino.__bank_player", "bank_player.sql"),
            ("casino.bank_player", "bank_player.sql"),
            ("casino.__banktransaction", "bank_migration.sql"),
            ("casino.banktransaction", "bank_migration.sql"),
            ("casino.__tabletransfer", "bank_migration.sql"),
            ("casino.tabletransfer", "bank_migration.sql"),
        )

        for c, sql in classlist:
            io.echo(
                f"{{var:labelcolor}}class {{var:valuecolor}}{c}{{var:labelcolor}}: ",
                end="",
            )
            if database.classexists(args, c, conn=conn) is False:
                io.echo("import ", end="")
                if (
                    database.importsql(args, sql, conn=conn, package="casino.sql")
                    is False
                ):
                    failcount += 1
                else:
                    io.echo(" ok ", level="ok")
            else:
                io.echo("ok", level="ok")

        # 4b. Ownership. Objects created above run as the connecting role; move
        #     every casino table, view, sequence and function to casino_obj, the
        #     casino owner role. The schema stays with zoid6 (see checkcasino).
        io.echo(
            f"{{var:labelcolor}}owner migration {{var:valuecolor}}casino -> casino_obj{{var:labelcolor}}: ",
            end="",
        )
        if (
            database.importsql(
                args, "owner_casino_obj_migration.sql", conn=conn, package="casino.sql"
            )
            is False
        ):
            io.echo("fail", level="error")
            return False
        io.echo(" ok ", level="ok")
        # 4b1. Poker table state and the shoe audit log (casino.__poker_state, casino.__shoe_event),
        #      with the grants bed needs on them and on casino.__table. Runs after the owner move
        #      above, and then the objects it creates are moved to zoid6 by a second owner pass.
        io.echo("{var:labelcolor}migration {var:valuecolor}shoe_audit{var:labelcolor}: ", end="")
        if (
            database.importsql(args, "shoe_audit_migration.sql", conn=conn, package="casino.sql")
            is False
        ):
            io.echo("fail", level="error")
            return False
        io.echo(" ok ", level="ok")

        # 4b2. Second owner pass: objects created by the shoe migration above belong to casino_obj too.
        io.echo(
            f"{{var:labelcolor}}owner migration {{var:valuecolor}}casino -> casino_obj (again){{var:labelcolor}}: ",
            end="",
        )
        if (
            database.importsql(
                args, "owner_casino_obj_migration.sql", conn=conn, package="casino.sql"
            )
            is False
        ):
            io.echo("fail", level="error")
            return False
        io.echo(" ok ", level="ok")

        # 4a. Play clock column on casino.__table (turn_seconds, default 0 = off). Before the
        #     table functions, which read it.
        io.echo("{var:labelcolor}migration {var:valuecolor}table.turn_seconds{var:labelcolor}: ", end="")
        if (
            database.importsql(args, "table_turn_seconds_migration.sql", conn=conn, package="casino.sql")
            is False
        ):
            io.echo("fail", level="error")
            return False
        io.echo(" ok ", level="ok")

        # 4a2. Round clock column on casino.__game (action_deadline). Before the table functions.
        io.echo("{var:labelcolor}migration {var:valuecolor}game.action_deadline{var:labelcolor}: ", end="")
        if (
            database.importsql(args, "game_clock_migration.sql", conn=conn, package="casino.sql")
            is False
        ):
            io.echo("fail", level="error")
            return False
        io.echo(" ok ", level="ok")

        # 4b0. Column migration: map_cardtable_player.joinedat. Existing installs skip the
        #      class file, so the column must be added here before the functions use it.
        io.echo("{var:labelcolor}migration {var:valuecolor}map_cardtable_player.joinedat{var:labelcolor}: ", end="")
        if (
            database.importsql(args, "map_cardtable_player_migration.sql", conn=conn, package="casino.sql")
            is False
        ):
            io.echo("fail", level="error")
            return False
        io.echo(" ok ", level="ok")

        # 4c. Table functions. bed's CasinoService calls these: engine.casino_read
        #     (list and get) and engine.casino_op (create, update, join, leave). They
        #     are zoid6-owned SECURITY DEFINER functions with EXECUTE granted to bed only.
        #     They read engine.__bed_token and engine.bed_is_sysop, which bed's install
        #     creates; a missing bed install fails here, not silently.
        for sqlfile in ("casino_read_functions.sql", "casino_op_functions.sql", "casino_settle_spin_functions.sql"):
            io.echo(f"{{var:labelcolor}}function {{var:valuecolor}}{sqlfile}{{var:labelcolor}}: ", end="")
            if (
                database.importsql(args, sqlfile, conn=conn, package="casino.sql")
                is False
            ):
                io.echo("fail", level="error")
                return False
            io.echo(" ok ", level="ok")

        # 4b. CASINO member flag — casino's own game-access flag, default false. A sysop sets it per member; the
        #     engine's game-role sync grants casino_member while it is set. Idempotent (on conflict do nothing).
        io.echo("member flag {var:valuecolor}CASINO{var:labelcolor}: ", end="")
        with conn.cursor() as cur:
            cur.execute(
                "insert into engine.member_flag(name, defaultvalue, description) "
                "values ('CASINO', 'f', 'Casino Player') on conflict (name) do nothing"
            )
        io.echo(" ok ", level="ok")

        # 5. Channel overrides — casino-specific tuning applied on top
        #    of the engine-level auto_seed (which already ran during
        #    bbsengine6.startup via the channel MessageRouter). Reads
        #    casino.channel_creator and casino.channel_overrides from
        #    args._casino_config (populated by MessageRouter._bootstrap_casino_config).
        #    Best-effort: warn-and-skip per option b.
        from . import checkchannels

        if checkchannels.main(args, conn=conn) is False:
            io.echo(
                "casino startup: checkchannels reported hard failure; "
                "continuing (overrides are non-fatal)",
                level="error",
            )

        return failcount == 0


