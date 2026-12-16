#!/usr/bin/env python3
"""The MLB schedule filters by the LOCAL official date. A night game starts after midnight UTC, so its UTC date is the next day.
Prints every game of two teams on two calendar days, with both dates. Standard library only; no key."""
import json
import sys
import urllib.request

TEAMS = {"Toronto Blue Jays", "Los Angeles Dodgers"}
DAYS = sys.argv[1:] or ["2025-10-24", "2025-10-25"]
for day in DAYS:
    url = f"https://statsapi.mlb.com/api/v1/schedule?sportId=1&date={day}"
    data = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "gmi-article-check"}), timeout=40))
    for g in (g for d in data["dates"] for g in d["games"]):
        a, h = g["teams"]["away"], g["teams"]["home"]
        if {a["team"]["name"], h["team"]["name"]} == TEAMS:
            print(f"schedule?date={day}: officialDate {g['officialDate']}  gameDate (UTC) {g['gameDate']}  "
                  f"{a['team']['name']} {a.get('score')}, {h['team']['name']} {h.get('score')}")
