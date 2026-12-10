#!/usr/bin/env python3
"""Builds one 'prediction & preview' page per match at /predictions/<slug>/.
Edit MATCHES below (facts must be checked against official sources), then run:
  python3 tools/predictions.py
Pages show our lean in words with a confidence level (never made-up percentages)
and a live 'FanPulses tipsters' bar from the tipping comp."""
import html, json, os, re
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = open(os.path.join(ROOT, "about", "index.html"), encoding="utf-8").read()
UPDATED = "10 December 2026"
UPDATED_ISO = "2026-12-10"

# Facts checked 10 Dec 2026 against cricket.com.au, ESPNcricinfo and club announcements.
# BBL|15: Scorchers beat Sixers in the final; Hurricanes and Stars were the other finalists.
MATCHES = [
 dict(utc="2026-12-12T09:10:00Z", home="Melbourne Renegades", away="Perth Scorchers", label="BBL|16, Match 1", venue="MA Chidambaram Stadium (Chepauk), Chennai, India",
      know=["Perth Scorchers are the defending champions. They beat the Sydney Sixers in the BBL|15 final for a record sixth title.",
            "The Renegades missed the BBL|15 finals. For BBL|16 they have signed England's Jonny Bairstow and New Zealand all-rounder Michael Bracewell.",
            "The Scorchers have lost Finn Allen to the Melbourne Stars, so their top order will look different.",
            "This is the first BBL match played outside Australia. Chennai is neutral ground, and Chepauk has a long history of helping spin bowlers."],
      unknown="Final XIs, the toss, and how a Chepauk pitch plays for a December T20 night game.",
      lean="away", confidence="Medium",
      why="The Scorchers' winning habit and depth make them the side to beat, but the Renegades' new overseas signings and a spin-friendly ground make this closer than the ladder suggests."),
 dict(utc="2026-12-15T08:15:00Z", home="Brisbane Heat", away="Sydney Sixers", label="BBL|16", venue="The Gabba, Brisbane",
      know=["The Sixers reached the BBL|15 final, losing to the Scorchers. The Heat missed the finals.",
            "The Sixers have signed New Zealand opener Tim Seifert for BBL|16.",
            "It's the first BBL|16 game played in Australia."],
      unknown="Final XIs and whether international call-ups affect either side.",
      lean="away", confidence="Low",
      why="Last season's results point to the Sixers, but playing at the Gabba gives the Heat a real home edge. It's close to a coin toss."),
 dict(utc="2026-12-16T08:15:00Z", home="Sydney Thunder", away="Adelaide Strikers", label="BBL|16", venue="Manuka Oval, Canberra",
      know=["Neither side made the BBL|15 finals.",
            "The Strikers have signed England's Ben Stokes for BBL|16.",
            "The Thunder play this home game in Canberra."],
      unknown="When Stokes is available, and both teams' final XIs.",
      lean="away", confidence="Low",
      why="Stokes adds quality with bat and ball if he plays, which tips us slightly towards the Strikers. Check the team sheets before you tip."),
 dict(utc="2026-12-17T08:15:00Z", home="Hobart Hurricanes", away="Brisbane Heat", label="BBL|16", venue="Ninja Stadium, Hobart",
      know=["The Hurricanes made the BBL|15 finals, beating the Stars in the Knockout before losing to the Sixers.",
            "Leg-spinner Adam Zampa has joined the Hurricanes from the Renegades.",
            "The Heat missed the BBL|15 finals."],
      unknown="Final XIs and the Hobart weather.",
      lean="home", confidence="Medium",
      why="A finals side playing at home with a stronger spin attack. We lean Hurricanes."),
 dict(utc="2026-12-18T08:15:00Z", home="Melbourne Stars", away="Adelaide Strikers", label="BBL|16", venue="MCG, Melbourne",
      know=["The Stars made the BBL|15 finals. They lost the Knockout to the Hurricanes on the DLS method.",
            "New Zealand opener Finn Allen has joined the Stars from the Scorchers.",
            "The Strikers have signed Ben Stokes and missed the BBL|15 finals."],
      unknown="Final XIs and Stokes's availability.",
      lean="home", confidence="Low",
      why="The Stars at the MCG with Allen at the top are slight favourites in our view, but Stokes could swing it."),
 dict(utc="2026-12-19T08:15:00Z", home="Sydney Thunder", away="Sydney Sixers", label="BBL|16, Sydney Smash", venue="ENGIE Stadium, Sydney",
      know=["The Sixers were BBL|15 runners-up. The Thunder missed the finals.",
            "Derby games are often closer than the ladder suggests."],
      unknown="Final XIs.",
      lean="away", confidence="Low",
      why="On last season's form we lean Sixers, but derbies are unpredictable."),
 dict(utc="2026-12-21T08:15:00Z", home="Melbourne Stars", away="Brisbane Heat", label="BBL|16", venue="Junction Oval, Melbourne",
      know=["The Stars made the BBL|15 finals. The Heat missed out.",
            "The Stars have added Finn Allen for BBL|16."],
      unknown="Final XIs and how the smaller Junction Oval affects scoring.",
      lean="home", confidence="Low",
      why="Home side with a finals record from last season, so a slight lean to the Stars."),
]

