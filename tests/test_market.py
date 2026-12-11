"""Market lens (src/market.py): the checks from the method brief (MARKET_LENS.md section 4)."""
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
S = json.loads((ROOT / "outputs" / "summary.json").read_text())
MK = S.get("market")
PAGE = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
pytestmark = pytest.mark.skipif(MK is None, reason="no drive-network snapshot, so no market lens")


def test_households_agree_across_tables():
    """B19001 (income brackets) and B11001 (households) count the same households in each county."""
    assert set(MK["households_check"]) == {"05007", "05143"}
    for c, v in MK["households_check"].items():
        assert v["b19001"] == v["b11001"] > 0, c


def test_draw_shares_sum_to_one():
    for s in MK["sites"]:
        for k in ("share_b15", "share_b2"):
            assert abs(sum(s[k].values()) - 1) < 1e-9, (s["rank"], k)
            assert all(v >= 0 for v in s[k].values())
        # the draw from the other proposed sites is on the same basis as from_proposed (QA pass 72)
        lo, hi = s["from_proposed"]
        assert lo - 1e-4 <= s["share_b15"]["Other proposed sites"] <= hi + 1e-4, s["rank"]


def test_spending_is_a_range_everywhere():
    for s in MK["sites"]:
        assert 0 < s["spend_lo"] < s["spend_hi"], s["rank"]
        assert re.fullmatch(r"\$[\d.]+–[\d.]+ (thousand|million|billion) a year", s["spend_text"]), s["spend_text"]
    # every dollar figure the market lens puts on the page is a range ("$a–b"), never a point value
    market_html = "".join(re.findall(r'<div class="kpis">.*?</div></div>', PAGE, re.S))
    sites_js = json.loads(re.search(r"SITES = (\[.*?\]), HAS3D", PAGE, re.S).group(1))
    market_html += "".join(re.search(r'<section class="mkt">.*?</section>', s["card"], re.S).group(0)
                           for s in sites_js)
    market_html += re.search(r'<ol class="sites mkt">.*?</ol>', PAGE, re.S).group(0)
    amounts = re.findall(r"\$[\d.,]+[^\d.,]?", market_html)
    assert amounts, "no dollar figures found in the market lens"
    assert all(a.endswith("–") for a in amounts), [a for a in amounts if not a.endswith("–")][:5]


def test_banned_words_absent():
    """The lens estimates residents' spending; it never claims what a store would take in."""
    for name, text in (("docs/index.html", PAGE), ("README.md", README)):
        hits = re.findall(r"\b(?:sales|revenue|revenues|profit|profits)\b", text, re.I) + re.findall(r"\bROI\b", text)
        assert not hits, (name, hits)


def test_ce_values_match_the_cited_table():
    """BLS CE 2025 Table 1203 food-at-home means, and Table 1800 South vs all units."""
    import market
    assert market.CE_FOOD_AT_HOME == {"<15k": 3524, "15-30k": 3542, "30-40k": 4349, "40-50k": 5235,
                                      "50-70k": 5694, "70-100k": 5948, "100-150k": 7369, "150-200k": 8921,
                                      "200k+": 10658}
    assert (market.CE_ALL_UNITS, market.CE_SOUTH) == (6491, 5280)
    # every B19001 bracket is mapped once, with fractions adding to 1
    assert sorted(market.B19001_TO_CE) == [f"E{i:03d}" for i in range(2, 18)]
    assert all(abs(sum(f for _, f in v) - 1) < 1e-12 for v in market.B19001_TO_CE.values())


def test_crosswalk_keeps_the_2019_total():
    g = MK["growth"]
    assert g["pop_2019_on_2020tracts"] == g["pop_2019_2010tracts"]
    assert g["tracts"] == S["tracts"]["units"]
    assert g["pop_2024"] == S["tracts"]["pop"]


