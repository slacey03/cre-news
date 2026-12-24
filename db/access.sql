-- Who can see what. Re-run safely after every pipeline rebuild.
-- Public (anon): only the teaser views. Members (signed-in, email on the members list): the full pipeline.

create table if not exists members (
  email_hash text primary key,          -- sha256 of the lower-cased email (keeps emails out of the public repo)
  note text,
  added_at timestamptz default now());
alter table members add column if not exists expires_at timestamptz;   -- null = no end date
alter table members enable row level security;
insert into members (email_hash, note) values
  ('05eb1d5eeff45c863f1b9a25799520d8c0a3c630167b4c47bc710e9c0e496b52', 'owner'),
  ('75a70b0ffc526998adbe6e8f36e242f01b3bfa354d5708431383ea2067dddfc9', 'member (added by owner 2026-11-12)')
  on conflict (email_hash) do nothing;
-- complimentary access (Summit Realty Advisors) through June 30, 2027 (Eastern); extended by owner Dec 4, 2026; ends on its own
insert into members (email_hash, note, expires_at) values
  ('8cee59bb01179abc8441dffb72d7dcd8e17730bb0ee83129343cab693eab0cc3', 'complimentary through 2027-06-30 (added by owner 2026-11-19, extended 2026-12-04)', '2027-07-01 00:00 America/New_York')
  on conflict (email_hash) do update set note = excluded.note, expires_at = excluded.expires_at;
-- extended free trial (Bennett Williams sign-up) through Dec 31, 2026 (Eastern); extended by owner Dec 9, 2026; ends on its own
insert into members (email_hash, note, expires_at) values
  ('0faa0a8c0c4a3604fa91d58b43520a744c08cde04a55a70e1eec9a8bb68110a1', 'trial extended by owner through 2026-12-31 (added 2026-12-09)', '2027-01-01 00:00 America/New_York')
  on conflict (email_hash) do update set note = excluded.note, expires_at = excluded.expires_at;
-- complimentary access through May 1, 2027 (Eastern); added by owner Dec 7, 2026; ends on its own
insert into members (email_hash, note, expires_at) values
  ('5d06a7b7b0020c7e86741b981839ce6b4d920b7a6674d67c9d79121f5fd87c7a', 'complimentary through 2027-05-01 (added by owner 2026-12-07)', '2027-05-02 00:00 America/New_York')
  on conflict (email_hash) do update set note = excluded.note, expires_at = excluded.expires_at;
-- complimentary access through Feb 15, 2027 (Eastern); added by owner Dec 11, 2026; ends on its own
insert into members (email_hash, note, expires_at) values
  ('bdfc545002806529a0da23e0b09bad08df97aeb69106197960b0dbe088bfba78', 'complimentary through 2027-02-15 (added by owner 2026-12-11)', '2027-02-16 00:00 America/New_York')
  on conflict (email_hash) do update set note = excluded.note, expires_at = excluded.expires_at;

create or replace function public.is_member() returns boolean
  language sql stable security definer set search_path = public as $$
  select exists (select 1 from members
                 where email_hash = encode(sha256(convert_to(lower(coalesce(auth.jwt() ->> 'email', '')), 'UTF8')), 'hex')
                   and (expires_at is null or expires_at > now()))
$$;
revoke all on function public.is_member() from public;
grant execute on function public.is_member() to anon, authenticated;

-- Plans (Dec 2026): 'news' = NewsTracker, 'zoning' = ZoningTrack dashboard, 'bundle' = both.
-- Founder, complimentary members and 7-day trials get the bundle.
alter table members add column if not exists plan text not null default 'bundle';
alter table members drop constraint if exists members_plan_check;
alter table members add constraint members_plan_check check (plan in ('news', 'zoning', 'bundle'));
create or replace function public.member_plan() returns text
  language sql stable security definer set search_path = public as $$
  select plan from members
   where email_hash = encode(sha256(convert_to(lower(coalesce(auth.jwt() ->> 'email', '')), 'UTF8')), 'hex')
     and (expires_at is null or expires_at > now())
$$;
create or replace function public.has_zoning() returns boolean
  language sql stable security definer set search_path = public as $$ select coalesce(public.member_plan() in ('zoning', 'bundle'), false) $$;
create or replace function public.has_news() returns boolean
  language sql stable security definer set search_path = public as $$ select coalesce(public.member_plan() in ('news', 'bundle'), false) $$;
