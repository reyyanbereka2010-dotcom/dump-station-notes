#!/usr/bin/env python3
"""Crawl the locally served site and report broken internal links.
Usage: python3 scripts/check_links.py http://localhost:8765/"""
import re, sys, urllib.request, urllib.error
from urllib.parse import urljoin, urlparse
start = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/"
host = urlparse(start).netloc
seen, todo, bad, external = set(), [start], [], set()
while todo:
    u = todo.pop()
    if u in seen: continue
    seen.add(u)
    try:
        r = urllib.request.urlopen(u); body = r.read().decode("utf-8", "ignore"); ctype = r.headers.get("content-type", "")
    except urllib.error.HTTPError as e:
        bad.append((u, e.code)); continue
    if "html" not in ctype: continue
    for h in re.findall(r'(?:href|src)="([^"]+)"', body):
        if h.startswith("#"): continue
        full = urljoin(u, h).split("#")[0]
        if urlparse(full).netloc != host: external.add(full); continue
        todo.append(full)
print(f"checked {len(seen)} internal URLs, {len(bad)} broken, {len(external)} external links (not fetched)")
for b in bad: print("  BROKEN", b)
sys.exit(1 if bad else 0)
