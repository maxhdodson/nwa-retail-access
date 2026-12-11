"""Download every public input this project uses into data/raw/.

All sources are free and keyless:
  * U.S. Census Bureau ACS 5-year (2020-2024) table-based summary files
  * U.S. Census Bureau TIGER/Line 2024 shapefiles (tracts, block groups,
    2020 urban areas, primary/secondary roads, water, places)
  * U.S. Census Bureau 2020 centers of population (population-weighted
    tract and block-group centroids)
  * OpenStreetMap grocery locations via the Overpass API
  * USDA ERS Food Access Research Atlas 2019 (check data only)

Large national files are streamed and filtered on the fly so only the
Benton (05007) and Washington (05143) county rows are kept. A manifest
(data/raw/MANIFEST.json) records each file's source URL and download date.

Files that already exist are skipped, so re-running is cheap. Pass
--force to re-download everything (for example to refresh OSM).
"""
from __future__ import annotations

import io
import json
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = RAW / "MANIFEST.json"
UA = {"User-Agent": "nwa-retail-access portfolio analysis (python-requests)"}

STATE = "05"
COUNTIES = {"007": "Benton County", "143": "Washington County"}

ACS_BASE = ("https://www2.census.gov/programs-surveys/acs/summary_file/2024/"
            "table-based-SF/data/5YRData/acsdt5y2024-{t}.dat")
ACS_TABLES = {
    "b01003": "Total population",
    "b19013": "Median household income (2024 dollars)",
    "b19113": "Median family income (USDA low-income test)",
    "c17002": "Ratio of income to poverty level",
    "b25044": "Tenure by vehicles available (households)",
}
TIGER = "https://www2.census.gov/geo/tiger/TIGER2024"
FILES = {
    "tiger/tl_2024_05_tract.zip": f"{TIGER}/TRACT/tl_2024_05_tract.zip",
    "tiger/tl_2024_05_bg.zip": f"{TIGER}/BG/tl_2024_05_bg.zip",
    "tiger/tl_2024_05_prisecroads.zip": f"{TIGER}/PRISECROADS/tl_2024_05_prisecroads.zip",
    "tiger/tl_2024_05_place.zip": f"{TIGER}/PLACE/tl_2024_05_place.zip",
    "tiger/tl_2024_05007_areawater.zip": f"{TIGER}/AREAWATER/tl_2024_05007_areawater.zip",
    "tiger/tl_2024_05143_areawater.zip": f"{TIGER}/AREAWATER/tl_2024_05143_areawater.zip",
    "cenpop/CenPop2020_Mean_TR05.txt":
        "https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR05.txt",
    "cenpop/CenPop2020_Mean_BG05.txt":
        "https://www2.census.gov/geo/docs/reference/cenpop2020/blkgrp/CenPop2020_Mean_BG05.txt",
}
# USDA ERS returns HTTP 403 to scripted downloads, so this check file is
# optional: download it in a browser and save it at this path to enable the
# USDA comparison in src/analysis.py.
USDA_URL = "https://www.ers.usda.gov/media/5627/food-access-research-atlas-data-download-2019.zip"
USDA_REL = "usda/food_access_research_atlas_2019.zip"
UAC_URL = f"{TIGER}/UAC20/tl_2024_us_uac20.zip"

# Study area plus a ~10-mile buffer so stores just across a county line
# (Madison/Crawford counties, Missouri, Oklahoma) still count as nearest.
BBOX = (35.59, -94.80, 36.66, -93.60)  # south, west, north, east
OVERPASS = "https://overpass-api.de/api/interpreter"
OVERPASS_QUERY = f"""
[out:json][timeout:120];
(
  nwr["shop"~"^(supermarket|grocery|wholesale|department_store|greengrocer)$"]{BBOX};
);
out center tags;
"""


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}


def record(manifest: dict, rel: str, url: str, note: str = "") -> None:
    manifest[rel] = {"source": url, "downloaded": date.today().isoformat()}
    if note:
        manifest[rel]["note"] = note
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True), newline="\n")