revoke all on function public.member_plan() from public;
revoke all on function public.has_zoning() from public;
revoke all on function public.has_news() from public;
grant execute on function public.member_plan() to authenticated;
grant execute on function public.has_zoning() to anon, authenticated;
grant execute on function public.has_news() to anon, authenticated;

drop policy if exists members_read_pipeline on pipeline;
-- '(select ...)' makes Postgres check membership once per request instead of once per row (was ~4 s per 1,000 rows)
create policy members_read_pipeline on pipeline for select to authenticated using ((select public.has_zoning()));
drop policy if exists members_read_projects on projects;
create policy members_read_projects on projects for select to authenticated using ((select public.has_zoning()));
drop policy if exists members_read_munis on municipalities;
create policy members_read_munis on municipalities for select to authenticated using ((select public.has_zoning()));

-- Public teaser: latest notable projects, no address / parcel / owner / applicant / documents.
create or replace view public.pipeline_teaser as
  select id, municipality, name, category, stage, first_seen, last_seen, mentions
  from pipeline
  where category not in ('residential minor', 'property maintenance', 'other', 'historic review', 'zoning text or map amendment', 'infrastructure/utility')
    and last_seen <= current_date
  order by last_seen desc nulls last
  limit 15;
create index if not exists pipeline_last_seen_idx on pipeline (last_seen desc nulls last);   -- keeps the teaser and dashboard fast
create index if not exists documents_loaded_at_idx on documents (loaded_at desc);   -- "last updated" without scanning every document
-- Public counts are refreshed here (every rebuild re-runs this file) and read from one small row,
-- so public pages never count through the large tables themselves.
create table if not exists site_stats (id int primary key default 1, projects bigint, municipalities bigint, documents bigint,
                                       active_30d bigint, updated_at timestamptz, refreshed_at timestamptz default now());
alter table site_stats enable row level security;
insert into site_stats (id, projects, municipalities, documents, active_30d, updated_at)
  select 1, (select count(*) from pipeline), (select count(distinct municipality_key) from pipeline),
         (select greatest(reltuples, 0)::bigint from pg_class where oid = 'public.documents'::regclass),
         (select count(*) from pipeline where last_seen >= current_date - 30), (select max(loaded_at) from documents)
  on conflict (id) do update set projects = excluded.projects, municipalities = excluded.municipalities, documents = excluded.documents,
         active_30d = excluded.active_30d, updated_at = excluded.updated_at, refreshed_at = now();
drop view if exists public.pipeline_stats;
create view public.pipeline_stats as
  select projects, municipalities, documents, active_30d, updated_at from site_stats where id = 1;
revoke all on public.pipeline_teaser, public.pipeline_stats from anon, authenticated;
grant select on public.pipeline_teaser, public.pipeline_stats to anon, authenticated;

-- Login gate before launch: the login page only sends a sign-in link to emails on the members list.
create or replace function public.can_login(email text) returns boolean
  language sql stable security definer set search_path = public as $$
  select exists (select 1 from members
                 where email_hash = encode(sha256(convert_to(lower(trim(coalesce(email, ''))), 'UTF8')), 'hex')
                   and (expires_at is null or expires_at > now()))
$$;
revoke all on function public.can_login(text) from public;
grant execute on function public.can_login(text) to anon, authenticated;

-- Saved copy of a source document (members only): the full text we collected, readable even after the town removes the file.
create or replace function public.document_text(doc_id text)
  returns table (id text, title text, municipality text, board text, kind text, meeting_date date, url text, source_page text,
                 pages int, ocr boolean, body text, collected_at timestamptz)
  language sql stable security definer set search_path = public as $$
  select d.id, d.title, d.municipality, d.board, d.kind, d.meeting_date, d.url, d.source_page, d.pages, d.ocr, d.body, d.collected_at
  from documents d where d.id = doc_id and public.has_zoning()
$$;
revoke all on function public.document_text(text) from public;
grant execute on function public.document_text(text) to authenticated;

-- Saved searches and email alerts (members only, each member sees only their own).
create table if not exists saved_searches (
  id bigserial primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  name text not null,
  filters jsonb not null,                 -- {q, county, township, status, group, hide_minor, dep_only}
  alert text not null default 'daily' check (alert in ('daily', 'weekly', 'off')),
  created_at timestamptz default now(),
  last_sent_at timestamptz default now());   -- alerts cover what's new after the search was saved
