-- Admin panel (v4.4): a log of every scan, and the emails from the "Email me this report" form.
-- Only the server (secret key) reads and writes these tables. The browser has no access.

-- One row per scan request that reached the scanner (fresh or from the 10-minute cache).
create table if not exists public.scan_log (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  host text not null check (length(host) between 1 and 253),
  url text not null check (length(url) <= 2048),
  status smallint not null,                 -- HTTP status of our answer: 200, 502, 500
  score smallint check (score between 0 and 100),
  cached boolean not null default false,
  fresh boolean not null default false,     -- a rescan asked for a new result
  country text check (length(country) <= 8),-- from Vercel (x-vercel-ip-country)
  visitor text check (length(visitor) <= 32),-- salted hash of the IP, to count unique visitors. Not the IP.
  user_id uuid references auth.users(id) on delete set null,
  duration_ms int
);
create index if not exists scan_log_time_idx on public.scan_log (created_at desc);
create index if not exists scan_log_host_idx on public.scan_log (host, created_at desc);
alter table public.scan_log enable row level security;  -- no policies: only the server
revoke all on public.scan_log from anon, authenticated;

-- One row per email and site. A repeat request updates the row.
create table if not exists public.leads (
  id bigint generated always as identity primary key,
  email text not null check (length(email) between 3 and 254),
  host text not null check (length(host) between 1 and 253),
  source text not null default 'report_form',
  score smallint,
  reminder boolean not null default false,
  marketing boolean not null default false, -- ticked "Send me AI readiness tips and offers"
  marketing_at timestamptz,                 -- when the consent was given (proof of opt-in)
  consent_text text,                        -- the exact box text the person ticked
  unsubscribed_at timestamptz,
  country text,
  requests int not null default 1,
  created_at timestamptz not null default now(),
  last_at timestamptz not null default now(),
  unique (email, host)
);
create index if not exists leads_time_idx on public.leads (last_at desc);
alter table public.leads enable row level security;
revoke all on public.leads from anon, authenticated;

-- Save or update a lead. Consent once given stays (until an unsubscribe); a later request without the tick does not remove it.
create or replace function public.upsert_lead(
  p_email text, p_host text, p_score int, p_reminder boolean, p_marketing boolean, p_consent text, p_country text
) returns void language sql security definer set search_path = '' as $$
  insert into public.leads (email, host, score, reminder, marketing, marketing_at, consent_text, country)
  values (lower(p_email), p_host, p_score, coalesce(p_reminder, false), coalesce(p_marketing, false),
          case when p_marketing then now() end, case when p_marketing then p_consent end, p_country)
  on conflict (email, host) do update set
    score = coalesce(excluded.score, public.leads.score),
    reminder = public.leads.reminder or excluded.reminder,
    marketing = (public.leads.marketing or excluded.marketing),
    marketing_at = case when excluded.marketing then now() else public.leads.marketing_at end,
    consent_text = case when excluded.marketing then excluded.consent_text else public.leads.consent_text end,
    unsubscribed_at = case when excluded.marketing then null else public.leads.unsubscribed_at end,
    country = coalesce(excluded.country, public.leads.country),
    requests = public.leads.requests + 1,
    last_at = now();
$$;

-- Numbers for the admin panel, for the last p_days days (Asia/Jerusalem days).
create or replace function public.admin_stats(p_days int)
returns jsonb language sql stable security definer set search_path = '' as $$
  with s as (
    select * from public.scan_log where created_at >= now() - make_interval(days => greatest(1, least(p_days, 365)))
  )
  select jsonb_build_object(
    'scans', (select count(*) from s),
    'fresh', (select count(*) from s where not cached),
    'failed', (select count(*) from s where status <> 200),
    'sites', (select count(distinct host) from s),
    'visitors', (select count(distinct visitor) from s where visitor is not null),
    'logged_in', (select count(*) from s where user_id is not null),
    'avg_score', (select round(avg(score)) from s where score is not null and status = 200),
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

revoke all on function public.upsert_lead(text, text, int, boolean, boolean, text, text) from public, anon, authenticated;
revoke all on function public.admin_stats(int) from public, anon, authenticated;
grant execute on function public.upsert_lead(text, text, int, boolean, boolean, text, text) to service_role;
grant execute on function public.admin_stats(int) to service_role;