def test_one_ranking():
    """One numbering everywhere (summary, CSVs, page): the greedy pick order, so #1 is the best next store."""
    n = len(MK["sites"])
    assert [s["rank"] for s in MK["sites"]] == list(range(1, n + 1))
    for gone in ("access_rank", "market_rank", "both"):
        assert all(gone not in s for s in MK["sites"]), gone
    assert "both_lenses" not in MK and "spearman_access_vs_market" not in MK
    cs = pd.read_csv(ROOT / "outputs" / "candidate_sites.csv")
    assert list(cs["rank"]) == list(range(1, n + 1))
    assert list(cs["score"]) == sorted(cs["score"], reverse=True)  # each pick's gain, never larger than the last
    rb = S["site_selection"]["robustness"]
    assert list(cs["cand_id"]) == rb["runs"]["b1.5_mid"]  # numbered in the main run's pick order
    ms = pd.read_csv(ROOT / "outputs" / "market_sites.csv")
    assert list(ms["rank"]) == list(range(1, n + 1)) and "access_rank" not in ms and "market_rank" not in ms
    alone = {s["rank"]: s["alone_lo"] + s["alone_hi"] for s in MK["sites"]}
    rc = S["site_selection"]["recommended"]
    assert rc["rank"] == 1 and rc["first_pick_every_run"] and (max(alone, key=alone.get) == 1) == rc["highest_if_built_next"]
    for word in ("Market M", "Access A", "Strong on both", "Community reach</button>", "data-lens=\"access\""):
        assert word not in PAGE, word


def test_market_numbers_quoted():
    """The README's market finding and the page quote the current analysis."""
    import market
    import web_map
    rc = S["site_selection"]["recommended"]
    assert rc["alone_text"] in README and rc["alone_text"] in PAGE
    for s in MK["sites"]:  # each card leads with its spending captured if built next
        t = market.money_range(s["alone_lo"], s["alone_hi"])
        assert t in PAGE or t.replace("–", "\\u2013") in PAGE, s["rank"]  # cards sit in the JSON site data
    tot = web_map.plain_money(sum(s["spend_lo"] for s in MK["sites"]), sum(s["spend_hi"] for s in MK["sites"]))
    assert f"<b>{tot}</b><span>captured a year by all {len(MK['sites'])} sites, built together" in PAGE


def test_tiers_follow_the_rule_and_reach_the_page():
    """Research: spending ranges overlap, so tiers group the sites by stability (robustness runs that pick them)."""
    runs = {r["rank"]: r["runs_selected"] for r in S["site_selection"]["sites"]}
    levels = sorted(set(runs.values()), reverse=True)
    for s in MK["sites"]:
        assert s["runs_selected"] == runs[s["rank"]] and s["tier"] == levels.index(s["runs_selected"]) + 1, s["rank"]
    assert "robustness runs" in MK["tier_rule"]
    lst = re.search(r'<ol class="sites mkt">(.*?)</ol>', PAGE, re.S).group(1)
    assert lst.count('class="tier"') == len(levels)
    assert "picked under both model settings for distance decay" in PAGE and "not the picks" in PAGE
    assert "The two model settings are distance decay β 1.5 and 2.0" in PAGE
    assert "versions of the model" not in PAGE and "6 runs" not in PAGE and "six runs" not in README
    assert "Tables 1203 and 1800" in PAGE
    a = [s["rank"] for s in MK["sites"] if s["tier"] == 1]
    assert "Tier A (" + ", ".join(f"#{x}" for x in a[:-1]) in README  # README names the current tiers
    lo, hi = MK["total_captured"]
    assert abs(lo - sum(s["spend_lo"] for s in MK["sites"])) <= 10 and abs(hi - sum(s["spend_hi"] for s in MK["sites"])) <= 10


