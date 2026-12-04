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
-- complimentary access through Dec 31, 2026 (Eastern); ends on its own
insert into members (email_hash, note, expires_at) values
  ('8cee59bb01179abc8441dffb72d7dcd8e17730bb0ee83129343cab693eab0cc3', 'complimentary through 2026-12-31 (added by owner 2026-11-19)', '2027-01-01 00:00 America/New_York')
  on conflict (email_hash) do update set note = excluded.note, expires_at = excluded.expires_at;

create or replace function public.is_member() returns boolean
  language sql stable security definer set search_path = public as $$
  select exists (select 1 from members
                 where email_hash = encode(sha256(convert_to(lower(coalesce(auth.jwt() ->> 'email', '')), 'UTF8')), 'hex')
                   and (expires_at is null or expires_at > now()))
$$;
revoke all on function public.is_member() from public;
grant execute on function public.is_member() to anon, authenticated;

drop policy if exists members_read_pipeline on pipeline;
create policy members_read_pipeline on pipeline for select to authenticated using (public.is_member());
drop policy if exists members_read_projects on projects;
create policy members_read_projects on projects for select to authenticated using (public.is_member());
drop policy if exists members_read_munis on municipalities;
create policy members_read_munis on municipalities for select to authenticated using (public.is_member());

-- Public teaser: latest notable projects, no address / parcel / owner / applicant / documents.
create or replace view public.pipeline_teaser as
  select id, municipality, name, category, stage, first_seen, last_seen, mentions
  from pipeline
  where category not in ('residential minor', 'property maintenance', 'other', 'historic review', 'zoning text or map amendment', 'infrastructure/utility')
    and last_seen <= current_date + 60
  order by last_seen desc nulls last
  limit 15;
create or replace view public.pipeline_stats as
  select (select count(*) from pipeline) as projects,
         (select count(distinct municipality_key) from pipeline) as municipalities,
         (select count(*) from documents) as documents,
         (select count(*) from pipeline where last_seen >= current_date - 30) as active_30d,
         (select max(loaded_at) from documents) as updated_at;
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
  from documents d where d.id = doc_id and public.is_member()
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
  using (user_id = auth.uid() and public.is_member()) with check (user_id = auth.uid() and public.is_member());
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
  using (user_id = auth.uid()) with check (user_id = auth.uid());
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

-- Free accounts: anyone can sign up and pick one home county. They see that county's projects in full
-- (no map coordinates, no saved copies, no alerts or CSV); paying members see everything.
create table if not exists free_users (
  user_id uuid primary key references auth.users(id) on delete cascade,
  county text not null,
  created_at timestamptz default now(),
  county_changed_at timestamptz default now());
alter table free_users enable row level security;
drop policy if exists own_free on free_users;
create policy own_free on free_users for select to authenticated using (user_id = auth.uid());
grant select on free_users to authenticated;

create or replace function public.free_county() returns text
  language sql stable security definer set search_path = public as $$
  select county from free_users where user_id = auth.uid()
$$;
revoke all on function public.free_county() from public;
grant execute on function public.free_county() to authenticated;

-- Pick (or, once every 30 days, change) the home county.
create or replace function public.set_free_county(c text) returns text
  language plpgsql security definer set search_path = public as $$
declare cur free_users;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from pipeline where county = c) then raise exception 'unknown county'; end if;
  select * into cur from free_users where user_id = auth.uid();
  if not found then
    insert into free_users (user_id, county) values (auth.uid(), c);
  elsif cur.county <> c then
    if cur.county_changed_at > now() - interval '30 days' then
      raise exception 'home county can be changed once every 30 days';
    end if;
    update free_users set county = c, county_changed_at = now() where user_id = auth.uid();
  end if;
  return c;
end $$;
revoke all on function public.set_free_county(text) from public;
grant execute on function public.set_free_county(text) to authenticated;

-- What a free account reads: its own county only, without map coordinates.
create or replace view public.pipeline_free as
  select id, municipality_key, municipality, county, name, address, parcel, plan_numbers, owner, applicant, zoning, use, size,
         acres, square_feet, category, stage, outcome, request, boards, first_seen, last_seen, mentions, news, news_first, status, timeline
    from pipeline where county = public.free_county();
revoke all on public.pipeline_free from anon, authenticated;
grant select on public.pipeline_free to authenticated;

-- Counties to choose from at sign-up (public: just names and counts).
create or replace view public.county_counts as
  select county, count(*) as projects from pipeline where county is not null group by county;
revoke all on public.county_counts from anon, authenticated;
grant select on public.county_counts to anon, authenticated;
