-- casino_member: the group role a provisioned casino player belongs to. NOLOGIN; members join it at provisioning.
-- Grants what a playing member needs on casino's tables: play, the player and bank rows they use, and read access.
-- No empyre access (that is empyre's).
--
-- Run as a superuser (for example jam). Casino's tables are owned by casino_obj, so only a superuser or that owner
-- can grant on them; a non-superuser is refused with "permission denied for table". Idempotent: safe to re-run.

do $guard$
begin
    if not (select rolsuper from pg_roles where rolname = current_user) then
        raise exception 'casino_member_role.sql must run as a superuser (current role: %)', current_user;
    end if;
end
$guard$;

do $role$
begin
    if not exists (select 1 from pg_roles where rolname = 'casino_member') then
        create role casino_member nologin;
    end if;
end
$role$;

grant usage on schema casino to casino_member;
grant select, insert, update, delete on casino.__player, casino.__bank_player, casino.__account,
    casino.__banktransaction, casino.__game, casino.__hand, casino.__betlog, casino.__log,
    casino.__slot_spin, casino.__table, casino.__tabletransfer, casino.__shoe_event,
    casino.__poker_state, casino.__bank_table to casino_member;
grant select on casino.player, casino.bank_player, casino.account, casino.game, casino.hand, casino.betlog,
    casino.log, casino.banktransaction, casino.bank_table to casino_member;
