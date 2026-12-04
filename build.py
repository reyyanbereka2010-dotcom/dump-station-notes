#!/usr/bin/env python3
"""Static site generator for the RV dump station directory.

Usage:  python3 build.py            # validate data + build into dist/
        python3 build.py --check    # validate only

No third-party dependencies (Python 3.8+ standard library only).
"""
import html, json, re, shutil, sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DATA, DIST, STATIC = ROOT / "data", ROOT / "dist", ROOT / "static"
E = html.escape

ACCESS = {"public": "Open to public", "campers_only": "Registered campers only",
          "customers": "Customers / purchase required", "unknown": "Unknown"}
STATUS = {"listed_current": "Listed on current source", "open_check_ahead": "Reported open – check ahead",
          "open_campers_only": "Open to its campers only", "seasonal": "Seasonal",
          "closed_for_season": "Closed for season", "unconfirmed_old_listing": "Old listing (2020) – unconfirmed"}
WATER = {"yes": "Yes", "no": "No", "unknown": "Unknown"}
FEE_STATUS = {"free", "paid", "unknown"}
REQUIRED = ["id", "name", "city_page", "locality", "state", "address", "phone", "fee", "access",
            "potable_water", "season_hours", "status", "notes", "source_url", "last_verified"]


# ---------------------------------------------------------------- data
NAV_STATES = sorted((json.loads(p.read_text()) for p in (Path(__file__).resolve().parent / "data" / "states").glob("*.json") if not p.name.startswith("_")), key=lambda x: x["name"])

def load(kind):
    return [json.loads(p.read_text()) for p in sorted((DATA / kind).glob("*.json")) if not p.name.startswith("_")]


def validate(site, states, cities, stations):
    errs = []
    city_slugs = {c["slug"] for c in cities}
    state_slugs = {s["slug"] for s in states}
    ids = set()
    for s in stations:
        sid = s.get("id", "?")
        for k in REQUIRED:
            v = s.get(k)
            if v is None or (isinstance(v, str) and not v.strip()):
                errs.append(f"{sid}: field '{k}' is empty; use \"unknown\" instead of leaving it blank")
        if sid in ids: errs.append(f"duplicate station id {sid}")
        ids.add(sid)
        if s.get("city_page") not in city_slugs: errs.append(f"{sid}: city_page '{s.get('city_page')}' has no data/cities file")
        if s.get("access") not in ACCESS: errs.append(f"{sid}: access must be one of {list(ACCESS)}")
        if s.get("potable_water") not in WATER: errs.append(f"{sid}: potable_water must be yes/no/unknown")
        if s.get("status") not in STATUS: errs.append(f"{sid}: status must be one of {list(STATUS)}")
        f = s.get("fee") or {}
        if f.get("status") not in FEE_STATUS: errs.append(f"{sid}: fee.status must be free/paid/unknown")
        if not str(s.get("source_url", "")).startswith("https://"): errs.append(f"{sid}: source_url must be an https URL")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s.get("last_verified", ""))): errs.append(f"{sid}: last_verified must be YYYY-MM-DD")
        for ev in s.get("evidence") or []:
            if not (ROOT / ev).exists(): errs.append(f"{sid}: evidence file missing: {ev}")
        if not s.get("evidence"): errs.append(f"{sid}: add at least one evidence/ snapshot")
    for c in cities:
        if c["state_slug"] not in state_slugs: errs.append(f"city {c['slug']}: no data/states/{c['state_slug']}.json")
        for n in c.get("nearby", []):
            if n not in city_slugs: errs.append(f"city {c['slug']}: nearby '{n}' not found")
    return errs


# ---------------------------------------------------------------- html helpers
def url(site, path):
    """Canonical absolute URL from site.base_url (includes project Pages subpath)."""
    return site["base_url"].rstrip("/") + path


def root_prefix(site):
    """Internal-link prefix: '/dump-station-notes/' on GitHub project Pages, '/' at a domain root."""
    path = urlparse(site["base_url"]).path.rstrip("/")
    return (path + "/") if path else "/"