alter table saved_searches enable row level security;
drop policy if exists own_searches on saved_searches;
create policy own_searches on saved_searches for all to authenticated
  using (user_id = (select auth.uid()) and (select public.has_zoning())) with check (user_id = (select auth.uid()) and (select public.has_zoning()));
grant select, insert, update, delete on saved_searches to authenticated;
grant usage on sequence saved_searches_id_seq to authenticated;

-- Email preferences: weekly digest on by default; the token lets an email's unsubscribe link work without signing in.
create table if not exists email_prefs (
  user_id uuid primary key references auth.users(id) on delete cascade,
  digest boolean not null default true,
  alerts boolean not null default true,
  token uuid not null default gen_random_uuid(),
  updated_at timestamptz default now());
alter table email_prefs enable row level security;
drop policy if exists own_prefs on email_prefs;
create policy own_prefs on email_prefs for all to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
grant select, insert, update on email_prefs to authenticated;

create or replace function public.unsubscribe(t uuid, what text) returns boolean
  language plpgsql security definer set search_path = public as $$
begin
  update email_prefs set digest = case when what in ('digest', 'all') then false else digest end,
                         alerts = case when what in ('alerts', 'all') then false else alerts end,
                         updated_at = now()
   where token = t;
  return found;
end $$;
revoke all on function public.unsubscribe(uuid, text) from public;
grant execute on function public.unsubscribe(uuid, text) to anon, authenticated;

