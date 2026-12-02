"""Step 0: download StatsBomb/Hudl open data for the four complete 2015/16 league seasons.

Source: https://github.com/hudl/open-data (StatsBomb Open Data, free for non-commercial use).
Raw event and lineup JSON files are stored gzip-compressed in data/raw/events and data/raw/lineups,
so the whole pipeline is reproducible offline after this step.
"""
import concurrent.futures as cf
import gzip
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
BASE = "https://raw.githubusercontent.com/hudl/open-data/master/data"
# (competition_id, season_id): Premier League, La Liga, Serie A, Ligue 1 -- season 2015/2016
LEAGUES = [(2, 27), (11, 27), (12, 27), (7, 27)]


def fetch(url, dest: Path, tries=4):
    if dest.exists() and dest.stat().st_size > 0:
        return "cached"
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read()
            json.loads(data)  # integrity check
            tmp = dest.with_suffix(".tmp")
            with gzip.open(tmp, "wb", compresslevel=6) as f:
                f.write(data)
            tmp.replace(dest)
            return "ok"
        except Exception as e:  # noqa: BLE001
            if k == tries - 1:
                return f"FAILED {e}"
            time.sleep(2 * (k + 1))


def main():
    (RAW / "matches").mkdir(parents=True, exist_ok=True)
    (RAW / "events").mkdir(parents=True, exist_ok=True)
    (RAW / "lineups").mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(f"{BASE}/competitions.json", RAW / "competitions.json")
    jobs = []
    for cid, sid in LEAGUES:
        mp = RAW / "matches" / f"{cid}_{sid}.json"
        urllib.request.urlretrieve(f"{BASE}/matches/{cid}/{sid}.json", mp)
        for m in json.load(open(mp, encoding="utf-8")):
            mid = m["match_id"]
            jobs.append((f"{BASE}/events/{mid}.json", RAW / "events" / f"{mid}.json.gz"))
            jobs.append((f"{BASE}/lineups/{mid}.json", RAW / "lineups" / f"{mid}.json.gz"))
    print(len(jobs), "files", flush=True)
    bad = []
    with cf.ThreadPoolExecutor(16) as ex:
        for i, (job, res) in enumerate(zip(jobs, ex.map(lambda j: fetch(*j), jobs))):
            if res.startswith("FAILED"):
                bad.append((job[0], res))
            if i % 200 == 0:
                print(i, res, flush=True)
    print("done; failures:", len(bad))
    for b in bad:
        print(b)


if __name__ == "__main__":
    main()