def page(site, path, title, desc, body, crumbs=None, jsonld=None, affiliates=False):
    rel = root_prefix(site)
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    crumb_html = ""
    if crumbs:
        parts = [f'<a href="{rel}{p}">{E(n)}</a>' if p is not None else f"<span>{E(n)}</span>" for n, p in crumbs]
        crumb_html = '<nav class="crumbs" aria-label="Breadcrumb">' + " › ".join(parts) + "</nav>"
    disclosure = ""
    if affiliates:
        disclosure = (f'<p class="disclosure"><strong>Disclosure:</strong> this page has partner-link slots. '
                      f'If we join these programs, we may earn a commission when you sign up or book through them, at no extra cost to you. '
                      f'Listings are never paid for. <a href="{rel}affiliate-disclosure/">Details</a>.</p>')
    placeholder_note = "<!-- canonical base_url is a placeholder; set data/site.json base_url before publishing -->" if site.get("base_url_is_placeholder") else ""
    return f"""<!doctype html>
<html lang="{site['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{placeholder_note}
<link rel="canonical" href="{E(url(site, path))}">
<link rel="stylesheet" href="{rel}style.css">
{ld}
</head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="{rel}">{E(site['name'])}</a>
<nav>{" ".join(f'<a href="{rel}states/{E(x["slug"])}/">{E(x["name"])}</a>' for x in NAV_STATES)} <a href="{rel}about/">How we verify</a></nav></div></header>
<main class="wrap">
{crumb_html}
{disclosure}
{body}
</main>
<footer class="wrap foot">
<p>Always confirm with the operator before you drive over. Fees, access and seasons change. Every listing links to the source we checked and shows the date we checked it.</p>
<p><a href="{rel}about/">About &amp; methodology</a> · <a href="{rel}affiliate-disclosure/">Affiliate disclosure</a> · <a href="{rel}sitemap.xml">Sitemap</a></p>
</footer>
</body>
</html>
"""


def affiliate_box(site):
    items = "".join(
        f'<li><a href="{E(a["href"])}" rel="sponsored nofollow" data-affiliate="{E(a["id"])}" data-placeholder="true">{E(a["label"])}</a>'
        f' – {E(a["pitch"])} <span class="ph">[placeholder link, not an affiliate link yet]</span></li>'
        for a in site["affiliates"])
    return f'<aside class="aff" aria-label="Partner links"><h2>Planning the rest of the trip</h2><ul>{items}</ul></aside>'


def fee_text(s):
    f = s["fee"]
    lab = {"free": "Free", "paid": "Paid", "unknown": "Unknown"}[f["status"]]
    return f"<strong>{lab}</strong><br><small>{E(f.get('text',''))}</small>"


def station_rows(stations, rel):
    rows = []
    for s in stations:
        src = f'<a href="{E(s["source_url"])}" rel="nofollow noopener">source</a>'
        extra = "".join(f' · <a href="{E(a["url"])}" rel="nofollow noopener" title="{E(a["confirms"])}">also</a>'
                        for a in s.get("additional_sources", []))
        pub = f'<br><small>Source dated {E(s["source_published"])}</small>' if s.get("source_published") and s["status"] == "unconfirmed_old_listing" else ""
        rows.append(f"""<tr id="{E(s['id'])}">
<td data-l="Station"><strong>{E(s['name'])}</strong><br><small>{E(s['address'])}</small><br><small>{E(s['phone'])}</small></td>
<td data-l="Fee">{fee_text(s)}</td>
<td data-l="Who can use it">{E(ACCESS[s['access']])}</td>
<td data-l="Potable water">{E(WATER[s['potable_water']])}</td>
<td data-l="Season / hours"><span class="st st-{E(s['status'])}">{E(STATUS[s['status']])}</span><br><small>{E(s['season_hours'])}</small></td>
<td data-l="Notes"><small>{E(s['notes'])}</small></td>
<td data-l="Checked">{E(s['last_verified'])}<br>{src}{extra}{pub}</td>
</tr>""")
    return "\n".join(rows)


def station_table(stations, rel, caption):
    return f"""<h3 class="cap">{E(caption)}</h3><div class="tw"><table>
<thead><tr><th>Station</th><th>Fee</th><th>Who can use it</th><th>Potable water</th><th>Season / hours</th><th>Notes</th><th>Checked</th></tr></thead>
<tbody>{station_rows(stations, rel)}</tbody></table></div>"""


def place_ld(s):
    d = {"@type": "Place", "name": s["name"], "address": s["address"]}
    if s.get("coords"):
        d["geo"] = {"@type": "GeoCoordinates", "latitude": s["coords"]["lat"], "longitude": s["coords"]["lon"]}
    if s["phone"] != "unknown" and re.match(r"^[\d(+]", s["phone"]):
        d["telephone"] = s["phone"].split(" (")[0].split(";")[0]
    d["url"] = s["source_url"]
    return d