-- Bookkeeping for alerts and the digest (server only: no policies, so the site can't read these).
create table if not exists project_found (id text primary key, found_at timestamptz not null default now());
alter table project_found enable row level security;
create table if not exists alert_sent (
  search_id bigint references saved_searches(id) on delete cascade, pipeline_id text, sent_at timestamptz default now(),
  primary key (search_id, pipeline_id));
alter table alert_sent enable row level security;

-- Free trial: anyone can sign up and gets full access for 7 days, once per email.
-- (Replaces the earlier one-county free account.)
drop view if exists public.pipeline_free;
drop view if exists public.county_counts;
drop function if exists public.set_free_county(text);
drop function if exists public.free_county();
drop table if exists free_users;

create table if not exists trials (email_hash text primary key, started_at timestamptz default now());
alter table trials enable row level security;   -- server only

-- Called by the dashboard after sign-in. Starts the trial the first time; afterwards reports where things stand.
create or replace function public.start_trial() returns json
  language plpgsql security definer set search_path = public as $$
declare h text; m members;
begin
  if auth.uid() is null then return json_build_object('status', 'signed_out'); end if;
  select encode(sha256(convert_to(lower(email), 'UTF8')), 'hex') into h from auth.users where id = auth.uid();
  if h is null then return json_build_object('status', 'signed_out'); end if;
  select * into m from members where email_hash = h;
  if found and (m.expires_at is null or m.expires_at > now()) then
    return json_build_object('status', case when m.note = 'trial' then 'trial' else 'member' end, 'ends', m.expires_at, 'plan', m.plan);
  end if;
  if found or exists (select 1 from trials where email_hash = h) then
    return json_build_object('status', 'ended', 'ends', m.expires_at);
  end if;
  insert into trials (email_hash) values (h);
  insert into members (email_hash, note, expires_at) values (h, 'trial', now() + interval '7 days');
  return json_build_object('status', 'trial', 'ends', now() + interval '7 days', 'new', true);
end $$;
revoke all on function public.start_trial() from public;
grant execute on function public.start_trial() to authenticated;


-- NewsTracker (paid since Dec 2026): stories live here, readable only with the news plan.
create table if not exists news_articles (
  id text primary key, published_ts double precision, data jsonb not null, updated_at timestamptz default now());
create index if not exists news_articles_published_idx on news_articles (published_ts desc nulls last);
create table if not exists news_meta (key text primary key, value jsonb, updated_at timestamptz default now());
alter table news_articles enable row level security;
alter table news_meta enable row level security;
drop policy if exists news_read on news_articles;
create policy news_read on news_articles for select to authenticated using ((select public.has_news()));
drop policy if exists news_meta_read on news_meta;
create policy news_meta_read on news_meta for select to authenticated using ((select public.has_news()));
grant select on news_articles, news_meta to authenticated;

-- What the public sees: the 10 newest headlines (title, outlet, date, link), nothing else.
-- (only stories the AI found a specific project in, so the teaser is real development news)
create or replace view public.news_teaser as
  select a.data ->> 'title' as title, a.data ->> 'link' as link, coalesce(a.data ->> 'outlet', a.data ->> 'source') as outlet,
         a.published_ts
    from news_articles a join news_reads r on r.article_id = a.id
   where a.published_ts is not null and r.n > 0
   order by a.published_ts desc limit 10;
revoke all on public.news_teaser from anon, authenticated;
grant select on public.news_teaser to anon, authenticated;

-- Exact pins for stories tied to a tracked project with a matched address (news plan only).
drop function if exists public.news_pins();
create function public.news_pins() returns table (article_id text, lat double precision, lon double precision,
                                                 project_id text, project_name text, project_status text, last_seen text)
  language sql stable security definer set search_path = public as $$
  -- One pin per story: the story's main project = the linked project whose name shares the most words with the
  -- headline (a story can mention a second project in passing). Chosen before looking at pins, so a story whose main
  -- project has no exact location never borrows a side project's pin.
  select x.aid, x.lat, x.lon, x.pid, x.name, x.status, x.last_seen from (
    select distinct on (substr(t ->> 'document_id', 6)) substr(t ->> 'document_id', 6) as aid, p.lat::double precision as lat,
           p.lon::double precision as lon, p.id::text as pid, p.name, p.status, p.last_seen::text as last_seen
      from pipeline p cross join jsonb_array_elements(p.timeline) t
      left join news_articles a on a.id = substr(t ->> 'document_id', 6)
     where (select public.has_news()) and t ->> 'document_id' like 'news:%'
     order by substr(t ->> 'document_id', 6),
              (select count(*) from regexp_split_to_table(lower(p.name), '[^a-z0-9]+') w
                where length(w) > 3 and position(w in lower(coalesce(a.data ->> 'title', ''))) > 0) desc,
              p.mentions desc) x
   where x.lat is not null
$$;
revoke all on function public.news_pins() from public;
grant execute on function public.news_pins() to authenticated;

-- Plan sheets (tools/plan_sheets.py): preview images of the drawing pages in collected PDFs. Members with ZoningTrack
-- access can list them and view the images (private 'plans' storage bucket); the public cannot.
create table if not exists plan_sheets (document_id text not null, page int not null, w real, h real, path text not null,
  created_at timestamptz default now(), primary key (document_id, page));
alter table plan_sheets enable row level security;
alter table plan_sheets add column if not exists score real default 0;
alter table plan_sheets add column if not exists label text;
drop policy if exists members_read_plan_sheets on plan_sheets;
create policy members_read_plan_sheets on plan_sheets for select to authenticated using ((select public.has_zoning()));
drop policy if exists members_read_plans on storage.objects;
create policy members_read_plans on storage.objects for select to authenticated
  using (bucket_id = 'plans' and (select public.has_zoning()));

create table if not exists plan_links (project_id text not null, document_id text not null, page int not null,
  path text not null, score real, label text, how text, primary key (project_id, document_id, page));
alter table plan_links enable row level security;
drop policy if exists members_read_plan_links on plan_links;
create policy members_read_plan_links on plan_links for select to authenticated using ((select public.has_zoning()));

-- Watchlist (Dec 2026): starred projects with private notes, and watched areas (a drawn shape or a circle around a pin).
-- Each member sees and changes only their own. The public key sees none of it.
create table if not exists watch_stars (
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  pipeline_id text not null,
  name text, municipality text,               -- what the project was called when starred, shown if its record later changes
  note text check (char_length(note) <= 4000),
  created_at timestamptz default now(),
  primary key (user_id, pipeline_id));
alter table watch_stars enable row level security;
drop policy if exists own_stars on watch_stars;
create policy own_stars on watch_stars for all to authenticated
  using (user_id = (select auth.uid()) and (select public.has_zoning())) with check (user_id = (select auth.uid()) and (select public.has_zoning()));
grant select, insert, update, delete on watch_stars to authenticated;

create table if not exists watch_areas (
  id bigserial primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 120),
  shape jsonb not null,                       -- {"type":"polygon","points":[[lat,lon],...]} or {"type":"circle","center":[lat,lon],"miles":1}
  alert boolean not null default true,
  created_at timestamptz default now());
alter table watch_areas enable row level security;
drop policy if exists own_areas on watch_areas;
create policy own_areas on watch_areas for all to authenticated
  using (user_id = (select auth.uid()) and (select public.has_zoning())) with check (user_id = (select auth.uid()) and (select public.has_zoning()));
grant select, insert, update, delete on watch_areas to authenticated;
grant usage on sequence watch_areas_id_seq to authenticated;