def test_picks_are_at_least_a_mile_apart():
    """Research: picks at least 1 mile apart; a gap of exactly 1 mile is allowed (#1 and #6 sit exactly 1 mile apart)."""
    import geopandas as gpd
    cs = gpd.read_file(ROOT / "outputs" / "nwa_retail_access.gpkg", layer="candidate_sites").set_index("rank")
    gaps = [cs.geometry[a].distance(cs.geometry[b]) / 5280 for a in cs.index for b in cs.index if a < b]
    assert min(gaps) >= 1 - 1e-6
    assert abs(cs.geometry[1].distance(cs.geometry[6]) / 5280 - 1) < 1e-6  # the boundary case is kept


def test_cannibalization_closed_and_consistent():
    """Research review: own + other operators + own clubs = 100%; dollars from other operators match the shares."""
    for s in MK["sites"]:
        cn = s["cannibalization"]
        assert set(cn) == {"Walmart Inc.", "Harps", "ALDI"}
        for op, d in cn.items():
            for k in ("own", "comp", "warehouse", "others_usd"):
                assert d[k][0] <= d[k][1], (op, k)
            # own + other operators + own clubs + other proposed sites = 1 in every scenario (ranges bracket)
            p = s["from_proposed"]
            assert d["comp"][0] >= 1 - d["own"][1] - d["warehouse"][1] - p[1] - 1e-3
            assert d["comp"][1] <= 1 - d["own"][0] - d["warehouse"][0] - p[0] + 1e-3
            # dollars from other operators = comp share x captured spending (shares rounded to 4 places)
            assert s["spend_lo"] * (d["comp"][0] - 1e-4) <= d["others_usd"][0]
            assert d["others_usd"][1] <= s["spend_hi"] * (d["comp"][1] + 1e-4)
        assert cn["Harps"]["warehouse"] == [0, 0] and cn["ALDI"]["warehouse"] == [0, 0]
        assert 0 < s["beyond_share"][0] <= s["beyond_share"][1] < 1


def test_cannibalization_recomputes_from_shift():
    """Independent of the new fields: own-store share at beta 1.5 is about the old parent draw share (no clubs)."""
    for s in MK["sites"]:
        for op in ("Harps", "ALDI"):
            lo, hi = s["cannibalization"][op]["own"]
            assert lo - 0.03 <= s["share_b15"][op] <= hi + 0.03, (s["rank"], op)


def test_cannibalization_on_page_and_readme():
    sites_js = json.loads(re.search(r"SITES = (\[.*?\]), HAS3D", PAGE, re.S).group(1))
    for sj in sites_js:
        m = next(x for x in MK["sites"] if x["rank"] == sj["rank"])
        card = sj["card"]
        assert "Share from own stores, if a chain already here ran it" in card and "Cannibalization" not in card
        assert "not money a store would take in" in card and "Don't add these across sites" in card
        assert "Treat it as a range, not a bound" in card and "beyond the USDA grocery-access cutoff" not in card
        f = m["from_proposed"]
        a, b = round(f[0] * 100), round(f[1] * 100)
        assert f"{f'{a}–{b}%' if a != b else f'{a}%'} comes from the other proposed sites" in card
        wh = m["cannibalization"]["Walmart Inc."]["warehouse"]
        w0, w1 = round(wh[0] * 100), round(wh[1] * 100)
        assert f"the rest, {f'{w0}–{w1}%' if w0 != w1 else f'{w0}%'}, comes from its membership warehouse clubs" in card
        own = m["cannibalization"]["Walmart Inc."]["own"]
        a, b = round(own[0] * 100), round(own[1] * 100)
        assert (f"{a}–{b}%" if a != b else f"{a}%") in card
    lst = re.search(r'<ol class="sites mkt">.*?</ol>', PAGE, re.S).group(0)
    assert lst.count("% share from own stores &middot;") == len(MK["sites"])
    assert lst.count("M a year if built next &middot; ") == len(MK["sites"])
    assert "share from own stores if Walmart Inc. ran the site" in PAGE
    assert "Cannibalization" not in README and "Share from own stores" in README and "no \"new demand\" share" in README and "likely understates" in README
    assert "net new" not in PAGE.lower() and "net new" not in README.lower()
    assert "cannibalization rate" not in PAGE.lower() and "cannibalization rate" not in README.lower()
    assert "13–25%" not in README and "Neither is a bound" in README  # uncited figure cut (editor's pass)


