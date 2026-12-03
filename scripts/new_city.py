#!/usr/bin/env python3
"""Scaffold a new city page + N empty station files from the templates.
Usage: python3 scripts/new_city.py albuquerque-nm "Albuquerque" NM new-mexico 3
Then fill every field from the source page (use "unknown" for anything the source doesn't state)."""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "data"
slug, name, st, state_slug, n = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5] if len(sys.argv) > 5 else 1)
c = json.loads((R / "_templates/city.json").read_text())
c.update(slug=slug, name=name, state=st, state_slug=state_slug, title=f"RV Dump Stations in {name}, {st} (Verified Mon YYYY)")
out = R / "cities" / f"{slug}.json"
if out.exists(): sys.exit(f"{out} already exists")
out.write_text(json.dumps(c, indent=2) + "\n"); print("created", out)
for i in range(1, n + 1):
    s = json.loads((R / "_templates/station.json").read_text())
    s.update(id=f"{slug}-station-{i}", city_page=slug, state=st)
    p = R / "stations" / f"_draft-{slug}-{i}.json"
    p.write_text(json.dumps(s, indent=2) + "\n"); print("created", p, "(rename to <id>.json when filled)")
print("Reminder: add the city slug to data/states/<state>.json 'cities' (create the state file if new). build.py refuses empty fields.")
