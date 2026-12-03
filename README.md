# Dump Station Notes (working name): RV dump station directory, v1

A static site built from JSON data files by a small Python script. It has no dependencies and no paid services.

**Live site (free GitHub Pages):** https://reyyanbereka2010-dotcom.github.io/dump-station-notes/

**Source repo:** https://github.com/reyyanbereka2010-dotcom/dump-station-notes

`data/site.json` `base_url` is set to that Pages URL. Internal links, canonical tags, the sitemap and robots.txt all use the `/dump-station-notes/` project-site subpath. The site name is still a placeholder.

## Layout
```
build.py                 generator: validates data, writes dist/
data/site.json           site name (placeholder), base_url (placeholder), affiliate slots
data/states/*.json       state pages (intro text + ordered list of city slugs)
data/cities/*.json       city pages (title, meta description, intro, local tips, nearby, unverified leads)
data/stations/*.json     one record per dump station (files starting with "_" are drafts and are ignored)
data/_templates/         blank city + station records
evidence/                what we read at each source on the check date (text excerpts, PDF copy),
                         verification-log.csv, and unverified-leads.txt. Internal only, never published.
static/style.css         the only stylesheet (~2 KB, no JS)
scripts/new_city.py      scaffolds a city file + draft station files
scripts/check_links.py   crawls the locally served site for broken internal links
dist/                    build output (safe to delete; rebuilt every time)
screenshots/             headless-Chrome screenshots of built pages
```

## Build and preview
```
python3 build.py            # validate + build into dist/
python3 build.py --check    # validate only
```
To check links the way GitHub Pages serves them (under `/dump-station-notes/`), copy `dist/` into that subpath and serve the parent folder:

```
rm -rf /tmp/pages-test && mkdir -p /tmp/pages-test/dump-station-notes
cp -a dist/. /tmp/pages-test/dump-station-notes/
# in one shell:
cd /tmp/pages-test && python3 -m http.server 8765
# in another, from the site folder:
python3 scripts/check_links.py http://127.0.0.1:8765/dump-station-notes/
```

The build stops with a list of errors if any station field is blank (write `"unknown"` instead), if an enum value is invalid, if `source_url` isn't https, if a city/state reference is missing, or if an evidence file is missing.

## Station record rules
| field | values |
|---|---|
| `fee.status` | `free` / `paid` / `unknown`, plus `fee.text` copied in our own words from the source |
| `access` | `public` / `campers_only` / `customers` / `unknown` |
| `potable_water` | `yes` / `no` / `unknown`. Only `yes` if the source says potable or drinking water. "Water fill" alone stays `unknown`. |
| `status` | `listed_current`, `open_check_ahead`, `open_campers_only`, `seasonal`, `closed_for_season`, `unconfirmed_old_listing` |
| `source_url` | the operator's own page or an official agency page (city/county/state park/USFS/NPS/DOT/fairground). Never another directory, forum or review site. |
| `additional_sources` | extra official pages, each with what it `confirms` |
| `source_published` | set when the source itself is dated (e.g. FWP list from 2020) |
| `last_verified` | the date you actually read the source. Only for facts that source states. |
| `coords` | only if the source publishes them (record which source); otherwise `null` |
| `evidence` | path(s) to the excerpt you saved in `evidence/` |

Anything the source doesn't state is `unknown`. Don't fill gaps from reviews, Campendium, iOverlander, Sanidumps or other directories. Those are fine as *leads*, never as sources.
No OpenStreetMap data is used. If that changes, keep it in `data/osm/`, credit "© OpenStreetMap contributors, ODbL", and remember the share-alike rule applies to derived databases.

## Nightly workflow: add one city page (~45–60 min)
1. **Pick the city.** Take the top unchecked line in `NEXT_CITIES.md`. That list was ordered from Google autocomplete ("rv dump station in …", "free rv dump stations …"). Prefer cities on an interstate or a national-park gateway, and in a state we already cover (internal links). Skip a city if you can't find at least 1 station on an official or operator page.
2. **Collect leads (5–10 min).** Search `"<city> rv dump station"`, and read the state's official lists (state parks, DOT rest areas, FWP list), NPS/USFS/Recreation.gov pages, city parks, fairgrounds, and chain store pages (Love's, Pilot/Flying J, Maverik, Cabela's). Third-party directories are allowed for *finding* names only.
3. **Verify each lead at its source (main work).** Open the operator or agency page. Save the exact sentences you rely on:
   `evidence/<station-id>.txt` with the url, fetch date/time and quoted excerpts. Save PDFs as files.
   - Dump not mentioned on the official page → it goes in the city's `unverified_leads`, not in stations.
   - Only an outdated official source → `status: unconfirmed_old_listing` + `source_published`.
4. **Fill the data.** `python3 scripts/new_city.py <slug> "<Name>" <ST> <state-slug> <n>` creates `data/cities/<slug>.json` and drafts. Fill each draft, rename it `<station-id>.json`, add the city slug to `data/states/<state>.json`, and create the state file if it's new. Write 2–4 sentences of intro and 2–4 tips **in your own words**, using only facts from the sources (closures, campers-only rules, fees). Put the check month in the title.
5. **Build and check.** Run `python3 build.py`, serve dist/, run `scripts/check_links.py`, and look at the page at phone width.
6. **Log it.** Append rows to `evidence/verification-log.csv` (date, city, station id, status, source, unknown fields, evidence). Add a `CHANGELOG.md` line ("Added <City, ST>: N stations (x verified current, y old listing, z leads)"), then tick the city in `NEXT_CITIES.md`.
7. **Re-check rule.** Any station with `last_verified` older than 6 months, or with a seasonal status that has passed its stated date, gets re-checked before new cities that night.
8. **Publish step.** After a successful build and link check, commit the source and `dist/`, push `main`, then publish `dist/` to the `gh-pages` branch (this is what GitHub Pages serves). Then confirm the new page returns HTTP 200. From the site folder, with `gh` logged in as `reyyanbereka2010-dotcom`:

```
python3 build.py --check && python3 build.py
# optional but recommended: the subpath link check in "Build and preview" above

git add -A
git status   # confirm screenshots/, .env, and tokens are not staged
git commit -m "Nightly: add <City, ST>: N stations"
git push origin main

# Publish dist/ to the gh-pages branch (force-updates that branch only; never force-push main)
scripts/push_pages.sh

# Verify the new city page (wait a minute if Pages is still deploying)
curl -sI "https://reyyanbereka2010-dotcom.github.io/dump-station-notes/rv-dump-stations/<slug>/" | head
```

The live homepage is https://reyyanbereka2010-dotcom.github.io/dump-station-notes/. Pages is served from the `gh-pages` branch root (not from Actions), because the login used to publish does not have the `workflow` scope.

## Affiliate slots
`data/site.json → affiliates` holds Harvest Hosts / RVshare / Outdoorsy with placeholder hrefs (`#affiliate-harvesthosts` etc.) and a visible "placeholder" label. Every page that shows them also shows a disclosure. Once a program approves the site, swap the href, delete the placeholder label in `affiliate_box()` in build.py, and update the disclosure page text.