-- What changed on starred projects (tools/watch.py, nightly): a new hearing date, a decision, new plans, a new meeting, news.
-- A member can read the changes only for projects they starred.
create table if not exists watch_events (
  id bigserial primary key, pipeline_id text not null, kind text not null, detail text, on_date date,
  created_at timestamptz default now());
create index if not exists watch_events_pid on watch_events (pipeline_id, created_at desc);
alter table watch_events enable row level security;
drop policy if exists starred_events on watch_events;
create policy starred_events on watch_events for select to authenticated
  using ((select public.has_zoning()) and exists (select 1 from watch_stars s where s.user_id = (select auth.uid()) and s.pipeline_id = watch_events.pipeline_id));
grant select on watch_events to authenticated;

-- Server bookkeeping for the watchlist (no policies: the site can't read these).
create table if not exists watch_state (pipeline_id text primary key, stage text, status text, mentions int, next_date date,
  plan_sheets int, news int, updated_at timestamptz default now());
alter table watch_state enable row level security;
create table if not exists watch_sent (user_id uuid not null references auth.users(id) on delete cascade, ref text not null,
  item text not null, sent_at timestamptz default now(), primary key (user_id, ref, item));   -- ref 'star' (item = event id) or 'area:<id>' (item = project id)
alter table watch_sent enable row level security;

-- Watchlist email settings, on the member's own preferences row.
alter table email_prefs add column if not exists watch_freq text not null default 'daily';
alter table email_prefs drop constraint if exists email_prefs_watch_freq;
alter table email_prefs add constraint email_prefs_watch_freq check (watch_freq in ('daily', 'weekly', 'off'));
alter table email_prefs add column if not exists watch_kinds text[] not null default '{date,decision,plans}';
alter table email_prefs add column if not exists watch_seen_at timestamptz;

-- The members' project list as one private file (tools/list_snapshot.py), so the dashboard loads in one download.
-- Same rule as the pipeline table: only signed-in members with ZoningTrack access can read it.
drop policy if exists members_read_list on storage.objects;
create policy members_read_list on storage.objects for select to authenticated
  using (bucket_id = 'members' and (select public.has_zoning()));

-- Market Pulse from ZoningTrack's own projects (Dec 2026): development projects proposed per month, by type, for the
-- last 12 months. Statewide totals are public (homepage); county totals are members-only (dashboard county filter).
-- Leaves out ordinance amendments, small home projects, property maintenance and historic reviews.
-- Square feet and housing units count only where the filing listed them (sqft_n / units_n say how many did).
create or replace function public.pulse_group(cat text) returns text language sql immutable as $$
  select case
    when cat = 'industrial/warehouse' then 'Industrial & warehouse'
    when cat in ('retail', 'restaurant', 'entertainment/restaurant', 'commercial', 'hotel/hospitality', 'commercial recreation') then 'Retail, restaurant & hotel'
    when cat in ('residential subdivision', 'multifamily', 'residential') then 'Housing'
    when cat = 'mixed-use' then 'Mixed use'
    when cat in ('office', 'medical') then 'Office & medical'
    when cat in ('institutional', 'infrastructure/utility', 'agricultural', 'recreational', 'redevelopment property', 'other', 'military/infrastructure') then 'Other development'
  end $$;

drop view if exists project_pulse_state, project_pulse_county, pulse_projects;
-- Precomputed after every data update (tools/list_snapshot.py refreshes it), so pages read a small table.
-- A large project (500,000+ sq ft) listed more than once in the same county counts once.
create materialized view if not exists pulse_mv as
  with p as (
    select date_trunc('month', first_seen)::date as month, county, public.pulse_group(category) as grp,
      case when square_feet between 1 and 5000000 and public.pulse_group(category) <> 'Housing' then square_feet end as sqft,
      (regexp_match(size, '(\d[\d,]*)\s*(?:[a-z-]+\s+){0,2}units?\M', 'i'))[1] as units_txt
    from pipeline
    where first_seen >= (date_trunc('month', current_date) - interval '11 months')::date and first_seen <= current_date
      and public.pulse_group(category) is not null),
  q as (
    select month, county, grp,
      case when sqft >= 500000 and row_number() over (partition by county, sqft order by month) > 1 then null else sqft end as sqft,
      case when grp in ('Housing', 'Mixed use') and units_txt is not null
           then least(nullif(replace(units_txt, ',', ''), '')::numeric, 2000) end as units
    from p)
  select month, county, grp, count(*)::int as projects, sum(sqft) as sqft, count(sqft)::int as sqft_n,
         sum(units) as units, count(units)::int as units_n
  from q group by 1, 2, 3;
revoke all on pulse_mv from anon, authenticated;

create or replace view project_pulse_state as
  select month, grp, sum(projects)::int as projects, sum(sqft) as sqft, sum(sqft_n)::int as sqft_n, sum(units) as units, sum(units_n)::int as units_n
  from pulse_mv group by 1, 2;
grant select on project_pulse_state to anon, authenticated;

create or replace view project_pulse_county as
  select month, county, grp, projects, sqft, sqft_n, units, units_n,
         string_to_array(county, '/') as counties   -- Bethlehem is "Northampton/Lehigh": it counts for either county, once
  from pulse_mv where (select public.has_zoning());
revoke all on project_pulse_county from anon;
grant select on project_pulse_county to authenticated;

-- Who's behind it (tools/parties.py): companies and firms named in each project's own township documents.
-- Members with ZoningTrack read it; nobody else (anon sees nothing).
create table if not exists project_parties (pipeline_id text primary key, data jsonb, related jsonb default '[]',
  checked_at timestamptz default now(), docs_hash text, version int, model text, in_tok int, out_tok int);
alter table project_parties enable row level security;
drop policy if exists members_read_parties on project_parties;
create policy members_read_parties on project_parties for select to authenticated using ((select public.has_zoning()));
revoke all on project_parties from anon;
grant select on project_parties to authenticated;

-- Project ledger: the owner's private permanent record (tools/ledger.py). No policies: not readable by members or the public.
create table if not exists project_ledger (
  id bigserial primary key, project_key text not null, pipeline_id text, municipality text, county text,
  name text, address text, parcel text, plan_numbers text[], category text, stage text, status text,
  owner text, applicant text, applicant_engineer text, township_engineer text, attorney text,
  first_seen date, last_seen date, source_url text, fingerprint text not null, recorded_at timestamptz default now());
alter table project_ledger enable row level security;
revoke all on project_ledger from anon, authenticated;

-- Manage account page: the signed-in member's own plan, status and end date (nothing else from the row).
create or replace function public.my_account() returns json
  language sql stable security definer set search_path = public as $$
  select json_build_object('plan', m.plan, 'ends', m.expires_at, 'active', (m.expires_at is null or m.expires_at > now()),
    'kind', case when m.note = 'trial' then 'trial' when m.note ilike 'stripe%' then 'paid' else 'complimentary' end)
  from members m
  where m.email_hash = encode(sha256(convert_to(lower(coalesce(auth.jwt() ->> 'email', '')), 'UTF8')), 'hex')
$$;
revoke all on function public.my_account() from public;
grant execute on function public.my_account() to authenticated;

-- One login per person (tools/sessions.py): private sign-in notes for the 2-device limit and the owner's weekly report.
create table if not exists session_seen (user_id uuid not null, day date not null, net text not null, device text not null,
  primary key (user_id, day, net, device));
create table if not exists session_limit (id bigserial primary key, user_id uuid not null, at timestamptz default now(), removed int);
alter table session_seen enable row level security;
alter table session_limit enable row level security;
revoke all on session_seen, session_limit from anon, authenticated;


-- Give feedback (feedback.html): signed-in members send a message; it is emailed to hello@zoningtrack.com (tools/feedback.py).
-- Members can add feedback but never read it back; no one else can see it. At most 10 messages per member per day.
create table if not exists feedback (
  id bigserial primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  page text check (char_length(page) <= 300),
  message text not null check (char_length(message) between 1 and 4000),
  created_at timestamptz default now(),
  sent_at timestamptz);
alter table feedback enable row level security;
revoke all on feedback from anon, authenticated;
grant insert (page, message) on feedback to authenticated;
grant usage on sequence feedback_id_seq to authenticated;
create or replace function public.feedback_today() returns int
  language sql stable security definer set search_path = public as $$
  select count(*)::int from feedback where user_id = auth.uid() and created_at > now() - interval '1 day'
$$;
revoke all on function public.feedback_today() from public;
grant execute on function public.feedback_today() to authenticated;
drop policy if exists send_feedback on feedback;
create policy send_feedback on feedback for insert to authenticated
  with check (user_id = (select auth.uid()) and (select public.is_member()) and (select public.feedback_today()) < 10);
