"""Candidate parcels (src/parcels.py): privacy rules, the screens, and the value label (MARKET_LENS.md P2)."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
S = json.loads((ROOT / "outputs" / "summary.json").read_text())
PC = S.get("parcels")
CSV = ROOT / "outputs" / "candidate_parcels.csv"
PAGE = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
pytestmark = pytest.mark.skipif(PC is None or not CSV.exists(), reason="parcel shortlist not built")
COLS = ["site", "list", "pick", "listed", "parcel_ids", "county", "parcels", "acres", "format_fit", "zoning_or_class", "basis",
        "property_class", "aadt",
        "aadt_route", "aadt_year", "status", "appraised_land_per_acre", "appraised_land_total", "value_basis", "appraisal_year", "lat", "lon"]


def sites_js():
    return json.loads(re.search(r"SITES = (\[.*?\]), HAS3D", PAGE, re.S).group(1))


def test_no_personal_fields_requested_or_written():
    import parcels
    asked = parcels.PARCEL_FIELDS.split(",")
    assert not [f for f in asked if re.search(r"own|name|adr|addr|lgl|subdiv", f, re.I)], asked
    df = pd.read_csv(CSV)
    assert list(df.columns) == COLS
    for f in (ROOT / "data" / "raw" / "parcels").glob("*_parcels.geojson"):
        props = json.loads(f.read_text())["features"][0]["properties"] if f.stat().st_size > 200 else {}
        assert not [k for k in props if re.search(r"own|name|adr|addr", k, re.I)], f.name


def test_raw_parcels_never_committed():
    assert "data/raw/parcels/" in (ROOT / ".gitignore").read_text()
    tracked = subprocess.run(["git", "ls-files", "data/raw/parcels"], cwd=ROOT, capture_output=True, text=True).stdout
    assert tracked.strip() == ""


def test_shortlist_passes_every_screen():
    allrows = pd.read_csv(CSV)
    sc = PC["screens"]
    assert (allrows["acres"] >= sc["min_acres"]).all()
    assert allrows["basis"].isin(["zoning", "property class"]).all()
    # lower-traffic options: only where nothing passes, at most 5, all below the traffic benchmark
    low = allrows[allrows["list"] == "lower_traffic"]
    assert (low["aadt"] < sc["aadt_min"]).all()
    for site, g in low.groupby("site"):
        assert PC["by_site"][str(site)]["candidates"] == 0
        assert len(g) == PC["by_site"][str(site)]["lower_traffic_candidates"]
        assert list(g.sort_values("pick")["listed"]) == ["yes"] * min(5, len(g)) + ["no"] * max(0, len(g) - 5)
        assert list(g["pick"]) == list(range(1, len(g) + 1))
        assert not (allrows[allrows["site"] == site]["list"] == "passes").any()
    df = allrows[allrows["list"] == "passes"]
    assert (df["aadt"] >= sc["aadt_min"]).all()
    assert df["basis"].isin(["zoning", "property class"]).all()
    assert (df.loc[df["basis"] == "property class", "zoning_or_class"].str.contains("property class, not zoning")).all()
    for site, g in df.groupby("site"):
        assert list(g["pick"]) == list(range(1, len(g) + 1))
        assert (g["listed"] == "yes").sum() == min(10, len(g)) and list(g["listed"][:10]) == ["yes"] * min(10, len(g))
        assert len(g) == PC["by_site"][str(site)]["candidates"]
        # rank rule: traffic band, then assembly tier (1, 2-3, 4+), then exact traffic, then status
        import parcels
        key = list(zip(-(g["aadt"] // 5000).clip(upper=6), g["parcels"].map(parcels.assembly_tier), -g["aadt"],
                       g["status"].map({"Vacant land": 0, "Underused": 1, "Improved": 2})))
        assert key == sorted(key), site
        assert PC["by_site"][str(site)]["shortlisted"] == (g["listed"] == "yes").sum()


def test_values_two_significant_figures_and_assessment_ratio():
    v = pd.read_csv(CSV)["appraised_land_per_acre"].dropna().astype(int)
    for x in v:
        digits = str(x).rstrip("0")
        assert len(digits) <= 2, x
    # Arkansas assesses at 20% of appraised value: confirms which field is the appraisal
    assert PC["assessed_to_appraised_median"] == pytest.approx(0.2, abs=0.005)


def test_page_cards_carry_the_label_and_pins():
    df = pd.read_csv(CSV)
    df = df[df["listed"] == "yes"]
    js = {s["rank"]: s for s in sites_js()}
    for rank in PC["sites_searched"]:
        card = js[rank]["card"]
        assert "Candidate parcels" in card and "Screen, not a deal" in card
        rows = df[df["site"] == rank]
        low = rows["list"].eq("lower_traffic").all() if len(rows) else False
        if low:
            assert "No parcel passes the traffic screen" in card and "Lower-traffic options" in card
            assert "Below the 20,000 vehicles/day benchmark" in card and "Ordered by traffic" not in card
        else:
            assert "Lower-traffic options" not in card
        if (rows["value_basis"] == "agricultural use").any():
            assert "Farm use value (not comparable to market land value)" in card
        if len(rows):
            assert "Assessor&#x27;s appraised land value" in card or "Assessor's appraised land value" in card
            assert "Not a sale price or asking price" in card
            assert "does not mean they are for sale, available, or suitable after a site visit" in card
            assert len(js[rank]["parcels"]) == len(rows)
            for pid in rows["parcel_ids"]:
                assert pid.split(" + ")[0] in card
        else:
            assert "No parcel passes the traffic screen" in card and "parcels" not in js[rank]
    for rank, s in js.items():
        if rank not in PC["sites_searched"]:
            assert "Candidate parcels" not in s["card"] and "parcels" not in s
    assert "Owner names and addresses" in PAGE


def test_readme_describes_the_shortlist():
    assert "Candidate parcels" in README and "not a price" in README
    assert "data/raw/parcels" in README


def test_assemblages_kept_and_labelled():
    """Clusters of adjacent qualifying parcels are kept at any size (QA pass 32) and read as assemblages."""
    import parcels
    src = (ROOT / "src" / "parcels.py").read_text()
    assert "<= 6" not in src and PC["screens"]["adjacency_ft"] == round(parcels.ADJ_FT)
    df = pd.read_csv(CSV)
    df = df[df["listed"] == "yes"]
    js = {s["rank"]: s for s in sites_js()}
    multi = df[df["parcels"] > 1]
    assert len(multi) and (multi["parcel_ids"].str.count(r" \+ ") + 1 == multi["parcels"]).all()
    for _, r in multi.iterrows():
        lab = f"Assemblage: {r['parcels']} parcels, {r['acres']:.1f} acres"
        if r["parcels"] >= 4:
            lab += " &middot; harder to assemble"
        assert lab in js[r["site"]]["card"]
    assert "assemblage" in README.lower() and "33 ft" in README


def test_use_values_never_shown_as_dollars_or_ranked():
    """Farm use values aren't market appraisals: no $ on the card, and they don't win the land-value tie-break."""
    df = pd.read_csv(CSV)
    js = {s["rank"]: s for s in sites_js()}
    ag = df[(df["value_basis"] == "agricultural use") & (df["listed"] == "yes")]
    assert len(ag)
    for _, r in ag.iterrows():
        card = js[r["site"]]["card"]
        row = card[card.index(f'data-p="{r["pick"]}"'):].split("</li>")[0]
        assert "$" not in row and "Farm use value" in row
    # within equal traffic, assembly tier and status, market-appraised rows come before use-valued ones
    import parcels
    df["tier"] = df["parcels"].map(parcels.assembly_tier)
    for (site, lst), g in df.groupby(["site", "list"]):
        for _, h in g.groupby(["aadt", "tier", "status"]):
            basis = list(h.sort_values("pick")["value_basis"])
            assert basis == sorted(basis, key=lambda b: b == "agricultural use"), (site, lst)


def test_lower_traffic_items_are_L_numbered():
    js = {s["rank"]: s for s in sites_js()}
    df = pd.read_csv(CSV)
    df = df[df["listed"] == "yes"]
    for _, r in df.iterrows():
        tag = ("L" if r["list"] == "lower_traffic" else "P") + str(r["pick"])
        assert f'<span class="pchip">{tag}</span>' in js[r["site"]]["card"]


def test_how_i_built_this_lists_every_source():
    """Every source the market lens and parcel screen use is listed with its publisher and license."""
    how = PAGE[PAGE.index('id="how-i-built-this"'):]
    how = how[:how.index("</details>")]
    for name in ("Consumer Expenditure Survey 2025", "American Community Survey 2015&ndash;2019",
                 "Population estimates, Vintage 2025", "Statewide parcels (CAMP)", "City of Fayetteville", "City of Rogers", "City of Bentonville",
                 "HPMS 2025 annual average daily traffic"):
        assert name in how, name
    for step in ("Site selection.", "Parcel screen."):
        assert step in how, step
    rows = re.findall(r"<li><a href=.*?</li>", how, re.S)
    assert rows and all(row.count("&middot;") >= 2 for row in rows)  # publisher and license on every row
    for name in ("Consumer Expenditure Survey 2025", "Vintage 2025 county population estimates", "HPMS 2025"):
        assert name in README, name


def test_more_in_the_data_file_is_true():
    """'N more ... in the data file' on a card matches the unshown rows the CSV holds (QA pass 36)."""
    df = pd.read_csv(CSV)
    js = {s["rank"]: s for s in sites_js()}
    for site, g in df.groupby("site"):
        hidden = int((g["listed"] == "no").sum())
        m = re.search(r" (\d+) more (?:pass|passes|is|are)", js[site]["card"])
        assert (int(m.group(1)) if m else 0) == hidden, site
