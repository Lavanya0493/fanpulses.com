#!/usr/bin/env python3
"""Builds the FanPulses tipping competition pages and the database setup SQL.
Run from the repo root: python3 tools/tipping_build.py <admin-key>
The SQL is written OUTSIDE the repo (it holds the admin key hash) to ../fanpulses-tipping-setup.sql."""
import hashlib, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = open(os.path.join(ROOT, "about", "index.html"), encoding="utf-8").read()
UPDATED = "10 December 2026"

def page(path, title, desc, main, noindex=False, scripts=""):
    h = TEMPLATE
    h = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", h, flags=re.S)
    h = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + html.escape(desc), h)
    h = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + html.escape(title), h)
    h = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + html.escape(desc), h)
    h = h.replace('https://fanpulses.com/about/', 'https://fanpulses.com' + path)
    if noindex:
        h = h.replace('<meta name="twitter:card"', '<meta name="robots" content="noindex">\n<meta name="twitter:card"')
    h = re.sub(r"<main>.*?</main>", "<main>\n" + main + "\n</main>", h, flags=re.S)
    h = h.replace('<a href="/previews/">Previews</a></nav>', '<a href="/previews/">Previews</a><a href="/tipping/">Tipping comp</a></nav>')
    h = h.replace("</body>", scripts + "\n</body>")
    out = os.path.join(ROOT, path.strip("/"), "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(h)

LIBS = ('<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>\n'
        '<script src="/assets/tipping-config.js"></script>\n<script src="/assets/tipping.js"></script>')

TIPPING = f"""
<section class="hero" style="padding-bottom:.5rem">
<p class="eyebrow">Free to play · 18+</p>
<h1 class="hero-big">FanPulses<br><span class="red">Tipping Comp</span></h1>
<p class="hero-desc">Pick the winner of every BBL|16 match and Australia's Tests. One point for each correct tip. Climb the leaderboard and prove you know your cricket. Free to enter, no betting, no money.</p>
</section>
<div id="tp-app"><p class="legend">Loading the competition…</p></div>
<section class="card prose">
<h2>How it works</h2>
<ul class="facts">
<li><strong>Join free</strong> with a nickname. Add your email only if you'd like us to contact you if you win.</li>
<li><strong>Tip before the first ball.</strong> Tips lock when each match starts. You can change a tip any time before then.</li>
<li><strong>1 point per correct tip.</strong> For Tests you can also tip a draw. Abandoned matches score nothing for anyone.</li>
<li>Read the full <a href="/tipping/rules/">competition rules</a>.</li>
</ul>
<p class="small-print">This is a free game of skill for entertainment. It is not gambling and nobody can pay to enter. If betting is causing you problems, see our <a href="/responsible-gambling/">responsible gambling</a> page.</p>
</section>
"""

RULES = f"""
<h1 class="page-title">Tipping comp rules</h1>
<p class="updated">Last updated: {UPDATED}</p>
<section class="card prose">
<h2>1. Who runs it</h2>
<p>The FanPulses Tipping Comp (the "Competition") is run by FanPulses (fanpulses.com) (the "Promoter"). Contact us through our <a href="/contact/">contact page</a>.</p>
<h2>2. Free to enter</h2>
<p>Entry is free. No purchase is necessary and you can't pay to enter, get extra entries or improve your chances. The Competition is not a gambling or betting service.</p>
<h2>3. Who can enter</h2>
<p>Entry is open to people aged 18 or over who live in Australia. One entry per person. Entries made with false details, several accounts or automated tools may be removed.</p>
<h2>4. Competition period</h2>
<p>The Competition covers the matches shown on the Competition page during the 2026–27 Australian summer: BBL|16 (12 December 2026 to 26 January 2027), the Australia v New Zealand Test series and any other matches we add. It ends after the last listed match has a result.</p>
<h2>5. How to tip</h2>
<p>Choose the team you think will win each match, or a draw for Test matches. Tips lock at the scheduled start time of each match. If a start time changes, the lock time follows the actual start time where we can update it in time.</p>
<h2>6. Scoring</h2>
<p>Each correct tip earns 1 point. Incorrect tips, missed tips and matches that are abandoned or have no result score 0. Results are taken from the official result published by the governing body (for example, Cricket Australia).</p>
<h2>7. Winner and ties</h2>
<p>The entrant with the most points when the Competition ends wins. If entrants are tied on points, the tied entrant with the most correct tips across the final 10 matches wins. If they are still tied, they share the prize equally.</p>
<h2>8. Prize</h2>
<p id="tp-prize">For the 2026–27 season the Competition is for bragging rights only, and no prize is offered. If we add a prize, we will update these rules and tell all entrants before it applies. Any prize will be free to win, and the total prize value will stay under $3,000.</p>
<h2>9. Your details</h2>
<p>We collect your nickname and, if you choose, your email address. Nicknames appear on the public leaderboard. Emails are never shown publicly and are used only to run the Competition and contact winners. See our <a href="/privacy/">privacy policy</a>.</p>
<h2>10. Nicknames</h2>
<p>Nicknames must not be offensive, impersonate someone else or advertise anything. We may change or remove nicknames that break this rule.</p>
<h2>11. Changes and cancellation</h2>
<p>If something outside our control stops the Competition running fairly (for example, a technical failure or fixture changes), we may change, pause or cancel it, subject to any written directions from a regulator. We'll explain any change on the Competition page.</p>
<h2>12. Responsible play</h2>
<p>The Competition is for fun. If betting is causing you harm, free and confidential help is available from Gambling Help Online on 1800 858 858.</p>
</section>
"""

ADMIN = """
<h1 class="page-title">Tipping comp: results</h1>
<div id="tp-admin"><p class="legend">Loading…</p></div>
"""

def team_rows(path, comp, allow_draw):
    src = open(os.path.join(ROOT, path, "index.html"), encoding="utf-8").read()
    rows = re.findall(r"<tr>(.*?)</tr>", src, flags=re.S)
    out = []
    for r in rows:
        m = re.search(r'data-utc="([^"]+)"', r)
        if not m:
            continue
        cells = [re.sub(r"<[^>]+>", " ", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
        strongs = re.findall(r"<strong>(.*?)</strong>", r)
        if comp == "BBL|16":
            home, away = strongs[0], strongs[1]
            venue = cells[2]
            title = f"{home} v {away}"
        else:
            if "new-zealand" in path:
                home, away, label = "Australia", "New Zealand", cells[0]
            else:
                home, away, label = "India", "Australia", cells[0]
            venue = cells[2]
            title = f"{home} v {away}, {label}"
        mid = re.sub(r"[^a-z0-9]+", "-", f"{comp}-{m.group(1)[:10]}-{home}-{away}".lower()).strip("-")
        out.append(dict(id=mid, comp=comp, title=title, home=home, away=away, allow_draw=allow_draw, starts_at=m.group(1), venue=re.sub(r"\s+", " ", venue)))
    return out

def sql_str(s):
    return "'" + str(s).replace("'", "''") + "'"

def build_sql(matches, admin_key):
    vals = ",\n".join(
        f"({sql_str(m['id'])},{sql_str(m['comp'])},{sql_str(m['title'])},{sql_str(m['home'])},{sql_str(m['away'])},{'true' if m['allow_draw'] else 'false'},{sql_str(m['starts_at'])},{sql_str(m['venue'])})"
        for m in matches)
    return f"""-- FanPulses Tipping Comp: database setup. Paste all of this into Supabase > SQL Editor and press Run.
create extension if not exists pgcrypto with schema extensions;
create schema if not exists private;

create table if not exists public.matches (
  id text primary key,
  comp text not null,
  title text not null,
  home text not null,
  away text not null,
  allow_draw boolean not null default false,
  starts_at timestamptz not null,
  venue text,
  result text check (result in ('home','away','draw','void')),
  created_at timestamptz not null default now()
);

create table if not exists public.entrants (
  user_id uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  nickname text not null check (char_length(nickname) between 3 and 20 and nickname ~ '^[A-Za-z0-9 _.-]+$'),
  email text check (email is null or email ~* '^[^@[:space:]]+@[^@[:space:]]+[.][^@[:space:]]+$'),
  is_adult boolean not null check (is_adult),
  agreed_terms boolean not null check (agreed_terms),
  created_at timestamptz not null default now()
);
create unique index if not exists entrants_nickname_lower on public.entrants (lower(nickname));

create table if not exists public.picks (
  user_id uuid not null default auth.uid() references public.entrants(user_id) on delete cascade,
  match_id text not null references public.matches(id) on delete cascade,
  pick text not null check (pick in ('home','away','draw')),
  updated_at timestamptz not null default now(),
  primary key (user_id, match_id)
);

create table if not exists private.settings (key text primary key, value text not null);
insert into private.settings(key, value) values ('admin_hash', extensions.crypt({sql_str(admin_key)}, extensions.gen_salt('bf')))
  on conflict (key) do update set value = excluded.value;

alter table public.matches enable row level security;
alter table public.entrants enable row level security;
alter table public.picks enable row level security;

drop policy if exists "matches are public" on public.matches;
create policy "matches are public" on public.matches for select to anon, authenticated using (true);

drop policy if exists "read own entry" on public.entrants;
drop policy if exists "create own entry" on public.entrants;
drop policy if exists "update own entry" on public.entrants;
create policy "read own entry" on public.entrants for select to authenticated using (user_id = auth.uid());
create policy "create own entry" on public.entrants for insert to authenticated with check (user_id = auth.uid());
create policy "update own entry" on public.entrants for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());

drop policy if exists "read own picks" on public.picks;
drop policy if exists "tip before start" on public.picks;
drop policy if exists "change tip before start" on public.picks;
drop policy if exists "remove tip before start" on public.picks;
create policy "read own picks" on public.picks for select to authenticated using (user_id = auth.uid());
create policy "tip before start" on public.picks for insert to authenticated with check (
  user_id = auth.uid() and exists (select 1 from public.matches m where m.id = match_id and m.starts_at > now() and m.result is null and (pick <> 'draw' or m.allow_draw)));
create policy "change tip before start" on public.picks for update to authenticated
  using (user_id = auth.uid() and exists (select 1 from public.matches m where m.id = match_id and m.starts_at > now()))
  with check (user_id = auth.uid() and exists (select 1 from public.matches m where m.id = match_id and m.starts_at > now() and m.result is null and (pick <> 'draw' or m.allow_draw)));
create policy "remove tip before start" on public.picks for delete to authenticated
  using (user_id = auth.uid() and exists (select 1 from public.matches m where m.id = match_id and m.starts_at > now()));

-- Public leaderboard: nicknames and points only, never emails.
create or replace function public.leaderboard()
returns table (nickname text, points int, decided int, rnk bigint)
language sql stable security definer set search_path = public as $$
  select s.nickname, s.points, s.decided, rank() over (order by s.points desc) as rnk
  from (
    select e.nickname,
           count(*) filter (where m.result is not null and m.result = p.pick)::int as points,
           count(*) filter (where m.result in ('home','away','draw'))::int as decided
    from public.entrants e
    left join public.picks p on p.user_id = e.user_id
    left join public.matches m on m.id = p.match_id
    group by e.user_id, e.nickname
  ) s
  order by s.points desc, s.nickname
  limit 100;
$$;

-- How many people tipped each side (shown only after a match starts).
create or replace function public.pick_counts()
returns table (match_id text, home int, away int, draw int)
language sql stable security definer set search_path = public as $$
  select p.match_id,
         count(*) filter (where p.pick = 'home')::int,
         count(*) filter (where p.pick = 'away')::int,
         count(*) filter (where p.pick = 'draw')::int
  from public.picks p join public.matches m on m.id = p.match_id
  where m.starts_at <= now()
  group by p.match_id;
$$;

create or replace function public.crowd_counts()
returns table (match_id text, home int, away int, draw int)
language sql stable security definer set search_path = public as $$
  select p.match_id,
         count(*) filter (where p.pick = 'home')::int,
         count(*) filter (where p.pick = 'away')::int,
         count(*) filter (where p.pick = 'draw')::int
  from public.picks p group by p.match_id;
$$;
grant execute on function public.crowd_counts() to anon, authenticated;

create or replace function private.check_admin(p_key text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not exists (select 1 from private.settings s where s.key = 'admin_hash' and s.value = extensions.crypt(p_key, s.value)) then
    perform pg_sleep(1);
    raise exception 'Wrong admin key';
  end if;
end $$;

create or replace function public.admin_set_result(p_key text, p_match text, p_result text) returns void
language plpgsql security definer set search_path = public as $$
begin
  perform private.check_admin(p_key);
  if p_result not in ('home','away','draw','void','clear') then raise exception 'Bad result'; end if;
  update public.matches set result = nullif(p_result, 'clear') where id = p_match;
end $$;

create or replace function public.admin_save_match(p_key text, p_id text, p_comp text, p_title text, p_home text, p_away text, p_allow_draw boolean, p_starts_at timestamptz, p_venue text) returns void
language plpgsql security definer set search_path = public as $$
begin
  perform private.check_admin(p_key);
  insert into public.matches(id, comp, title, home, away, allow_draw, starts_at, venue)
  values (p_id, p_comp, p_title, p_home, p_away, p_allow_draw, p_starts_at, p_venue)
  on conflict (id) do update set comp = excluded.comp, title = excluded.title, home = excluded.home, away = excluded.away,
    allow_draw = excluded.allow_draw, starts_at = excluded.starts_at, venue = excluded.venue;
end $$;

create or replace function public.admin_entrants(p_key text) returns table (nickname text, email text, joined timestamptz)
language plpgsql security definer set search_path = public as $$
begin
  perform private.check_admin(p_key);
  return query select e.nickname, e.email, e.created_at from public.entrants e order by e.created_at;
end $$;

revoke all on function public.leaderboard(), public.pick_counts() from public;
grant execute on function public.leaderboard(), public.pick_counts() to anon, authenticated;
revoke all on function public.admin_set_result(text,text,text), public.admin_save_match(text,text,text,text,text,text,boolean,timestamptz,text), public.admin_entrants(text) from public;
grant execute on function public.admin_set_result(text,text,text), public.admin_save_match(text,text,text,text,text,text,boolean,timestamptz,text), public.admin_entrants(text) to anon, authenticated;
revoke all on schema private from anon, authenticated;
grant usage on schema public to anon, authenticated;
grant select on public.matches to anon, authenticated;
grant select, insert, update on public.entrants to authenticated;
grant select, insert, update, delete on public.picks to authenticated;

insert into public.matches (id, comp, title, home, away, allow_draw, starts_at, venue) values
{vals}
on conflict (id) do update set title = excluded.title, starts_at = excluded.starts_at, venue = excluded.venue;

select 'Done: ' || count(*) || ' matches loaded' as status from public.matches;
"""

def main():
    key = sys.argv[1] if len(sys.argv) > 1 else None
    page("/tipping/", "FanPulses Tipping Comp: free BBL|16 and Test tipping", "Free cricket tipping competition for BBL|16 and Australia's Tests. Tip every match, score a point for each correct tip and climb the leaderboard.", TIPPING, scripts=LIBS)
    page("/tipping/rules/", "Tipping comp rules | FanPulses", "Rules for the free FanPulses Tipping Comp: who can enter, scoring, ties and prizes.", RULES)
    page("/tipping/admin/", "Tipping results | FanPulses", "Results entry.", ADMIN, noindex=True, scripts=LIBS)
    matches = team_rows("bbl16", "BBL|16", False) + team_rows("australia-v-new-zealand-tests", "Aus v NZ Tests", True) + team_rows("india-v-australia-2027", "India v Aus", True)
    print(len(matches), "matches")
    if key:
        out = os.path.join(os.path.dirname(ROOT), "fanpulses-tipping-setup.sql")
        open(out, "w").write(build_sql(matches, key))
        print("SQL written to", out)

if __name__ == "__main__":
    main()
