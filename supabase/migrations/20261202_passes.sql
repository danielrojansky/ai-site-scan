-- Tester passes: a link (?pass=CODE) that gives each tester free report credits, with no checkout.
-- The tester still logs in (email code or Google), so the report is emailed and saved like a paid one.
-- A pass is one row here. To stop a link, set revoked_at. Only the server reads this table.

create table public.passes (
  code text primary key check (code ~ '^[A-Za-z0-9]{6,40}$'),
  label text,
  reports_per_user int not null default 1 check (reports_per_user between 1 and 50),
  max_users int not null default 20 check (max_users >= 1),
  expires_at timestamptz,
  revoked_at timestamptz,
  created_at timestamptz not null default now()
);
alter table public.passes enable row level security;  -- no policies: the browser cannot read it

-- Give this user the credits of a pass, once. The credit is a 'single' grant (1 rescan within 30 days),
-- with the order ID 'pass:<code>:<user>' so a repeat does nothing.
-- Returns: 'ok', 'already', 'invalid', 'expired' or 'full'.
create or replace function public.redeem_pass(p_user uuid, p_code text) returns text
language plpgsql security definer set search_path = '' as $$
declare p public.passes; v_order text; v_users int;
begin
  select * into p from public.passes x where x.code = p_code for update;
  if not found or p.revoked_at is not null then return 'invalid'; end if;
  v_order := 'pass:' || p.code || ':' || p_user::text;
  if exists (select 1 from public.grants g where g.polar_order_id = v_order) then return 'already'; end if;
  if p.expires_at is not null and p.expires_at <= now() then return 'expired'; end if;
  select count(*) into v_users from public.grants g where g.polar_order_id like 'pass:' || p.code || ':%';
  if v_users >= p.max_users then return 'full'; end if;
  insert into public.grants (user_id, plan, polar_order_id, reports_total)
  values (p_user, 'single', v_order, p.reports_per_user);
  return 'ok';
end $$;

revoke all on function public.redeem_pass(uuid, text) from public, anon, authenticated;
grant execute on function public.redeem_pass(uuid, text) to service_role;
