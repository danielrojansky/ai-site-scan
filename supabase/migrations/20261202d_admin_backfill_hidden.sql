-- Admin panel 4.4.2: hide example and own sites, and mark rows copied in from older records.

-- Where a scan_log row came from: 'live' (written by /api/scan) or 'backfill' (copied from the Vercel logs
-- and PostHog for the scans before logging started).
alter table public.scan_log add column if not exists source text not null default 'live';

-- Sites the admin panel does not show: test domains, the demo buttons on the home page, and our own site.
-- The rows stay in scan_log; only the panel hides them.
create or replace function public.admin_hidden_host(h text) returns boolean
language sql immutable set search_path = '' as $$
  select h in ('example.com', 'example.org', 'example.net', 'react.dev', 'anthropic.com', 'excalidraw.com', 'getaisitescan.com')
      or h ~ '\.(example|test|invalid|localhost)$'
      or h ~ '\.(example\.com|example\.org|example\.net)$'
$$;

-- The scans the panel shows.
create or replace view public.scan_log_visible with (security_invoker = true) as
  select * from public.scan_log where not public.admin_hidden_host(host);
revoke all on public.scan_log_visible from anon, authenticated;

create or replace function public.admin_stats(p_days int)
returns jsonb language sql stable security definer set search_path = '' as $$
  with s as (
    select * from public.scan_log
    where created_at >= now() - make_interval(days => greatest(1, least(p_days, 365)))
      and not public.admin_hidden_host(host)
  )
  select jsonb_build_object(
    'scans', (select count(*) from s),
    'fresh', (select count(*) from s where not cached),
    'failed', (select count(*) from s where status <> 200),
    'sites', (select count(distinct host) from s),
    'visitors', (select count(distinct visitor) from s where visitor is not null),
    'logged_in', (select count(*) from s where user_id is not null),
    'avg_score', (select round(avg(score)) from s where score is not null and status = 200),
    'backfilled', (select count(*) from s where source = 'backfill'),
    'leads', (select count(*) from public.leads where last_at >= now() - make_interval(days => greatest(1, least(p_days, 365)))),
    'leads_marketing', (select count(*) from public.leads where marketing and unsubscribed_at is null),
    'leads_total', (select count(*) from public.leads),
    'per_day', coalesce((select jsonb_agg(d order by d->>'day') from (
        select jsonb_build_object('day', to_char(created_at at time zone 'Asia/Jerusalem', 'YYYY-MM-DD'),
                                  'scans', count(*), 'sites', count(distinct host)) d
        from s group by to_char(created_at at time zone 'Asia/Jerusalem', 'YYYY-MM-DD') ) x), '[]'::jsonb),
    'top_hosts', coalesce((select jsonb_agg(t) from (
        select host, count(*) scans, max(created_at) last_at,
               (array_agg(score order by created_at desc) filter (where score is not null))[1] last_score
        from s group by host order by count(*) desc, max(created_at) desc limit 100 ) t), '[]'::jsonb),
    'countries', coalesce((select jsonb_agg(c) from (
        select coalesce(country, '?') country, count(*) scans from s group by 1 order by 2 desc limit 20 ) c), '[]'::jsonb)
  );
$$;
revoke all on function public.admin_stats(int) from public, anon, authenticated;
grant execute on function public.admin_stats(int) to service_role;
