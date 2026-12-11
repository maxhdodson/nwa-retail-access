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
            assert abs(sum(s[k].values()) - 1) < 1e-9, (s["access_rank"], k)
            assert all(v >= 0 for v in s[k].values())


def test_spending_is_a_range_everywhere():
    for s in MK["sites"]:
        assert 0 < s["spend_lo"] < s["spend_hi"], s["access_rank"]
        assert re.fullmatch(r"\$[\d.]+–[\d.]+ (thousand|million|billion) a year", s["spend_text"]), s["spend_text"]
    # every dollar figure the market lens puts on the page is a range ("$a–b"), never a point value
    market_html = "".join(re.findall(r'<div class="(?:kpis )?only-market">.*?</div></div>', PAGE, re.S))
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


def test_ranks_and_agreement():
    n = len(MK["sites"])
    assert sorted(s["market_rank"] for s in MK["sites"]) == list(range(1, n + 1))
    assert [s["access_rank"] for s in MK["sites"]] == list(range(1, n + 1))
    mids = {s["market_rank"]: (s["spend_lo"] + s["spend_hi"]) for s in MK["sites"]}
    df = pd.DataFrame(MK["sites"])
    rho = df["access_rank"].rank().corr(df["market_rank"].rank())  # Spearman = Pearson on ranks (no scipy)
    assert round(rho, 2) == MK["spearman_access_vs_market"]
    assert MK["both_lenses"] == [s["access_rank"] for s in MK["sites"] if s["both"]]
    assert mids  # ranked by the beta 1.5 midpoint; the range itself spans both betas


def test_market_numbers_quoted():
    """The README's market finding and the page quote the current analysis."""
    top = sorted(MK["sites"], key=lambda s: s["market_rank"])[:2]
    assert f"{MK['spearman_access_vs_market']:.2f}" in README
    assert top[0]["spend_text"] in README
    for s in MK["sites"]:
        assert s["spend_text"] in PAGE, s["access_rank"]
    both = [s for s in MK["sites"] if s["both"]]
    assert f"{len(both)} of {len(MK['sites'])}" in PAGE


def test_tiers_follow_the_rule_and_reach_the_page():
    """Overlapping ranges are shown as tiers, not as a strict 1-10 order."""
    lead = next(s for s in MK["sites"] if s["market_rank"] == 1)
    for s in MK["sites"]:
        want = 1 if s["spend_lo"] >= 0.95 * lead["spend_lo"] else 3 if s["spend_hi"] < lead["spend_lo"] else 2
        assert s["tier"] == want, s["access_rank"]
    # tiers are contiguous in market order
    tiers = [s["tier"] for s in sorted(MK["sites"], key=lambda s: s["market_rank"])]
    assert tiers == sorted(tiers)
    lst = re.search(r'<ol class="sites mkt">(.*?)</ol>', PAGE, re.S).group(1)
    assert lst.count('class="tier"') == len(set(tiers))
    assert "the order within a tier is not a real difference" in PAGE
    assert "Tables 1203 and 1800" in PAGE
