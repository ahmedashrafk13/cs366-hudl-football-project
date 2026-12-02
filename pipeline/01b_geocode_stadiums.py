"""Step 1b: geocode every 2015/16 home stadium with OpenStreetMap Nominatim (1 request/second, cached).

Each stadium name from StatsBomb is searched as "<name>, <country>" and the first result that OSM tags as a
stadium / sports pitch is kept. Names OSM cannot resolve get a hand-checked override (documented in MANUAL).
Output: data/raw/stadiums_geocoded.csv (stadium, country, lat, lon, osm_name, geo_source)
"""
import json
import unicodedata
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CACHE = RAW / "nominatim_cache.json"
UA = {"User-Agent": "cs366-coursework-stadium-geocoder/1.0"}
FILES = {"2_27": "England", "11_27": "Spain", "12_27": "Italy", "7_27": "France"}
# StatsBomb stores today's sponsor names or spellings OSM does not know; these search strings were chosen after
# the first run (11 names unresolved, 1 resolved to the wrong place: "Estadio Olimpico" -> an ice rink in Cortina).
ALIASES = {
    "Swansea.com Stadium": "Swansea.com Stadium, Swansea",
    "Boleyn Ground": "Boleyn Ground, Upton Park, London",
    "Estadio Municipal El Molinón": "El Molinón, Gijón",
    "Estadio Vicente Calderón": "Vicente Calderón, Madrid",
    "Estadio de Mestalla": "Mestalla, Valencia",
    "Estadio Municipal de Ipurúa": "Ipurua, Eibar",
    "Stadio Marc'Antonio Bentegodi": "Stadio Marcantonio Bentegodi, Verona",
    "Stadio Comunale Matusa": "Stadio Matusa, Frosinone",
    "Estadio Olímpico": "Stadio Olimpico, Viale dello Stadio Olimpico, Roma",
    "Stade Louis II": "Stade Louis II, Monaco",
    "Stade Matmut Atlantique": "Matmut Atlantique, Bordeaux",
    "Stade Auguste-Delaune II": "Stade Auguste-Delaune, Reims",
}
# Last resort for grounds OSM no longer maps (demolished); approximate centre of the former pitch.
MANUAL = {"Boleyn Ground": (51.5321, 0.0393), "Stadio Comunale Matusa": (41.6391, 13.3350),
          "Estadio Vicente Calderón": (40.4018, -3.7206), "Stade Matmut Atlantique": (44.8973, -0.5614),
          "Estadio Olímpico": (41.9341, 12.4547)}


def clean_name(s):
    """Standardise stadium names: trim tabs/spaces, collapse doubled apostrophes left by SQL-style escaping."""
    return unicodedata.normalize("NFC", " ".join(s.replace("''", "'").split()))


def search(q):
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    if q in cache:
        return cache[q]
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q, "format": "json", "limit": 5, "extratags": 0})
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        res = json.loads(r.read())
    time.sleep(1.1)
    cache[q] = res
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
    return res


ALIASES = {unicodedata.normalize("NFC", k): v for k, v in ALIASES.items()}
MANUAL = {unicodedata.normalize("NFC", k): v for k, v in MANUAL.items()}


def main():
    rows = []
    seen = set()
    for f, country in FILES.items():
        for m in json.load(open(RAW / "matches" / f"{f}.json", encoding="utf-8")):
            st = (m.get("stadium") or {}).get("name")
            st = clean_name(st) if st else st
            if st and st not in seen:
                seen.add(st)
                rows.append((st, country))
    out = []
    for st, country in rows:
        hit = None
        if st in ALIASES:
            res = search(ALIASES[st])
            hit = next((r for r in res if r.get("type") in ("stadium", "pitch", "sports_centre") or r.get("class") == "leisure"), None)
            if hit:
                out.append((st, country, float(hit["lat"]), float(hit["lon"]), hit["display_name"][:80], "nominatim (alias query)"))
                continue
        if st in MANUAL:
            out.append((st, country, *MANUAL[st], st, "manual (approximate; demolished or not found in OSM)"))
            continue
        for q in (f"{st}, {country}", f"{st} stadium, {country}", f"Stadio {st}, {country}" if country == "Italy" else None):
            if not q:
                continue
            res = search(q)
            hit = next((r for r in res if r.get("type") in ("stadium", "pitch", "sports_centre") or r.get("class") == "leisure"), None)
            if hit:
                break
        if hit:
            out.append((st, country, float(hit["lat"]), float(hit["lon"]), hit["display_name"][:80], "nominatim"))
        else:
            out.append((st, country, None, None, None, "NOT FOUND"))
    df = pd.DataFrame(out, columns=["stadium", "country", "lat", "lon", "osm_name", "geo_source"])
    df.to_csv(RAW / "stadiums_geocoded.csv", index=False)
    print(len(df), "stadiums;", (df.geo_source == "NOT FOUND").sum(), "not found")
    print(df.to_string())


if __name__ == "__main__":
    main()
