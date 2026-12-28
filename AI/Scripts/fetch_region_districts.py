"""Fast Wikidata resolver for state divisions/districts (P150) & flagship Q-IDs (wbsearchentities)."""

from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
WB_API = "https://www.wikidata.org/w/api.php"
USER_AGENT = "SafarGoTravelCollector/1.0 (https://github.com/dinkesh1234/Mega-Project)"


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_divisions_and_districts_p150(state_qid: str = "Q1191") -> list[dict[str, str]]:
    query = f"""
SELECT DISTINCT ?d ?dLabel ?div ?divLabel WHERE {{
  wd:{state_qid} wdt:P150 ?div .
  ?div wdt:P150 ?d .
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}} ORDER BY ?divLabel ?dLabel
"""
    data = get_json(f"{SPARQL_ENDPOINT}?format=json&query={urllib.parse.quote(query)}")
    rows = []
    for b in data["results"]["bindings"]:
        rows.append({
            "qid": b["d"]["value"].rsplit("/", 1)[-1],
            "label": b["dLabel"]["value"],
            "div_qid": b["div"]["value"].rsplit("/", 1)[-1],
            "division": b["divLabel"]["value"],
        })
    return rows


def search_entity(term: str) -> dict | None:
    url = f"{WB_API}?action=wbsearchentities&search={urllib.parse.quote(term)}&language=en&format=json&limit=3"
    data = get_json(url)
    hits = data.get("search", [])
    for h in hits:
        desc = (h.get("description") or "").lower()
        if any(k in desc for k in ("maharashtra", "india", "fort", "cave", "temple", "hill", "beach", "park", "sanctuary", "plateau", "peak", "mountain", "district")):
            return {"qid": h["id"], "label": h.get("label"), "description": h.get("description", "")}
    return {"qid": hits[0]["id"], "label": hits[0].get("label"), "description": hits[0].get("description", "")} if hits else None


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "districts"
    if mode == "districts":
        rows = fetch_divisions_and_districts_p150(sys.argv[2] if len(sys.argv) > 2 else "Q1191")
        print(f"Found {len(rows)} districts via P150:")
        for r in rows:
            print(f"  {r['qid']} | {r['label']} | {r['division']}")
    elif mode == "flagships":
        targets = [
            "Kalsubai", "Raigad Fort", "Sinhagad", "Rajgad", "Pratapgad",
            "Panhala Fort", "Shivneri", "Mahabaleshwar", "Panchgani",
            "Lonavala", "Matheran", "Ajanta Caves", "Ellora Caves",
            "Tarkarli", "Ganpatipule", "Kaas Plateau", "Shirdi",
            "Trimbakeshwar Shiva Temple", "Mahalaxmi Temple Kolhapur",
            "Tadoba Andhari Tiger Reserve",
        ]
        for t in targets:
            res = search_entity(t)
            print(f"  {t} => {res}")