def test_chain_stores_without_brand_tag_get_their_parent():
    """QA-56: stores named exactly as a chain (e.g. "Harps", "Harp's Food Store") count for that parent."""
    import market as M
    assert M.parent_of("", "Harps") == "Harps" and M.parent_of("", "Harp's Grocery Store") == "Harps"
    assert M.parent_of("", "Harter House") == M.UNBRANDED and M.parent_of("", "Hart's Family Center") == M.UNBRANDED
    st = pd.read_csv(ROOT / "outputs" / "grocery_stores.csv")
    par = [M.parent_of(b, n) for b, n in zip(st["brand"].fillna(""), st["name"].fillna(""))]
    assert {p: par.count(p) for p in set(par)} == MK["parents"]


def test_every_store_named_as_a_chain_gets_its_parent():
    """Master/Research: an explicit list, whole-name match (case and apostrophes ignored), never a substring."""
    import market as M
    names = {"harps": "Harps", "harps food store": "Harps", "harps grocery store": "Harps",
             "walmart": "Walmart Inc.", "walmart supercenter": "Walmart Inc.",
             "walmart neighborhood market": "Walmart Inc.", "sams club": "Walmart Inc.", "aldi": "ALDI"}
    st = pd.read_csv(ROOT / "outputs" / "grocery_stores.csv")
    for b, n in zip(st["brand"].fillna(""), st["name"].fillna("")):
        key = n.lower().replace("'", "").replace("’", "").strip()
        got = M.parent_of(b, n)
        if not b and key in names:
            assert got == names[key], (n, got)
        if not b and key not in names:
            assert got == M.UNBRANDED, (n, got)  # Harter House, Hart's Family Center, etc. stay unbranded


RETIRED = r"spending (?:in reach|reached|within reach)|a year in reach|captured spending|could capture|spending it captures|store captures"


def test_one_term_for_the_spending_figure():
    """Master: spend_lo/hi is the Huff-captured share of residents' spending; one term, 'spending captured'."""
    assert MK["spend_term"] == "spending captured" and "Huff" in MK["spend_definition"]
    assert "not money a store would take in" in MK["spend_definition"]
    for name, text in (("docs/index.html", PAGE), ("README.md", README)):
        assert not re.findall(RETIRED, text, re.I), (name, re.findall(RETIRED, text, re.I)[:5])
        assert "spending captured" in text.lower(), name
    # the 3D tour (gis-3d's bundle) uses the same term and the same banned-word rule
    app = (ROOT / "docs" / "3d" / "app.js").read_text(encoding="utf-8")
    assert not re.findall(RETIRED, app, re.I), re.findall(RETIRED, app, re.I)[:5]
    assert "spending captured" in app
    assert not re.findall(r"\b(?:sales|revenue|revenues|profit|profits)\b", app, re.I) + re.findall(r"\bROI\b", app)
    # the definition sits next to the first use, on the page and in the README
    for text in (PAGE, README):
        i = text.lower().index("spending captured")
        assert "Huff store-choice model" in text[i:i + 260]


def test_tract_spending_export_sums_to_the_region():
    """3D market height (gis-3d, Design N10.4): per-tract food-at-home spending adds up to the region figure."""
    t = pd.read_csv(ROOT / "outputs" / "tracts_access.csv", dtype={"GEOID": str})
    assert {"fah_lo", "fah_hi", "growth", "growth_moe"} <= set(t.columns)
    assert t["fah_hi"].notna().all() and (t["fah_lo"] < t["fah_hi"]).all()
    reg = MK["region_food_at_home"]
    assert abs(t["fah_lo"].sum() - reg["lo"]) < len(t) and abs(t["fah_hi"].sum() - reg["hi"]) < len(t)


