-- Anonymous scores for the benchmark line ("better than N% of sites scanned in the last 90 days").
-- One row per site and day: the site address and its score. No user data.
create table if not exists public.scan_scores (
  host text not null check (length(host) between 3 and 253),
  scanned_on date not null default current_date,
  score smallint not null check (score between 0 and 100),
  primary key (host, scanned_on)
);
alter table public.scan_scores enable row level security;
-- No policies: only the server (secret key) reads and writes.
revoke all on public.scan_scores from anon, authenticated;

create index if not exists scan_scores_day on public.scan_scores (scanned_on);

-- The latest score per site in the last 90 days, and how many of those sites score lower than s.
create or replace function public.score_benchmark(s int)
returns table (n bigint, below bigint)
language sql stable security invoker set search_path = public as $$
  with latest as (
    select distinct on (host) host, score from public.scan_scores
    where scanned_on >= current_date - 90
    order by host, scanned_on desc
  )
  select count(*)::bigint, count(*) filter (where score < s)::bigint from latest;
$$;
revoke execute on function public.score_benchmark(int) from public, anon, authenticated;
grant execute on function public.score_benchmark(int) to service_role;
