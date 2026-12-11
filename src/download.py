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
    # market lens (src/market.py)
    "b19001": "Household income in the past 12 months, 16 brackets",
    "b19025": "Aggregate household income (2024 dollars)",
    "b11001": "Households by type (total households check)",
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


# Market lens growth inputs (src/market.py). All keyless Census files.
ACS2019_SEQ = ("https://www2.census.gov/programs-surveys/acs/summary_file/2019/data/5_year_seq_by_state/"
               "Arkansas/Tracts_Block_Groups_Only/")
ACS2019_B01003 = (2, 129)  # sequence file 2, column 129 (2019_5yr_Summary_FileTemplates.zip, seq2.xlsx)
TRACT_REL_URL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/tract/tab20_tract20_tract10_natl.txt"
POPEST_URL = ("https://www2.census.gov/programs-surveys/popest/tables/2020-2025/counties/totals/"
              "co-est2025-pop-05.xlsx")


def acs2019_tract_pop(manifest: dict, force: bool) -> None:
    """ACS 2015-2019 5-year total population (B01003) for 2010 tracts, from the
    old sequence-file format (the table-based files start with 2021)."""
    rel = "acs/acs5_2019_b01003_tracts2010_nwa.csv"
    out = RAW / rel
    if out.exists() and not force:
        return
    import pandas as pd
    print("ACS 2015-2019: tract population from the Arkansas sequence files")
    seq, col = ACS2019_B01003
    geo = pd.read_csv(io.BytesIO(fetch(ACS2019_SEQ + "g20195ar.csv").content), header=None, dtype=str,
                      encoding="latin-1")[[2, 4, 48]]
    geo.columns = ["sumlev", "logrecno", "geo_id"]
    geo = geo[(geo["sumlev"] == "140") & geo["geo_id"].str[-11:-6].isin([STATE + c for c in COUNTIES])]
    z = zipfile.ZipFile(io.BytesIO(fetch(f"{ACS2019_SEQ}20195ar{seq:04d}000.zip").content))
    val = {}
    for kind in ("e", "m"):
        df = pd.read_csv(z.open(f"{kind}20195ar{seq:04d}000.txt"), header=None, dtype=str)
        val[kind] = df.set_index(5)[col]
    tab = pd.DataFrame({"GEOID10": geo["geo_id"].str[-11:].values,
                        "pop_2019": geo["logrecno"].map(val["e"]).astype(int).values,
                        "pop_2019_moe": geo["logrecno"].map(val["m"]).astype(int).values})
    out.parent.mkdir(parents=True, exist_ok=True)
    tab.sort_values("GEOID10").to_csv(out, index=False, lineterminator="\n")
    record(manifest, rel, ACS2019_SEQ, f"B01003 (sequence {seq}, column {col}), summary level 140, "
                                       "Benton+Washington; 2010 tract boundaries")


def tract_crosswalk(manifest: dict, force: bool) -> None:
    rel = "census/tract20_tract10_nwa.txt"
    out = RAW / rel
    if out.exists() and not force:
        return
    print("Census 2020-2010 tract relationship file: keeping NWA rows")
    lines = fetch(TRACT_REL_URL).content.decode("utf-8-sig").splitlines()
    keep = [lines[0]] + [ln for ln in lines[1:]
                         if ln.split("|")[1][:5] in {STATE + c for c in COUNTIES}
                         or ln.split("|")[8][:5] in {STATE + c for c in COUNTIES}]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(keep) + "\n", newline="\n")
    record(manifest, rel, TRACT_REL_URL, "rows with a Benton or Washington 2020 or 2010 tract")


def county_estimates(manifest: dict, force: bool) -> None:
    rel = "census/popest_v2025_nwa_counties.csv"
    out = RAW / rel
    if out.exists() and not force:
        return
    import pandas as pd
    print("Census Vintage 2025 county population estimates")
    x = pd.read_excel(io.BytesIO(fetch(POPEST_URL).content), header=None)
    rows = []
    for name in COUNTIES.values():
        r = x[x[0].astype(str).str.strip(".").str.startswith(name)].iloc[0]
        rows.append({"county": name.split()[0], "base_2020_04_01": int(r[1]),
                     **{f"jul_{y}": int(r[2 + i]) for i, y in enumerate(range(2020, 2026))}})
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False, lineterminator="\n")
    record(manifest, rel, POPEST_URL, "Benton and Washington rows of CO-EST2025-POP-05")


FOOTPRINT_REL = "osm/overpass_store_footprints.json"


def osm_footprints(manifest: dict, force: bool, osm_ids: list[str]) -> None:
    """Building outlines for the mapped grocery stores (one Overpass request): a store mapped as a building
    outline keeps its own shape; a store mapped as a point gets the buildings within 60 m, and
    market.store_capacity keeps the one that contains it. Used only for the store-load sensitivity."""
    out = RAW / FOOTPRINT_REL
    if out.exists() and not force:
        return
    ways = [i.split("/")[1] for i in osm_ids if i.startswith("way/")]
    nodes = [i.split("/")[1] for i in osm_ids if i.startswith("node/")]
    q = "[out:json][timeout:120];(" + (f"way(id:{','.join(ways)});" if ways else "")
    if nodes:
        q += f"node(id:{','.join(nodes)})->.n;way(around.n:60)[building];"
    q += ");out geom tags;"
    print("OSM: querying Overpass for store footprints (one request)")
    for attempt in range(4):
        r = requests.post(OVERPASS, data={"data": q}, headers=UA, timeout=180)
        if r.status_code == 200:
            break
        print(f"  Overpass HTTP {r.status_code}; waiting before retry")
        time.sleep(30 * (attempt + 1))
    r.raise_for_status()
    payload = r.json()
    payload["_query"] = q
    out.write_text(json.dumps(payload, indent=1), newline="\n")
    record(manifest, FOOTPRINT_REL, OVERPASS,
           f"{len(payload['elements'])} outlines; OSM data (c) OpenStreetMap contributors, ODbL")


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
    acs2019_tract_pop(manifest, force)
    tract_crosswalk(manifest, force)
    county_estimates(manifest, force)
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