def test_readme_unbranded_count_matches_the_data():
    """Master: the Limits line on stores without a chain must follow summary.json (16 of 81 after the Harps fix)."""
    n, u = sum(MK["parents"].values()), MK["parents"]["Unbranded in OSM"]
    assert f"OSM leaves {u} of {n} stores without a brand tag" in README


def test_tier_groups_in_the_market_list():
    """Max: sites grouped under a header per tier, A to D, each row tagged with its tier; letters stay in text."""
    lst = re.search(r'<ol class="sites mkt">.*?</ol>', PAGE, re.S).group(0)
    heads = re.findall(r'<li class="tier" role="presentation" data-tier="(\d)"><b>Tier ([A-D])</b> &middot; (\d+) sites?'
                       r'<small class=tier-sub>Picked (?:under both model settings|under one model setting)(?: &middot; \$[\d.]+–[\d.]+M a year if built next)?</small></li>', lst)
    assert [int(t) for t, _, _ in heads] == sorted({s["tier"] for s in MK["sites"]})
    for t, letter, n in heads:
        ms = [s for s in MK["sites"] if s["tier"] == int(t)]
        assert letter == "ABCD"[int(t) - 1] and int(n) == len(ms)
        assert lst.count(f'<li data-tier="{t}"><button') == len(ms)
    assert '.sites.mkt [data-tier="1"]{--tier-c:' in PAGE


def test_no_store_format_names():
    """House rule: chain stores are named by parent company, never by a store-format name."""
    exp = (ROOT / "outputs" / "web" / "nwa_3d_export.json").read_text(encoding="utf-8")
    for text in (PAGE, README, exp):
        assert "Neighborhood Market" not in text and "Supercenters" not in text


def test_store_labels_read_right():
    """QA pass 76: article and display name for chain stores; independents keep their own name."""
    import market
    assert market.store_label("ALDI") == "an ALDI store"
    assert market.store_label("Walmart Neighborhood Market") == "a Walmart Inc. store"
    assert market.store_label("Whole Foods Market") == "a Whole Foods store"
    assert market.store_label("The Fresh Market") == "a Fresh Market store"
    assert market.store_label("Ozark Natural Foods") == "Ozark Natural Foods"
    for bad in ("a ALDI", "a The ", "a Whole Foods (Amazon)"):
        assert bad not in PAGE, bad


def test_opportunity_areas_and_recommendation():
    """Editor's pass: two named areas covering all ten sites; #1 is recommended on the page and in the README."""
    areas = {a["name"]: a["ranks"] for a in S["site_selection"]["areas"]}
    assert areas == {"Benton County: Bentonville, Centerton and Cave Springs": [1, 2, 3, 5, 6, 10],
                     "Central Fayetteville": [4, 7, 8, 9]}
    assert [a["short_name"] for a in S["site_selection"]["areas"]] == ["Benton County", "Central Fayetteville"]
    assert "alternative pads" not in PAGE and "alternative pads" not in README
    assert "Sites in the same area are alternative locations, not separate stores." in PAGE and "not separate stores." in README
    assert "#3 sits in Rogers, near Cave Springs, south of the Bentonville cluster" in PAGE and "toward Rogers" not in PAGE
    assert "Recommendation: put the next store at site #1" in PAGE and "put the next store at **site #1" in README


def test_build_order_table_scrolls_inside_its_own_box():
    """Design M20.1: the 8-column table scrolls in a wrapper, so the page never scrolls sideways at 375."""
    assert '<div class="tscroll" tabindex="0" role="region"' in PAGE and "</table></div>" in PAGE
    assert "main .tscroll{overflow-x:auto" in PAGE
    assert "(Benton County area)" in PAGE and "20k-road" not in PAGE and "20k-road" not in README