CONF = {"Low": 1, "Medium": 2, "High": 3}

def aedt(utc):
    d = datetime.strptime(utc, "%Y-%m-%dT%H:%M:%SZ") + timedelta(hours=11)
    return d.strftime("%-I:%M%p").lower().replace(":00", "") + " AEDT" + d.strftime(" on %A %-d %B %Y")

def slug(m):
    return re.sub(r"[^a-z0-9]+", "-", f"{m['home']} vs {m['away']} prediction bbl16 {m['utc'][:10]}".lower()).strip("-")

def match_id(m):
    return re.sub(r"[^a-z0-9]+", "-", f"BBL|16-{m['utc'][:10]}-{m['home']}-{m['away']}".lower()).strip("-")

def page(path, title, desc, main, ld, scripts=""):
    h = TEMPLATE
    h = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", h, flags=re.S)
    for prop in ('name="description"', 'property="og:description"'):
        h = re.sub(r'(<meta ' + prop + r' content=")[^"]*', lambda x: x.group(1) + html.escape(desc), h)
    h = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda x: x.group(1) + html.escape(title), h)
    h = h.replace('<meta property="og:type" content="website">', '<meta property="og:type" content="article">')
    h = h.replace('https://fanpulses.com/about/', 'https://fanpulses.com' + path)
    h = h.replace("</head>", "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld) + "\n</head>", 1)
    h = re.sub(r"<main>.*?</main>", "<main>\n" + main + "\n</main>", h, flags=re.S)
    h = h.replace("</body>", scripts + "\n</body>")
    out = os.path.join(ROOT, path.strip("/"), "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(h)

def build():
    urls = []
    for m in MATCHES:
        s, mid = slug(m), match_id(m)
        path = f"/predictions/{s}/"
        lean_team = m[m["lean"]]
        title = f"{m['home']} vs {m['away']} Prediction & Preview | {m['label']}"
        desc = f"Who will win {m['home']} vs {m['away']} in BBL|16? Our lean, the confidence behind it, key facts and what FanPulses tipsters are picking."
        dots = "".join(f'<span class="conf-dot{" on" if i < CONF[m["confidence"]] else ""}"></span>' for i in range(3))
        know = "".join(f"<li>{html.escape(k)}</li>" for k in m["know"])
        faq = [
            (f"Who will win {m['home']} vs {m['away']}?", f"Nobody knows for sure. Our lean is {lean_team}, with {m['confidence'].lower()} confidence. {m['why']}"),
            (f"When does {m['home']} vs {m['away']} start?", f"It starts at {aedt(m['utc'])} at {m['venue']}. Our BBL|16 fixtures page shows the time in your own time zone."),
        ]
        ld = [
            {"@context": "https://schema.org", "@type": "SportsEvent", "name": f"{m['home']} v {m['away']}", "startDate": m["utc"],
             "location": {"@type": "Place", "name": m["venue"]}, "homeTeam": {"@type": "SportsTeam", "name": m["home"]},
             "awayTeam": {"@type": "SportsTeam", "name": m["away"]}, "sport": "Cricket"},
            {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        ]
        main = f"""
<p class="small-print"><a href="/previews/">Previews</a> › {html.escape(m['label'])}</p>
<h1 class="page-title">{html.escape(m['home'])} vs {html.escape(m['away'])}: prediction &amp; preview</h1>
<p class="lede">{html.escape(m['label'])} · {html.escape(m['venue'])} · <span class="js-local" data-utc="{m['utc']}">see fixtures for time</span></p>
<p class="updated">Last updated: {UPDATED}</p>
<div class="warn">18+ only. This is a fan's opinion, not advice, and no result is guaranteed. FanPulses does not take bets or link to betting sites. Free help: Gambling Help Online, 1800 858 858.</div>

<section class="card">
<h2>Our lean</h2>
<p style="font-size:1.35rem;font-family:Oswald,sans-serif;text-transform:uppercase;letter-spacing:.02em"><span class="red">{html.escape(lean_team)}</span></p>
<p class="conf">Confidence: {dots} <strong>{m['confidence']}</strong></p>
<p>{html.escape(m['why'])}</p>
</section>

<section class="card">
<h2>What FanPulses tipsters say</h2>
<div class="crowd" data-match="{mid}" data-home="{html.escape(m['home'])}" data-away="{html.escape(m['away'])}">
<div class="crowd-bar"><span class="crowd-h" style="width:50%"></span><span class="crowd-a" style="width:50%"></span></div>
<div class="crowd-legend"><span>{html.escape(m['home'])}</span><span>{html.escape(m['away'])}</span></div>
<p class="small-print crowd-n">Loading tips…</p>
</div>
<p><a class="btn-red" href="/tipping/">Add your tip free →</a></p>
</section>

<section class="card prose">
<h2>What we know</h2>
<ul class="facts">{know}</ul>
<h2>What we don't know yet</h2>
<p>{html.escape(m['unknown'])}</p>
<h2>How we make a lean</h2>
<p>We look at last season's results, squad changes, the venue and team news. It's an educated guess, not a forecast model, and we'll be wrong sometimes. We never call a pick a "lock" or publish made-up win rates.</p>
</section>
<p class="small-print">Facts checked against cricket.com.au, ESPNcricinfo and club announcements. Times and line-ups can change. Always confirm with the official match centre.</p>
"""
        scripts = ('<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>\n'
                   '<script src="/assets/tipping-config.js"></script>\n<script src="/assets/crowd.js"></script>')
        page(path, title, desc, main, ld, scripts)
        urls.append((path, m))
    # list on the previews page
    pv = os.path.join(ROOT, "previews", "index.html")
    s = open(pv, encoding="utf-8").read()
    block = '<section class="card" id="predictions"><h2>Match predictions</h2><ul class="facts">' + "".join(
        f'<li><a href="{p}">{html.escape(m["home"])} vs {html.escape(m["away"])}</a> ({html.escape(m["label"])})</li>' for p, m in urls) + "</ul></section>"
    s = re.sub(r'<section class="card" id="predictions">.*?</section>', "", s, flags=re.S)
    s = s.replace('<h1 class="page-title">Match previews</h1>', '<h1 class="page-title">Match previews</h1>\n' + block, 1) if '<h1 class="page-title">Match previews</h1>' in s else s
    open(pv, "w", encoding="utf-8").write(s)
    # sitemap
    sm = os.path.join(ROOT, "sitemap.xml")
    x = open(sm).read()
    x = re.sub(r"  <url><loc>https://fanpulses.com/predictions/[^<]*</loc>[^\n]*\n", "", x)
    x = x.replace("</urlset>", "".join(f"  <url><loc>https://fanpulses.com{p}</loc><lastmod>{UPDATED_ISO}</lastmod></url>\n" for p, _ in urls) + "</urlset>")
    open(sm, "w").write(x)
    print(len(urls), "prediction pages")

if __name__ == "__main__":
    build()