def crumbs_ld(site, items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": url(site, p)} for i, (n, p) in enumerate(items)]}


# ---------------------------------------------------------------- pages
def build(site, states, cities, stations):
    if DIST.exists(): shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copy(STATIC / "style.css", DIST / "style.css")
    pages = []  # (path, lastmod)
    today = max(s["last_verified"] for s in stations)
    by_city = {}
    for s in stations: by_city.setdefault(s["city_page"], []).append(s)
    city_by_slug = {c["slug"]: c for c in cities}
    state_by_slug = {s["slug"]: s for s in states}

    def write(path, content):
        out = DIST / path.strip("/") / "index.html" if path != "/" else DIST / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content)
        pages.append((path, today))

    # city pages
    for c in cities:
        path = f"/rv-dump-stations/{c['slug']}/"
        rel = root_prefix(site)
        st = state_by_slug[c["state_slug"]]
        rows = by_city.get(c["slug"], [])
        current = [s for s in rows if s["status"] != "unconfirmed_old_listing"]
        old = [s for s in rows if s["status"] == "unconfirmed_old_listing"]
        # leads were checked when the city was researched, not on the latest sitewide check date
        leads_checked = c.get("leads_checked") or (min(s["last_verified"] for s in rows) if rows else today)
        body = f"<h1>{E(c['title'].split(' (')[0].split(' – ')[0])}</h1>"
        body += "".join(f"<p>{E(p)}</p>" for p in c["intro"])
        if c.get("tips"):
            body += "<h2>Local notes from the sources</h2><ul>" + "".join(f"<li>{E(t)}</li>" for t in c["tips"]) + "</ul>"
        if current:
            body += station_table(current, rel, f"Dump stations checked on official or operator pages ({len(current)})")
        if old:
            body += "<h2>Older official listings (not re-confirmed)</h2><p>These appear only on Montana FWP's dump-site list, last updated August 13, 2020. Treat them as leads and call first.</p>"
            body += station_table(old, rel, f"Listed in 2020, unconfirmed ({len(old)})")
        if c.get("unverified_leads"):
            body += "<h2>Leads we couldn't verify</h2><p>Other directories list these, but on the date below we found no dump station on the operator's own page. They are not in the table.</p><ul>"
            body += "".join(f'<li><strong>{E(l["name"])}</strong>: {E(l["why"])} (' + (f'<a href="{E(l["official_url"])}" rel="nofollow noopener">official page</a>, ' if l["official_url"].startswith("http") else 'no official page found, ') + f'checked {E(leads_checked)})</li>' for l in c["unverified_leads"])
            body += "</ul>"
        if c.get("nearby"):
            body += "<h2>Nearby pages</h2><ul>" + "".join(
                f'<li><a href="{rel}rv-dump-stations/{n}/">{E(city_by_slug[n]["name"])}, {E(city_by_slug[n]["state"])}</a></li>' for n in c["nearby"]) + "</ul>"
        body += "<p class='legend'><small>“Unknown” means the source we checked doesn't state it. We don't guess.</small></p>"
        body += affiliate_box(site)
        crumbs = [("Home", ""), (st["name"], f"states/{st['slug']}/"), (c["name"], None)]
        ld = [crumbs_ld(site, [("Home", "/"), (st["name"], f"/states/{st['slug']}/"), (c["name"], path)]),
              {"@context": "https://schema.org", "@type": "ItemList", "name": c["title"],
               "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": place_ld(s)} for i, s in enumerate(rows)]}]
        write(path, page(site, path, c["title"], c["description"], body, crumbs, ld, affiliates=True))

    # state pages
    for st in states:
        path = f"/states/{st['slug']}/"
        rel = root_prefix(site)
        body = f"<h1>RV Dump Stations in {E(st['name'])}</h1>" + "".join(f"<p>{E(p)}</p>" for p in st["intro"])
        body += "<h2>City pages</h2><ul class='cards'>"
        for slug in st["cities"]:
            c = city_by_slug[slug]
            n = len(by_city.get(slug, []))
            body += f'<li><a href="{rel}rv-dump-stations/{slug}/">{E(c["name"])}</a><br><small>{n} station record{"s" if n != 1 else ""} · {E(c["description"])}</small></li>'
        body += "</ul>" + affiliate_box(site)
        crumbs = [("Home", ""), (st["name"], None)]
        write(path, page(site, path, f"RV Dump Stations in {st['name']} by City", f"City-by-city RV dump station pages for {st['name']}, checked against official and operator sources.", body, crumbs,
                         [crumbs_ld(site, [("Home", "/"), (st["name"], path)])], affiliates=True))

    # home
    rel = root_prefix(site)
    body = f"<h1>RV dump stations, checked at the source</h1><p class='lede'>{E(site['tagline'])} Every listing links to the official or operator page we read, shows the date we read it, and says <em>unknown</em> wherever that page doesn't state something.</p>"
    body += "<h2>Browse by state</h2><ul class='cards'>"
    for st in states:
        body += f'<li><a href="{rel}states/{st["slug"]}/">{E(st["name"])}</a><ul>' + "".join(
            f'<li><a href="{rel}rv-dump-stations/{s}/">{E(city_by_slug[s]["name"])}</a></li>' for s in st["cities"]) + "</ul></li>"
    body += "</ul>"
    body += f"<p><small>{len(stations)} station records across {len(cities)} city pages. Last checked {E(today)}.</small></p>"
    body += affiliate_box(site)
    write("/", page(site, "/", f"{site['name']} – RV Dump Stations Checked at the Source", "Find RV dump stations by city with fees, access rules, potable water and seasonal closures, each linked to the official or operator source and dated.", body, None,
                    [{"@context": "https://schema.org", "@type": "WebSite", "name": site["name"], "url": url(site, "/")}], affiliates=True))

    # about
    body = """<h1>About &amp; how we verify</h1>
<p>We build one city page at a time. For each dump station we read the operator's own page or an official agency page (city, county, state park, Forest Service, National Park Service, DOT) and record only what that page states.</p>
<h2>What a listing means</h2>
<ul>
<li><strong>Source</strong>: the page we read. Extra sources are marked “also”.</li>
<li><strong>Checked</strong>: the date we read the source. It is not a guarantee the station is open today.</li>
<li><strong>Unknown</strong>: the source didn't say. We don't fill gaps from reviews, forums or other directories.</li>
<li><strong>Old listing (2020)</strong>: the only official source is out of date. These rows sit in their own section and stay there until re-confirmed.</li>
<li><strong>Leads we couldn't verify</strong>: places other sites mention where we found no dump on the operator's page. We name them so you know we looked, but they aren't listed as stations.</li>
</ul>
<h2>What we don't do</h2>
<ul><li>No copied listings from other directories, no made-up reviews or ratings, no estimated fees.</li>
<li>No paid placement. Partner links never affect which stations appear or how they're described.</li></ul>
<h2>Data sources and licences</h2>
<p>Facts come from the official or operator pages linked on each listing. This version uses no OpenStreetMap data. If we add it later, it will be credited (© OpenStreetMap contributors, ODbL) and kept in a separate dataset.</p>
<h2>Corrections</h2>
<p>If a station has changed, tell us what changed and link to the source. (A contact address will be added before launch.)</p>"""
    write("/about/", page(site, "/about/", f"About & Methodology – {site['name']}", "How we verify RV dump station listings: official and operator sources only, dated checks, and 'unknown' instead of guesses.", body, [("Home", ""), ("About", None)]))

    body = """<h1>Affiliate disclosure</h1>
<p>Some pages have slots for partner links to RV-related services (Harvest Hosts, RVshare, Outdoorsy). <strong>Right now these are placeholders. We haven't joined any of these programs yet</strong>, so the links go nowhere and earn nothing.</p>
<p>If we join, we may earn a commission when you buy a membership or book through those links, at no extra cost to you. Partner links will be marked, will use <code>rel="sponsored"</code>, and will never change which dump stations we list or what we say about them.</p>"""
    write("/affiliate-disclosure/", page(site, "/affiliate-disclosure/", f"Affiliate Disclosure – {site['name']}", "How partner links on this site work and how they're kept separate from station listings.", body, [("Home", ""), ("Affiliate disclosure", None)]))

    # 404 (GitHub Pages serves this file for unknown paths; links must use the site prefix)
    home = root_prefix(site)
    (DIST / "404.html").write_text(page(site, "/404/", "Page not found", "Page not found.", f'<h1>Page not found</h1><p><a href="{E(home)}">Go to the homepage</a></p>'))

    # Prevent Jekyll from ignoring files when dist/ is published on GitHub Pages
    (DIST / ".nojekyll").write_text("")

    # sitemap + robots
    sm = "".join(f"<url><loc>{E(url(site, p))}</loc><lastmod>{d}</lastmod></url>" for p, d in pages)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {url(site, '/sitemap.xml')}\n")
    return pages


def main():
    site = json.loads((DATA / "site.json").read_text())
    states, cities, stations = load("states"), load("cities"), load("stations")
    errs = validate(site, states, cities, stations)
    if errs:
        print("DATA ERRORS:\n  " + "\n  ".join(errs)); sys.exit(1)
    print(f"data OK: {len(stations)} stations, {len(cities)} cities, {len(states)} states")
    if "--check" in sys.argv: return
    pages = build(site, states, cities, stations)
    print(f"built {len(pages)} pages into {DIST}")


if __name__ == "__main__":
    main()