def fetch(url: str, **kw) -> requests.Response:
    for attempt in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=300, **kw)
            if r.status_code == 200:
                return r
            print(f"  HTTP {r.status_code} for {url}")
        except requests.RequestException as e:  # network hiccup
            print(f"  {e}")
        time.sleep(10 * (attempt + 1))  # polite back-off
    raise RuntimeError(f"failed to download {url}")


def acs_table(table: str, manifest: dict, force: bool) -> None:
    rel = f"acs/acs5_2024_{table}_nwa.csv"
    out = RAW / rel
    if out.exists() and not force:
        return
    url = ACS_BASE.format(t=table)
    print(f"ACS {table}: streaming national file, keeping NWA rows")
    keep = tuple(f"{sl}US{STATE}{c}" for sl in ("0500000", "1400000", "1500000")
                 for c in COUNTIES)
    # Also the state row and the Fayetteville-Springdale-Rogers metro row
    # (CBSA 22220): the comparison areas for the USDA low-income test.
    keep += (f"0400000US{STATE}|", "310M700US22220|")
    out.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(url, headers=UA, stream=True, timeout=600)
    r.raise_for_status()
    rows = []
    for i, raw in enumerate(r.iter_lines()):
        line = raw.decode("utf-8")
        if i == 0:
            rows.append(line)
        elif line.startswith(keep):
            rows.append(line)
    out.write_text("\n".join(rows) + "\n", newline="\n")
    record(manifest, rel, url, "filtered to Benton+Washington county, tract and block-group rows, "
                               "plus the Arkansas state row and the Fayetteville-Springdale-Rogers MSA row")


def urban_areas(manifest: dict, force: bool) -> None:
    rel = "tiger/uac20_nwa.gpkg"
    out = RAW / rel
    if out.exists() and not force:
        return
    import geopandas as gpd
    from shapely.geometry import box
    print("Urban areas: downloading national 2020 UAC file, clipping to NWA")
    data = fetch(UAC_URL).content
    tmp = RAW / "tiger" / "_uac_tmp.zip"
    tmp.write_bytes(data)
    s, w, n, e = BBOX
    uac = gpd.read_file(tmp, bbox=(w, s, e, n))
    uac.to_file(out, driver="GPKG")
    tmp.unlink()
    record(manifest, rel, UAC_URL, "2020 Census urban areas intersecting the study bbox")


def osm(manifest: dict, force: bool) -> None:
    rel = "osm/overpass_grocery_nwa.json"
    out = RAW / rel
    if out.exists() and not force:
        return
    print("OSM: querying Overpass (one request)")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():  # keep the old snapshot, named by the date it was retrieved
        old_date = manifest.get(rel, {}).get("downloaded", "undated")
        out.replace(out.with_name(f"overpass_grocery_nwa_{old_date}.json"))
    for attempt in range(4):
        r = requests.post(OVERPASS, data={"data": OVERPASS_QUERY}, headers=UA, timeout=180)
        if r.status_code == 200:
            break
        print(f"  Overpass HTTP {r.status_code}; waiting before retry")
        time.sleep(30 * (attempt + 1))  # Overpass asks clients to back off on 429/504
    r.raise_for_status()
    payload = r.json()
    payload["_query"] = OVERPASS_QUERY
    out.write_text(json.dumps(payload, indent=1), newline="\n")
    record(manifest, rel, OVERPASS, f"{len(payload['elements'])} features; OSM data (c) OpenStreetMap contributors, ODbL")


def main(force: bool = False) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    for t in ACS_TABLES:
        acs_table(t, manifest, force)
    for rel, url in FILES.items():
        out = RAW / rel
        if out.exists() and not force:
            continue
        print(f"Downloading {rel}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(fetch(url).content)
        record(manifest, rel, url)
        time.sleep(1)
    urban_areas(manifest, force)
    osm(manifest, force)
    if not (RAW / USDA_REL).exists():
        print(f"Optional: USDA Food Access Research Atlas not found. USDA blocks scripted\n"
              f"  downloads, so save it by hand from {USDA_URL}\n  to data/raw/{USDA_REL} to enable the USDA check.")
    # sanity: zips open
    for rel in FILES:
        if rel.endswith(".zip"):
            zipfile.ZipFile(RAW / rel).testzip()
    print("Raw data ready:", RAW)


if __name__ == "__main__":
    main(force="--force" in sys.argv)
