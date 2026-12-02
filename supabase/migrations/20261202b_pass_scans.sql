-- Tester passes can hold many scans (up to 50 for each tester), and each unlocked scan uses one.
-- Two changes to claim_report:
--   1. a pass grant gives no free rescan, so the count of used scans is exact
--   2. the same grant can unlock the same site again (before, the second time broke the unique rule on unlocks)
create or replace function public.claim_report(p_user uuid, p_host text, p_url text, p_scan_key text)
returns table (report_id uuid, kind text, plan text, status text)
language plpgsql security definer set search_path = '' as $$
#variable_conflict use_column
declare r public.reports; u public.unlocks; g public.grants; v_kind text;
begin
  perform pg_advisory_xact_lock(hashtext(p_user::text));

  select * into r from public.reports x where x.user_id = p_user and x.host = p_host and x.scan_key = p_scan_key;
  if found then
    select gg.plan into plan from public.unlocks uu join public.grants gg on gg.id = uu.grant_id where uu.id = r.unlock_id;
    return query select r.id, r.kind, plan, 'ok'::text; return;
  end if;

  select uu.* into u from public.unlocks uu join public.grants gg on gg.id = uu.grant_id
   where uu.user_id = p_user and uu.host = p_host and gg.revoked_at is null
     and uu.rescans_until > now() and (uu.rescans_left is null or uu.rescans_left > 0)
   order by uu.rescans_left is null desc, uu.rescans_until desc limit 1;
  if found then
    if u.rescans_left is not null then
      update public.unlocks set rescans_left = rescans_left - 1 where id = u.id;
    end if;
    v_kind := 'rescan';
  else
    select gg.* into g from public.grants gg
     where gg.user_id = p_user and gg.revoked_at is null and gg.reports_used < gg.reports_total
       and (gg.valid_until is null or gg.valid_until > now())
     order by gg.valid_until is null, gg.valid_until, gg.created_at limit 1;
    if not found then
      return query select null::uuid, null::text, null::text, 'no_credit'::text; return;
    end if;
    update public.grants set reports_used = reports_used + 1 where id = g.id;
    insert into public.unlocks (user_id, grant_id, host, rescans_left, rescans_until)
    values (p_user, g.id, p_host,
            case when g.polar_order_id like 'pass:%' then 0 when g.plan = 'single' then 1 else null end,
            case when g.plan = 'single' then now() + interval '30 days' else g.valid_until end)
    on conflict (user_id, grant_id, host) do update
      set rescans_left = excluded.rescans_left, rescans_until = excluded.rescans_until
    returning * into u;
    v_kind := 'full';
  end if;

  insert into public.reports (user_id, unlock_id, host, url, scan_key, kind)
  values (p_user, u.id, p_host, p_url, p_scan_key, v_kind) returning * into r;
  select gg.plan into plan from public.grants gg where gg.id = u.grant_id;
  return query select r.id, v_kind, plan, 'ok'::text;
end $$;
