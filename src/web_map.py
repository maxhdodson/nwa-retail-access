"""Interactive Leaflet map (folium) written to docs/index.html for GitHub Pages.
Every number on the page is read from outputs/summary.json."""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path

import folium
import numpy as np
import geopandas as gpd
import pandas as pd
from branca.element import Element
from PIL import Image

import market
import web_shell
from site_config import site_url

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
DOCS = ROOT / "docs"
OUT = ROOT / "outputs"
LILA = "#062A5C"  # hatch color shared with print map 2
# Screen-pixel nudges that keep city names off the candidate pins (constant at every zoom)
LABEL_NUDGE_PX = {"Bentonville": (-58, -14), "Rogers": (42, -4), "Springdale": (-62, 2), "Bella Vista": (-30, 0)}
MAPS = ROOT / "maps"

# Map style v2 (helpers/design/MAP_STYLE.md): single-hue blue ramp; yellow is only for candidate sites
BLUES = ["#E8F1FA", "#A8CDEF", "#4F9BDB", "#0A63B8", "#062A5C"]
NAVY, BLUE, SUN, GRAY2, COUNTY = "#041E42", "#0071CE", "#FFC220", "#6E6E73", "#6E6E73"
BINS = [0.5, 1, 2, 5]
LABELS = ["Under 0.5", "0.5 to 1", "1 to 2", "2 to 5", "5 or more"]
INK = STORE = "#1D1D1F"
CITIES = ["Bella Vista", "Bentonville", "Rogers", "Springdale", "Fayetteville", "Siloam Springs",
          "Prairie Grove", "Gentry"]
FIGS = [("01_market_potential.png", "Market potential: food-at-home spending per square mile, with today's stores"),
        ("02_candidate_sites.png", "The 10 proposed sites in build order, with spending captured if built next"),
        ("03_competition.png", "Competition: share from own stores, and whose shoppers each site would draw"),
        ("04_community_reach.png", "Community reach: distance to the nearest grocery store")]


GREYS = ["#F4F4F5", "#D4D4D8", "#A1A1AA", "#71717A", "#3F3F46"]  # community reach overlay (Design R1)


def BINS_IDX(d: float) -> int:
    return next((i for i, b in enumerate(BINS) if d <= b), len(BINS))


def short_density(v: float) -> str:
    """$ per sq mi a year, short: $480K, $2.1M."""
    r = lambda x: float(f"{x:.2g}")
    return f"${r(v / 1e6):g}M" if v >= 1e6 else f"${r(v / 1e3):g}K"


def color_for(d: float) -> str:
    for i, b in enumerate(BINS):
        if d <= b:
            return BLUES[i]
    return BLUES[-1]


def pct(x):
    return "n/a" if x is None or x != x else f"{x:.0%}"


def money(v):
    return "No data" if v is None or v != v else f"${v:,.0f}"


def load(name, simplify=None):
    g = gpd.read_file(PROC / f"{name}.geojson")
    if simplify:
        g["geometry"] = g.geometry.simplify(simplify, preserve_topology=True)
    return g


def web_figures() -> None:
    """Web-size copies of the print maps inside docs/ (GitHub Pages serves only docs/)."""
    out = DOCS / "img"
    out.mkdir(exist_ok=True)
    keep = {n.replace(".png", ".jpg") for n, _ in FIGS}
    for old in out.glob("*.jpg"):  # drop copies of maps no longer in the set
        if old.name not in keep:
            old.unlink()
    for name, _ in FIGS:
        im = Image.open(MAPS / name).convert("RGB")
        im.thumbnail((1650, 1650))
        im.save(out / name.replace(".png", ".jpg"), quality=86, optimize=True)


def tract_tip(r) -> str:
    """Short hover text: the tract, its distance and status, who lives there; low-access tracts add the
    reason (people beyond the cutoff), since the USDA rule counts block groups, not the tract centroid."""
    status = "Low access + low income" if r["lila"] else "Low access" if r["low_access"] else "Has access"
    cut = "1 mi town" if r["urban"] else "10 mi rural"
    lines = [
        f"<b>{r['NAMELSAD']}, {r['county']} County</b>",
        *([f"Residents' food-at-home spending {plain_money(r['fah_lo'], r['fah_hi'])} a year (estimate)"]
          if "fah_lo" in r and r["fah_lo"] == r["fah_lo"] else []),
        f"{r['dist_mi']:.1f} mi to nearest grocery &middot; {status}",
        f"<span class='muted'>{int(r['pop']):,} residents &middot; median family income {money(r['med_fam'])}</span>",
    ]
    if r["low_access"]:
        lines.append(f"{int(r['la_pop']):,} ({r['la_share']:.0%}) live beyond the {cut} cutoff")
    if r["veh_flag"]:
        lines.append("USDA no-car flag" + (" (uncertain)" if r["veh_uncert"] else ""))
    lines.append("<span class='muted'>Click for details</span>")
    return "<br>".join(lines)


def tract_popup(r) -> str:
    """Full detail on click, shown in the shared details card (2D and 3D)."""
    status = "Low access + low income" if r["lila"] else "Low access" if r["low_access"] else "Has access"
    rule = "urban, 1 mi cutoff" if r["urban"] else "rural, 10 mi cutoff"
    veh = ""
    if r["veh_flag"]:
        veh = ("<br><span style='white-space:nowrap'><b>USDA vehicle flag</b>" + (":</span> uncertain, the survey "
               "margin of error spans 100" if r["veh_uncert"] else "</span>"))  # QA 79: label and colon together
    return (f"<b>{r['NAMELSAD']}, {r['county']} County</b><br>"
            f"{status} <span class='muted'>({rule})</span><br>"
            f"{r['dist_mi']:.1f} mi to {store_name(r['near_store'])}<br>"
            f"{int(r['pop']):,} residents; {int(r['la_pop']):,} ({r['la_share']:.0%}) live beyond the cutoff<br>"
            f"No-car households: {int(r['nocar_hh']):,}; {int(r['nocar_far']):,} over &frac12; mi from a store{veh}<br>"
            f"Below poverty: {pct(r['pov_rate'])} &middot; Median family income: {money(r['med_fam'])}<br>"
            "<span class='muted'>Low access counts people by block group: at least 500 people, or a third of the "
            "tract, beyond the cutoff.</span>")


def site_card(r) -> str:
    """Details card header for a candidate site: the same card in the 2D map and the 3D view."""
    return f'<h3><span class="chip">{int(r["rank"])}</span>Site #{int(r["rank"])}: {html.escape(r["place"])}</h3>'


def reach_line(r) -> str:
    """Community reach, secondary (Max): one line per card, counted for this site alone."""
    n = int(r["pop_served"])
    what = (f"would bring {n:,} residents now beyond the USDA cutoff to within it"
            f"{f', {int(r.nocar_hh):,} households without a car among them' if int(r['nocar_hh']) else ''}"
            if n else "would bring no one now beyond the USDA cutoff to within it")
    return (f"<p class='reach'><b>Community reach:</b> {what}.</p>"
            "<p class='fine'><span class='only2d-ui'>Dashed ring: 1 mile around the site.</span>"
            "<span class='only3d-ui'>Navy circle: 1 mile around the site.</span></p>")


# --------------------------------------------------------------------------
# Market screen (src/market.py): the sites, scored on estimated demand.
# Every modelled figure is a directional estimate; dollar figures are ranges.
# --------------------------------------------------------------------------

def sig2(v: float) -> float:
    if not v:
        return 0
    import math
    return round(v, 1 - int(math.floor(math.log10(abs(v)))))


def num_range(lo: float, hi: float) -> str:
    a, b = sig2(lo), sig2(hi)
    return f"{a:,.0f}–{b:,.0f}" if a != b else f"about {a:,.0f}"


def signed_range(lo: float, hi: float) -> str:
    f = lambda v: f"{'+' if v >= 0 else '−'}{abs(sig2(v)):,.0f}"
    return f"{f(lo)} to {f(hi)}" if f(lo) != f(hi) else f(lo)


def plain_money(lo: float, hi: float) -> str:
    unit, d = ("billion", 1e9) if hi >= 1e9 else ("million", 1e6)
    a, b = sig2(lo / d), sig2(hi / d)
    return f"${a:g}–{b:g} {unit}"


def market_card(m: dict, n: int) -> str:
    shares = sorted(m["share_b15"].items(), key=lambda kv: -kv[1])
    bar = lambda k, v: (f'<div><span class="who">{html.escape(SHARE_NAME.get(k, k))}{"" if k in SHARE_NAME else " stores"}</span>'
                        f'<span class="bar"><i style="width:{v * 100:.0f}%"></i></span><b>{v:.0%}</b></div>')
    shown = [kv for kv in shares if kv[1] >= 0.0005]
    bars = "".join(bar(k, v) for k, v in shown[:3])
    if len(shown) > 3:
        bars += f'<details><summary>Show all {len(shown)}</summary>{"".join(bar(k, v) for k, v in shown[3:])}</details>'
    cn = m["cannibalization"]
    crow = lambda op: (f"<tr><th scope='row'>{html.escape(op)}</th><td>{pct_range(cn[op]['own'])}</td>"
                       f"<td>{pct_range(cn[op]['comp'])}</td><td>{pct_range(m['from_proposed'])}</td>"
                       f"<td>{plain_money(*cn[op]['others_usd'])}</td></tr>")
    wh = cn[OWN_LEAD]["warehouse"]
    inc_lo = m["agg_inc_3mi"] - m["agg_inc_3mi_moe"]
    inc_hi = m["agg_inc_3mi"] + m["agg_inc_3mi_moe"]
    ap = m.get("approved")
    facts = [("Build order", f"#{m['rank']} of {n} &middot; {TIERS[m['tier']]}"
                             + (f" &middot; {html.escape(m['area'])}" if m.get("area") else "")),
             ("Spending captured if built next", money_text(m["alone_lo"], m["alone_hi"])),
             *([("With the approved projects open", money_text(ap["alone_lo"], ap["alone_hi"])
                 )] if ap else []),
             ("Households expected to shop here", num_range(*m["exp_hh"])),
             ("Within 3 drive miles", f"{m['hh_3mi']:,} households, {plain_money(inc_lo, inc_hi)} income a year"),
             ("Population growth reached", f"{signed_range(*m['growth_reached'])} residents"),
             ("Nearest full grocery store today", f"{m['near_store']}, {m['store_mi']:.1f} mi"),
             ("Picked", "under both model settings (β 1.5 and 2.0)" if m["tier"] == 1 else "under one model setting (β 1.5)")]
    rows = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in facts)
    return (f'<section class="mkt"><h4>Market potential <span class="est">Estimate (directional)</span></h4>'
            f'<dl class="facts">{rows}</dl>'
            f'<h5>Whose shoppers it would draw</h5><div class="draw">{bars}</div>'
            "<h5>Share from own stores, if a chain already here ran it</h5>"
            "<table class='cann'><thead><tr><th scope='col'>Operator</th><th scope='col'>Share from own stores</th>"
            "<th scope='col'>Other operators' stores</th><th scope='col'>Other proposed sites</th>"
            "<th scope='col'>Drawn from other operators ($/yr, est.)</th></tr></thead>"
            f"<tbody>{''.join(crow(op) for op in cn)}</tbody></table>"
            "<p class='fine'>Supermarket-size, not a supercenter. Residents' spending shifted in an uncalibrated "
            "model, not money a store would take in. Don't add these across sites: trade areas overlap.</p>"
            "<details class='fine'><summary>How this is estimated</summary><p>Model estimate. It can run high "
            "(the model can't see trips won from outside the area or online) or low (loyal shoppers switch within "
            "a brand). Treat it as a range, not a bound. "
            f"In the {OWN_LEAD} row the shares don't reach 100%: the rest, {pct_range(wh)}, comes from its "
            f"membership warehouse clubs. With all {n} sites built, {pct_range(m['from_proposed'])} comes from the "
            "other proposed sites.</p></details>"
            "</section>")


TIERS = {i: f"Tier {c}" for i, c in enumerate("ABCDEFGHIJ", 1)}
SHARE_NAME = {"Unbranded in OSM": "Independent or unnamed stores", "Other proposed sites": "Other proposed sites"}
METHOD_LINE = ("Huff store choice over OSM drive distance (shortest path), uncalibrated. Ranges span low and high "
               "spending &times; distance decay &beta; 1.5 and 2.0.")


def money_text(lo: float, hi: float) -> str:
    return market.money_range(lo, hi)
MARKET_SOURCES = ("<p class='src'>Sources: BLS Consumer Expenditure Survey 2025 (Tables 1203 and 1800); ACS 5-year "
                  "2015–19 and 2020–24; Census Vintage 2025 county estimates; OSM drive network and stores. "
                  + METHOD_LINE + "</p>")


# --------------------------------------------------------------------------
# Candidate parcels (src/parcels.py): near the market leaders, a screen, not a deal
# --------------------------------------------------------------------------

PARCEL_STATUS = {"Vacant land": "Vacant land (estimate)", "Underused": "Underused (estimate)", "Improved": "Improved"}
PARCEL_VALUE_NOTE = ("Assessor's appraised land value (county mass appraisal, {year}). Not a sale price or asking "
                     "price. Shortlisted parcels meet size, zoning and traffic screens. This does not mean they are "
                     "for sale, available, or suitable after a site visit.")
PARCEL_SOURCES = ("<p class='src'>Sources: Arkansas GIS Office statewide parcels (county assessor data); Fayetteville, "
                  "Rogers and Bentonville zoning maps; ARDOT HPMS {hy} traffic counts. Owner names and addresses "
                  "are never downloaded.</p>")


def parcel_value(r) -> str:
    v = r["appraised_land_per_acre"]
    if r["value_basis"] == "agricultural use":  # no $ beside market figures (Design N7.5, Research)
        return "Farm use value (not comparable to market land value)"
    if pd.isna(v):
        return "Appraised land value not recorded"
    tot = r.get("appraised_land_total")
    total = f" (${int(tot):,} in all)" if r["parcels"] > 1 and pd.notna(tot) else ""
    return f"Appraised land value ${int(v):,} an acre{total}"


def pid(r) -> str:
    """P# for parcels that pass, L# for lower-traffic options (Design N7.4)."""
    return ("L" if r["list"] == "lower_traffic" else "P") + str(int(r["pick"]))


def parcel_label(r) -> str:
    """One line for a pin tooltip and a screen reader."""
    lower = " (below the 20,000 vehicles a day benchmark)" if r["list"] == "lower_traffic" else ""
    val = parcel_value(r).lower().replace("appraised land value $", "appraised land $")
    return (f"Parcel {pid(r)}: {r['acres']:.1f} acres, {PARCEL_STATUS[r['status']].lower()}, "
            f"{road_txt(r)}{lower}, {val}")


def road_txt(r) -> str:
    return (f"{r['aadt_route']}, about {int(sig2(r['aadt'])):,} vehicles a day" if r["aadt"] > 0
            else "no counted road within 500 ft")


def parcel_card(rank: int, rows: pd.DataFrame, stats: dict, screens: dict) -> str:
    head = ('<section class="mkt pcl"><h4>Candidate parcels <span class="est">Screen, not a deal</span></h4>'
            f"<p class='muted'>Within {screens['search_mi']:g} mile: commercially zoned (where a city publishes no zoning map, a "
            "property class read as commercial from its code), at least "
            f"{screens['min_acres']:g} acres alone or with adjacent parcels, and within {screens['aadt_within_ft']:.0f} "
            f"ft of a road carrying {screens['aadt_min']:,}+ vehicles a day. Highways without driveways don't count.</p>")
    hy = screens["hpms_year"]
    lower = not rows.empty and (rows["list"] == "lower_traffic").all()
    if rows.empty or lower:
        b = stats.get("busiest_road_within_1mi")
        why = (f"The busiest road within reach, {b['road']}, carries about {int(sig2(b['aadt'])):,} vehicles a day "
               f"(ARDOT {hy})." if b else "")
        head += (f"<p><b>No parcel passes the traffic screen.</b> {why} Of "
                 f"{stats['commercially_usable']} commercially usable parcels within 1 mile, none sits on a road "
                 f"that busy.</p>")
        if rows.empty:
            return head + PARCEL_SOURCES.format(hy=hy) + "</section>"
        n = stats.get("lower_traffic_candidates", len(rows))
        head += ('<h5>Lower-traffic options <span class="est">Below the 20,000 vehicles/day benchmark: busiest '
                 f"road within reach &asymp; {int(sig2(b['aadt'])):,}</span></h5>"
                 "<p class='muted'>These pass every other screen. A smaller-format grocer may accept less traffic, "
                 "but fewer passing drivers means the store leans harder on the households nearby. A separate list, "
                 f"not ranked against parcels that pass.{more_txt(n - len(rows), False)}</p>")
    items = []
    for _, r in rows.iterrows():
        val = parcel_value(r)
        ids = r["parcel_ids"].split(" + ")
        size = (f"{r['acres']:.1f} acres" if len(ids) == 1 else
                f"Assemblage: {len(ids)} parcels, {r['acres']:.1f} acres"
                + (" &middot; harder to assemble" if len(ids) >= 4 else ""))
        idtxt = ids[0] if len(ids) == 1 else ", ".join(ids)
        items.append(
            f'<li><button type="button" data-p="{int(r["pick"])}" aria-label="{html.escape(parcel_label(r))}">'
            f'<span class="pchip">{pid(r)}</span><span class="txt"><b>{size} &middot; '
            f'{r["format_fit"]}</b><small>{PARCEL_STATUS[r["status"]]} &middot; {html.escape(road_txt(r))}'
            f'</small><small>{val} &middot; '
            f'{html.escape(r["zoning_or_class"])}</small><small class="pid">{idtxt}</small></span></button></li>')
    n_more = stats["candidates"] - len(rows)
    more = more_txt(n_more, True)
    year = int(rows["appraisal_year"].max())
    order = ("" if lower else "<p class='muted'>Ordered by traffic band (20–25,000, 25–30,000, 30,000+ vehicles a "
             "day), then fewer parcels to combine, then exact traffic, then vacant or underused land first, then "
             f"lower appraised land value. Size fit is by acreage only (estimate).{more}</p>")
    cls = f'plist{" low" if lower else ""}'
    lst = f'<ol class="{cls}">{"".join(items[:3])}</ol>'
    if len(items) > 3:  # phone rows are tall: three, then the rest on request (Design N7.2)
        lst += (f'<details class="pmore"><summary>Show all {len(items)} parcels</summary>'
                f'<ol class="{cls}" start="4">{"".join(items[3:])}</ol></details>')
    return (head + order + lst +
            f"<p class='muted'>{PARCEL_VALUE_NOTE.format(year=year)}</p>" + PARCEL_SOURCES.format(hy=hy) + "</section>")


def more_txt(n: int, passing: bool) -> str:
    if n <= 0:
        return ""
    one = n == 1
    if passing:
        return f" {n} more {'passes' if one else 'pass'} the screens and {'is' if one else 'are'} in the data file."
    return f" {n} more {'is' if one else 'are'} in the data file."


def parcel_parts(s: dict) -> dict:
    """{site rank: (card html, pins)} for the searched sites."""
    pc = s.get("parcels")
    f = OUT / "candidate_parcels.csv"
    if not pc or not f.exists():
        return {}
    df = pd.read_csv(f)
    out = {}
    for rank in pc["sites_searched"]:
        rows = df[(df["site"] == rank) & (df["listed"] == "yes")].sort_values("pick")
        pins = [{"p": int(r["pick"]), "lat": r["lat"], "lon": r["lon"], "t": html.escape(parcel_label(r)),
                 **({"low": 1} if r["list"] == "lower_traffic" else {})}
                for _, r in rows.iterrows()]
        out[rank] = (parcel_card(rank, rows, pc["by_site"][str(rank)], pc["screens"]), pins)
    return out


# --------------------------------------------------------------------------
# Grocery pipeline (src/pipeline.py): projects since 2024, near the sites or not
# --------------------------------------------------------------------------

PIPE_STATUS = {"approved": "Approved", "announced": "Announced, no approval found",
               "land only": "Purchased", "opened": "Opened"}  # land only: the format already says "no announced plan"


def month(d: str) -> str:
    import datetime as dt
    return dt.date.fromisoformat(d).strftime("%b %Y")


def lower1(t: str) -> str:
    return t[:1].lower() + t[1:]


def pipe_status(x: dict) -> str:
    m, v = month(x["status_date"]), x.get("verification") or ""
    if x["status_detail"] == "approved (zoning)":  # planning commission; the council vote is unconfirmed (QA 41)
        return f"Rezoning approved by the planning commission, {m}; council vote unconfirmed"
    if x["status"] == "opened" and "opening date UNVERIFIED" in v:
        return f"Opened (date unconfirmed, reported {m})"
    return f"{PIPE_STATUS[x['status']]}, {m}"


def company(x: dict, short: bool = False) -> str:
    """Who is behind a project: stated as fact only when the sources name it (Design M8.1)."""
    p = x["parent"]
    if "(reported" in p:  # Research: the filings name no grocer (the engineer of record isn't the developer)
        return ("grocer not named; council members said Walmart, unconfirmed" if short
                else "Grocer not named in filings; council members said Walmart (unconfirmed)")
    return f"Company: {p}" if not short else p


def pipe_head(x: dict) -> str:
    return f'{x["format"][:1].upper() + x["format"][1:]} ({html.escape(x["city"])})'


def pipe_card(x: dict) -> str:
    e = html.escape
    src = f'<a href="{e(x["primary_source_url"])}" target="_blank" rel="noopener">Source</a> ({month(x["primary_source_date"])})'
    if x.get("second_source_url"):
        src += f' &middot; <a href="{e(x["second_source_url"])}" target="_blank" rel="noopener">Second source</a>'
    unver = "<br><span class='muted'>Some details are not yet confirmed by a second source.</span>" \
        if "UNVERIFIED" in (x.get("verification") or "") else ""
    loc = ("Location approximate (road intersection)" if x["approximate"] == "yes" else
           "Location from the OpenStreetMap store point" if x["location_precision"].startswith("store point")
           else "Location from the street address")
    if x["status_date"] < "2024":
        unver += "<br><span class='muted'>Opened before 2024; shown for context.</span>"
    return (f'<b>{pipe_head(x)}</b>{pipe_status(x)}<br><span class="muted">{e(company(x))}</span><br>'
            f'{e(x["location"])}<br><span class="muted">{loc}. Nearest candidate site: #{x["nearest_site"]}, '
            f'{x["nearest_site_mi"]:.1f} mi.</span>{unver}<br>{src}')


def pipe_line(x: dict) -> str:
    """One line on a site card: a store project near the site, status and distance together."""
    return (f'<p class="pipe-note"><span class="pdot s-{x["status"].replace(" ", "-")}"></span>Nearby in the grocery '
            f'pipeline: {html.escape(x["format"])} in {html.escape(x["city"])} ({html.escape(company(x, True))}), '
            f'{lower1(pipe_status(x))}, '
            f'{x["nearest_site_mi"]:.1f} mi away{" (approximate location)" if x["approximate"] == "yes" else ""}.</p>')


def pipeline_section(pp: dict, places: dict) -> str:
    if not pp:
        return ""
    by_id = {x["id"]: x for x in pp["projects"]}
    near = "; ".join(f"{html.escape(by_id[n['id']]['city'])}, {n['mi']:.1f} mi from #{n['site']} "
                     f"({lower1(pipe_status(by_id[n['id']]))})" for n in pp["near"])
    far = [x for x in pp["projects"] if x["status"] in ("approved", "announced") and x["nearest_site_mi"] > pp["near_mi"]]
    far_t = "; ".join(f"{html.escape(x['city'])}, {x['nearest_site_mi']:.1f} mi from #{x['nearest_site']} "
                      f"({lower1(pipe_status(x))})" for x in sorted(far, key=lambda x: x["nearest_site_mi"]))
    sv = pp.get("sensitivity")
    bz = (sv or {}).get("business")
    sens = "" if not (sv and bz) else f"""
      <p><b>With the {len(sv['added'])} approved or rezoned projects counted as open stores</b>, {bz['sites_kept']} of
         the {len(bz['top10_after'])} sites hold{
         '' if not bz['dropped'] else ' (' + ', '.join(f'#{d}' for d in bz['dropped']) + ' is replaced by another point)'}.
         Each site's card gives its spending captured if built next with those projects open.</p>"""
    st = pd.read_csv(ROOT / "data" / "raw" / "pipeline" / "grocery_pipeline.csv")["status"]
    n_open, n_land, n_unv = int((st == "opened").sum()), int((st == "land only").sum()), int((st == "unverified").sum())
    return f"""
      <h3>Where grocers are already building</h3>
      <p>Since 2024 I found {len(st)} projects: {pp['store_projects_located']} planned stores with a known location
         (below), {n_open} already open and in the store list, {n_land} land purchase and {n_unv} permit with an
         unconfirmed outcome. <b>{pp['store_projects_near']} of {pp['store_projects_located']}</b> planned stores
         are within {pp['near_mi']:g} miles of a proposed site ({pp['approved_near']} approved or rezoned): {near}. The
         others are farther out: {far_t}. A few projects are a small sample, so a project near a site is consistent
         with the method, not proof of it. The <b>Grocery pipeline</b> map layer shows them all.</p>{sens}
      <p class="src">Projects from city planning decisions and local news, compiled from public documents only;
         links and dates for each are in
         <a href="{REPO}/blob/main/data/raw/pipeline/grocery_pipeline.csv">grocery_pipeline.csv</a>. Locations at a road
         intersection are approximate. A land purchase with no announced plan is shown on the map but not counted.</p>"""


def pct_range(r) -> str:
    a, b = round(r[0] * 100), round(r[1] * 100)
    return f"{a}%" if a == b else f"{a}–{b}%"


OWN_LEAD = "Walmart Inc."  # the largest parent by store count in OSM: the ranking view's own-store column


def short_money(lo: float, hi: float) -> str:
    return plain_money(lo, hi).replace(" million", "M").replace(" billion", "B")


def market_item(m: dict, pc: dict | None = None) -> str:
    return (f'<li><button type="button" data-rank="{m["rank"]}" aria-current="false">'
            f'<span class="chip">{m["rank"]}</span>'
        f'<span class="txt"><b>{html.escape(m["place"])}</b><small>{short_money(m["alone_lo"], m["alone_hi"])} '
            f'a year if built next &middot; {pct_range(m["cannibalization"][OWN_LEAD]["own"])} share from own stores &middot; '
            f'{signed_range(*m["growth_reached"])} residents &middot; {parcel_line(pc, m["rank"])}'
            '</small></span><span class="chev" aria-hidden="true"></span></button></li>')


TITLE = "Where should the next grocery store go in Northwest Arkansas?"
SUBTITLE = "Market potential, competition, buildable land, and the share each site would take from a chain's own stores"


def business_lead(s: dict) -> str:
    """Page lead: the answer, the one table of sites, the method in a few lines and the limits."""
    mk, pc = s.get("market"), s.get("parcels")
    if not mk:
        return ""
    ms = sorted(mk["sites"], key=lambda m: m["rank"])
    n = len(ms)
    tot = plain_money(sum(m["spend_lo"] for m in ms), sum(m["spend_hi"] for m in ms))
    area_of = {r: a["name"] for a in s["site_selection"].get("areas", []) for r in a["ranks"]}
    searched = (pc or {}).get("by_site", {})
    land_ok = sum(1 for v in searched.values() if v["candidates"])
    rows = "".join(
        f"<tr><td>#{m['rank']}</td><td>{html.escape(m['place'])}</td><td>{html.escape(area_of.get(m['rank'], ''))}</td>"
        f"<td>{TIERS[m['tier']]}</td><td>{short_money(m['alone_lo'], m['alone_hi'])}</td>"
        f"<td>{pct_range(m['cannibalization'][OWN_LEAD]['own'])}</td><td>{signed_range(*m['growth_reached'])}</td>"
        f"<td>{parcel_line(pc, m['rank'])}</td></tr>" for m in ms)
    return f"""
      {recommendation(s, n)}
      <h3 id="market-potential">The {n} sites, in build order</h3>
      <div class="tscroll" tabindex="0" role="region" aria-label="The {n} sites, in build order (scrolls sideways)"><table><thead><tr><th>#</th><th>Site</th><th>Area</th><th>Tier</th><th>Spending captured if built next
        (a year, est.)</th><th>Share from own stores if {OWN_LEAD} ran it</th><th>Population growth reached</th>
        <th>Land nearby</th></tr></thead><tbody>{rows}</tbody></table></div>
      <p>The model picks the sites one at a time from {s['site_selection']['candidates_evaluated']:,} points on a
         half-mile grid, each as an independent new store competing with today's stores and with the sites picked
         before it, so #1 is the best next store and the rest follow in build order. {robust_line(s, n)}
         With all {n} built together they capture an estimated {tot} a year (the spending figures add up; the dollar
         amounts drawn from other operators do not). Near the {len(searched)} Tier A sites, a parcel screen looks
         for commercially zoned land of 2.5+ acres within 500 ft of a 20,000-vehicle road: {land_ok} of the
         {len(searched)} have some; the others have only lower-traffic options. Tier B sites were not searched.</p>
      <p class="src">{METHOD_LINE} Spending is residents' food-at-home spending (BLS Consumer Expenditure Survey 2025
         by income), not money a store would take in. Appraised land value is the assessor's, not a price.</p>
      <h3 id="limits">Limits</h3>
      <ul class="limits">
        <li>The Huff model is uncalibrated: store pull and distance decay are assumed, with no foot-traffic data.</li>
        <li>The model is closed: it holds residents' spending fixed, so it can't see new demand, shoppers from
            outside the area or online orders.</li>
        <li>The OpenStreetMap store list isn't verified against company store locators.</li>
        <li>Spending is residents' spending, not store takings; there are no costs, so nothing here says a store
            would be profitable.</li>
      </ul>"""


def parcel_line(pc: dict | None, rank: int) -> str:
    """Best land near a site, in a few words: the parcel screen's outcome."""
    b = (pc or {}).get("by_site", {}).get(str(rank))
    if not b:
        return "land not searched (Tier B)"
    if b["candidates"]:
        return f"{b['candidates']} parcel{'s' if b['candidates'] != 1 else ''} pass{'' if b['candidates'] != 1 else 'es'}"
    return (f"No parcel on a busy road &middot; {b['lower_traffic_candidates']} lower-traffic options"
            if b.get("lower_traffic_candidates") else "no parcel passes")


def market_parts(s: dict, sites) -> dict | None:
    mk = s.get("market")
    if not mk:
        return None
    n = len(mk["sites"])
    extra = sites.set_index("rank")
    for m in mk["sites"]:  # nearest store and robustness come from the site table
        r = extra.loc[m["rank"]]
        near = r["near_store"]
        m["near_store"] = "a store with no name in OSM" if not near or near == "(unnamed)" else html.escape(market.store_label(near))
        m["store_mi"] = float(r["store_mi"])
        m["runs"] = (int(m["runs_selected"]), s["site_selection"]["robustness"]["n_runs"])
    areas = s["site_selection"].get("areas", [])
    area_of = {r: a["name"] for a in areas for r in a["ranks"]}
    sens = (s.get("pipeline") or {}).get("sensitivity", {})
    appr, dropped = sens.get("with_approved", {}), set((sens.get("business") or {}).get("dropped", []))
    for m in mk["sites"]:
        m["area"] = area_of.get(m["rank"], "")
        if str(m["rank"]) in appr:
            m["approved"] = {**appr[str(m["rank"])], "replaced": m["rank"] in dropped}
    cg = mk["growth"]["county_estimates_v2025"]["Both counties"]
    reg = mk["region_food_at_home"]
    tot = plain_money(sum(m["spend_lo"] for m in mk["sites"]), sum(m["spend_hi"] for m in mk["sites"]))
    rb = s["site_selection"]["robustness"]
    kpis = (f'<div class="kpis"><div><b>{tot}</b><span>captured a year by all {n} sites, built together</span>'
            f'<em>Estimate</em></div><div><b>{plain_money(reg["lo"], reg["hi"])}</b><span>residents\' '
            f'food-at-home spending a year</span><em>Estimate</em></div><div><b>+{cg["growth_pct"]:.0%}</b><span>population '
            f'since 2020 (Census estimates to July 2025)</span></div></div>')
    intro = recommendation(s, n) + areas_line(s, n) + (
             "<p><b>Spending captured</b> is the part of area residents' food-at-home spending a Huff store-choice "
             "model assigns to a new store, a year (an estimate, not money a store would take in). The model picks "
             "the sites one at a time, each against today's stores and the sites picked before it, so the numbers "
             "are a build order. It is modeled on the first desk screen a retail real-estate team runs: demand, "
             f"competition, growth and land. {robust_line(s, n)}</p>"
             + store_load_line(s, n) + MARKET_SOURCES)
    items = ""
    n_runs = s["site_selection"]["robustness"]["n_runs"]
    for tier in sorted({m["tier"] for m in mk["sites"]}):  # tiers by stability (Research), rank order within each
        ms = sorted((m for m in mk["sites"] if m["tier"] == tier), key=lambda m: m["rank"])
        if ms:
            runs = "Picked under both model settings" if tier == 1 else "Picked under one model setting"
            span = short_money(min(m["alone_lo"] for m in ms), max(m["alone_hi"] for m in ms))
            sub = runs + (f" &middot; {span} a year if built next" if len(ms) > 1 else "")  # Design N13.5: one line
            # Max: each tier is a visual group (header + a subtle navy accent stepping lighter A -> D); the letter
            # stays in text, so color is never the only cue. Design N12.3: two set lines
            items += (f'<li class="tier" role="presentation" data-tier="{tier}"><b>{TIERS[tier]}</b> &middot; '
                      f'{len(ms)} site{"s" if len(ms) > 1 else ""}<small class=tier-sub>{sub}</small></li>'
                      + "".join(market_item(m, s.get("parcels")).replace("<li>", f'<li data-tier="{tier}">', 1)
                                for m in ms))
    by_rank = {m["rank"]: m for m in mk["sites"]}
    return {"kpis": kpis, "intro": intro, "items": items, "by_rank": by_rank, "n": n}


def robust_line(s: dict, n: int) -> str:
    """Robustness, as it really is (editor's pass): the spending level never changes the picks, only the decay."""
    rb = s["site_selection"]["robustness"]
    both = rb.get("both_decays", rb["stable_sites"])
    lvl = ("" if rb.get("spending_level_changes_picks") else
           " Changing the spending level changes the dollar figures but not the picks.")
    return (f"{both} of the {n} are picked under both model settings for distance decay; the other "
            f"{n - both} under only one (see How I built this).{lvl}")


def recommendation(s: dict, n: int) -> str:
    """The answer to the title question, at the top of the panel."""
    rc = s["site_selection"].get("recommended")
    if not rc:
        return ""
    area = next((a.get("short_name", a["name"]) + " area" for a in s["site_selection"].get("areas", [])
                 if rc["rank"] in a["ranks"]), "")
    why = []
    if rc["first_pick_every_run"]:
        why.append("it is the model's first pick under every assumption")
    if rc["highest_if_built_next"]:
        why.append(f"it captures the most spending if built next ({rc['alone_text']}, estimate)")
    if rc["parcels_pass"]:
        why.append(f"{rc['parcels_pass']} commercially zoned parcels of 2.5+ acres on a 20,000-vehicle road lie within a mile")
    reason = ", ".join(why[:-1]) + (", and " if len(why) > 1 else "") + why[-1] if why else ""
    return (f"<div class='rec'><p class='lede'><b>Recommendation: put the next store at site #{rc['rank']}, "
            f"{html.escape(rc['place'])}</b>{f' ({html.escape(area)})' if area else ''}.</p>"
            f"<p>{reason[:1].upper() + reason[1:]}.</p></div>")


def areas_line(s: dict, n: int) -> str:
    areas = s["site_selection"].get("areas", [])
    if not areas:
        return ""
    sites = {m["rank"]: m for m in s["market"]["sites"]}
    def one(a):
        south = [r for r in a["ranks"] if sites[r]["place"].replace("near ", "") == "Rogers"]
        note = "".join(f"; #{r} sits in Rogers, near Cave Springs, south of the Bentonville cluster" for r in south)
        return f"<b>{html.escape(a['name'])}</b> (#{', '.join(map(str, a['ranks']))}{note})"
    return (f"<p>The {n} sites fall in {len(areas)} opportunity areas: "
            + " and ".join(one(a) for a in areas)
            + ". Sites in the same area are alternative locations, not separate stores. Picks "
            f"are kept at least {s['site_selection'].get('spacing_mi', 1):g} mile apart, a modelling choice that "
            "spreads the trade areas" + spacing_note(s) + ".</p>")


def spacing_note(s: dict) -> str:
    w = s["site_selection"]["robustness"].get("spacing_2mi")
    if not w:
        return ""
    return (f"; at 2 miles apart, {w['sites_kept']} of the 10 stay (#{', #'.join(map(str, w['kept']))}), "
            "and the rest spread out to other points")


def store_load_line(s: dict, n: int) -> str:
    """One line on the store-load sensitivity (penalty-only congestion Huff), from summary["store_load"]."""
    sl = s.get("store_load")
    if not sl:
        return ""
    def says(r):
        if not r["moves_mi"]:
            return f"the same {n} sites are picked"
        mv = ", ".join(f"#{k} moves {v:g} mi" for k, v in sorted(r["moves_mi"].items(), key=lambda kv: int(kv[0])))
        return f"{r['unchanged']} of the {n} sites stay put and {mv}"
    (g1, r1), (g2, r2) = [(g, r) for g, r in sl["runs"].items() if float(g) > 0][:2]
    return ("<p class='muted'><b>Store load:</b> if today's stores with high modelled spending per square foot "
            "lose some pull and the rest are unchanged (a sensitivity test, not fitted to visit data), "
            f"{says(r1)} at a mild setting; at a strong one, {says(r2)}.</p>")


def store_name(name) -> str:
    """OSM stores without a name read as a plain phrase, not "(unnamed)"."""
    return "nearest store (no name in OSM)" if not name or name == "(unnamed)" else html.escape(market.store_label(name))


REPO = "https://github.com/maxhdodson/nwa-retail-access"


def test_count() -> int | None:
    """How many automated tests the build runs, read from pytest's own collection (never typed in)."""
    try:
        out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", str(ROOT / "tests")],
                             capture_output=True, text=True, cwd=ROOT, timeout=300).stdout
        m = re.search(r"(\d+) tests? collected", out)
        return int(m.group(1)) if m else None
    except Exception:
        return None


def how_built(s: dict, osm_date: str, n_tests: int | None) -> str:
    """'How I built this': sources, process, tools. Every number comes from summary.json or the build."""
    t, ss, nc = s["tracts"], s["site_selection"], s.get("network_comparison")
    mk, pc, pp = s.get("market"), s.get("parcels"), s.get("pipeline")
    PD, PUB = "public domain", "public record, no license stated"
    pc_year = ""
    if pc and (OUT / "candidate_parcels.csv").exists():
        pc_year = int(pd.read_csv(OUT / "candidate_parcels.csv")["appraisal_year"].max())
    tests = (f"{n_tests} automated tests run on every build" if n_tests else "Automated tests run on every build")
    road = (f"; the same rules are also checked along the {nc['network_nodes']:,}-node OSM drive network" if nc else "")
    src = [
        ("American Community Survey 2020&ndash;2024, 5-year", "U.S. Census Bureau",
         "https://www.census.gov/programs-surveys/acs", "population, poverty, income, households without a car, with "
         "margins of error" + ("; households by income bracket for spending captured" if mk else ""), PD),
        ("TIGER/Line 2024 + 2020 urban areas", "U.S. Census Bureau",
         "https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html",
         f"{t['units']} tracts, {s['block_groups']['units']} block groups, places, roads, water; urban vs. rural", PD),
        ("2020 Centers of Population", "U.S. Census Bureau",
         "https://www.census.gov/geographies/reference-files/time-series/geo/centers-population.html",
         "where people live inside each tract and block group", PD),
        (f"OpenStreetMap, snapshot {osm_date}", "OpenStreetMap contributors (Overpass API, OSMnx)",
         "https://www.openstreetmap.org/copyright", f"{s['stores']['full_grocery_stores']} full grocery stores and the drive network",
         "ODbL"),
        ("Food Access Research Atlas definitions", "USDA Economic Research Service",
         "https://www.ers.usda.gov/data-products/food-access-research-atlas/documentation",
         "low-access, low-income and vehicle rules (definitions only; no USDA data is used)", PD),
        ("Terrain Tiles (USGS 3DEP in the U.S.)", "Mapzen / AWS Open Data",
         "https://registry.opendata.aws/terrain-tiles/", "elevation for the 3D view", "provider terms"),
    ]
    if mk:  # market lens (src/market.py)
        src += [
            ("Consumer Expenditure Survey 2025, Tables 1203 and 1800", "U.S. Bureau of Labor Statistics",
             "https://www.bls.gov/cex/tables.htm", "food-at-home spending by income (high end of each range) and "
             "the South-region mean (low end): residents' spending for spending captured", PD),
            ("American Community Survey 2015&ndash;2019, 5-year, with the 2020&ndash;2010 tract relationship file",
             "U.S. Census Bureau", "https://www.census.gov/programs-surveys/acs/data/summary-file.html",
             "tract population before 2020, moved onto 2020 tracts: growth reached by each site", PD),
            ("Population estimates, Vintage 2025 (counties)", "U.S. Census Bureau",
             "https://www.census.gov/programs-surveys/popest.html", "county growth from April 2020 to July 2025", PD),
        ]
    if pc:  # candidate parcels (src/parcels.py)
        src += [
            (f"Statewide parcels (CAMP), appraisal year {pc_year}", "Arkansas GIS Office (GeoStor), from county assessors",
             "https://gis.arkansas.gov/", "parcel size, property class and appraised land value; owner and address "
             "fields are never requested", PUB),
            ("Zoning map, current", "City of Fayetteville",
             "https://maps.fayetteville-ar.gov/server/rest/services/Zoning/MapServer/9", "commercial districts for "
             "the parcel screen", "&copy; City of Fayetteville, AR; no license stated"),
            ("Zoning map, current", "City of Rogers",
             "https://gis.rogersar.gov/gis/rest/services/Public/PublicWebServices/MapServer/70",
             "commercial districts for the parcel screen", PUB),
            ("Zoning map, current", "City of Bentonville",
             "https://gis.bentonvillear.com/arcgis/rest/services/Planning/Community_Development23/MapServer/0",
             "commercial districts for the parcel screen (Springdale publishes none)", PUB),
            ("HPMS 2025 annual average daily traffic", "Arkansas Department of Transportation",
             "https://gis.ardot.gov/hosting/rest/services/Hosted/DBO_HPMS_2025/FeatureServer",
             "vehicles a day on roads near each parcel", PUB),
        ]
    if pp:  # grocery pipeline (src/pipeline.py)
        st = pd.read_csv(ROOT / "data" / "raw" / "pipeline" / "grocery_pipeline.csv")["status"]
        n_src, n_store = len(st), int(st.isin(["approved", "announced", "opened"]).sum())
        n_land, n_unv = int((st == "land only").sum()), int((st == "unverified").sum())
        src.append(("Grocery pipeline since 2024, compiled December 2026", "City planning decisions and local news "
                    "(each project's sources linked)", f"{REPO}/blob/main/data/raw/pipeline/grocery_pipeline.csv",
                    f"{n_src} rows ({n_store} store projects announced, approved or opened, {n_land} land purchase, "
                    f"{n_unv} permit with an unconfirmed outcome) and how near our sites they are; placed "
                    "by Census Geocoder and TIGERweb", "facts from public reporting; links only"))
    src_rows = "".join(f'<li><a href="{u}">{n}</a> <span class="muted">&middot; {who}</span><br>{use}'
                       f' <span class="muted">&middot; {lic}</span></li>' for n, who, u, use, lic in src)
    steps = [
        ("Question", "Where should the next full grocery store go in Benton and Washington counties: which sites "
                     "capture the most residents' grocery spending, against today's competition, with buildable "
                     "land nearby?"),
        ("Data", "Keyless public downloads only, cached with their URLs and dates in a manifest."),
        ("Spending", "Households by income bracket (ACS) times BLS food-at-home spending by income, per block group."),
        ("Site selection", f"A greedy maximum-capture model over {ss['candidates_evaluated']:,} grid points picks "
                           "10 sites one at a time, each competing with today's stores and the sites picked before "
                           "it: " + METHOD_LINE.replace("&times;", "x").replace("&beta;", "β")
                           + " The two model settings are distance decay β 1.5 and 2.0: Tier A sites are picked "
                           "under both, Tier B only at 1.5."),
        ("Competition", "Whose shoppers each site would draw, by parent company, and the share from a chain's own "
                        "stores if it ran the site."),
        *([("Parcel screen", "Around the Tier A sites: commercially zoned land of 2.5+ acres (alone or as an "
                              "assemblage) within 500 ft of a 20,000-vehicle road, ranked by traffic band, then "
                              "parcels to combine. Owner fields are never downloaded; appraised value is not a price.")]
          if pc else []),
        *([("Pipeline", "Grocery projects since 2024 from planning decisions and local news, and the selection "
                        "rerun with the approved ones open.")] if pp else []),
        ("Community reach", "Context only: straight-line distance from where people live to the nearest store, like "
                            f"the USDA, with its low-access, low-income and vehicle rules{road}."),
        ("Maps", "This Leaflet map (folium), four 300 dpi print maps (matplotlib) and a custom WebGL 3D view."),
        ("Checks", f"{tests}: the Huff model sums exactly, populations reconcile to ACS county totals, and the "
                   "headline numbers on this page and in the README must match the analysis output."),
    ]
    step_rows = "".join(f"<li><b>{h}.</b> {b}</li>" for h, b in steps)
    return f"""
      <details class="how" id="how-i-built-this" open>
        <summary><h3>How I built this</h3></summary>
        <div class="how-grid">
          <div><h4>Data sources</h4><ul class="how-src">{src_rows}</ul>
            <p class="src">Licenses: Census, BLS and USDA material is public domain; OSM data &copy; OpenStreetMap
               contributors, ODbL; Arkansas GIS Office parcels, city zoning maps and ARDOT traffic counts are public
               records with no license stated, used here only as a derived shortlist; terrain tiles under their
               providers' terms; code MIT.</p></div>
          <div><h4>Process</h4><ol class="how-steps">{step_rows}</ol>
            <h4>Tools</h4><p>Python, GeoPandas, OSMnx, NetworkX, matplotlib, Leaflet via folium, WebGL, GitHub Pages.</p>
            <h4>Built with</h4><p>Built with AI coding agents (Claude Code). The analysis was re-derived from the
               raw data in a separate review, and automated tests check the headline numbers on every build.</p></div>
        </div>
        <p class="how-links"><a href="{REPO}">Code on GitHub</a> &middot; <a href="{REPO}#method">Method</a> &middot;
           <a href="{REPO}#limits">Limits</a> &middot; <a href="{REPO}#run-it">Rebuild everything with one command</a>
           (<code>python build.py</code>)</p>
      </details>"""


def scene_is_real() -> bool:
    """Offer the 3D view only when its module and a scene built from this project's export exist,
    not the renderer's placeholder values."""
    import gzip
    import struct
    scene = DOCS / "3d" / "data" / "scene.bin.gz"
    if not (DOCS / "3d" / "app.js").exists() or not scene.exists():
        return False
    raw = gzip.decompress(scene.read_bytes())
    if raw[:4] != b"NWA3":
        return False
    (n,) = struct.unpack("<I", raw[4:8])
    return not json.loads(raw[8:8 + n]).get("meta", {}).get("placeholder", True)


def main() -> Path:
    DOCS.mkdir(exist_ok=True)
    web_figures()
    s = json.loads((ROOT / "outputs" / "summary.json").read_text())
    t, ss = s["tracts"], s["site_selection"]
    # Absolute page URL for link previews (Open Graph needs full URLs): the published address unless
    # SITE_URL overrides it
    site = site_url()
    og_url_tags = (f'<meta property="og:url" content="{site}">'
                   f'<meta property="og:image" content="{site}og-image.jpg">'
                   '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
                   ) if site else ""
    nc = s.get("network_comparison")
    kpi_road = (f"<em>{nc['pop_beyond_cutoff_drive']:,} by road</em>" if nc else "")
    drive_p = (f"<p>On real roads the gap is wider: driving distance is a median {nc['median_drive_to_straight_ratio']:.2f} "
               f"times the straight line, and the same USDA rules applied to driving distance flag "
               f"{nc['low_access_units_drive']} tracts instead of {t['low_access_units']}.</p>") if nc else ""
    tracts = load("tracts_access", 0.0004)
    bgs = load("blockgroups_access", 0.0003)
    stores = load("grocery_stores")
    sites = load("candidate_sites").sort_values("rank")
    counties = load("counties", 0.0005)
    places = gpd.read_file(RAW / "tiger" / "tl_2024_05_place.zip").to_crs("EPSG:4326")
    places = places[places["NAME"].isin(CITIES) & (places["LSAD"] == "25")]
    tracts["tip"] = tracts.apply(tract_tip, axis=1)
    # the area hover tip is short (Max: no big pop-ups trailing the mouse); a click opens the full details
    tracts["tip"] = tracts.apply(lambda r: (  # Design N14.1: three short lines
        f"<b>{r['NAMELSAD'].replace('Census Tract', 'Tract')}, {r['county']} Co.</b><br>"
        + (f"Spending {short_money(r['fah_lo'], r['fah_hi'])} a year (est.)<br>" if r["fah_lo"] == r["fah_lo"] else "")
        + "<span class='muted'>Click for details</span>"), axis=1)
    tracts["pop_html"] = tracts.apply(tract_popup, axis=1)

    m = folium.Map(location=[36.21, -94.18], zoom_start=10, tiles=None, control_scale=False,
                   zoom_control=False, min_zoom=8, max_bounds=True, zoomSnap=0.25, zoomDelta=0.5,
                   min_lat=35.2, max_lat=37.0, min_lon=-95.4, max_lon=-93.0)
    # Standard OpenStreetMap tiles: keyless, used within the OSM tile policy
    # (light traffic, attribution shown), shown in grayscale via CSS so the
    # data colors carry the meaning. City names are drawn as our own labels
    # above the data so they stay readable.
    folium.TileLayer("OpenStreetMap", name="Basemap (OpenStreetMap, gray)", className="gray-tiles",
                     attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> '
                          'contributors').add_to(m)
    folium.map.CustomPane("labels", z_index=450, pointer_events=False).add_to(m)

    # Base (Master, Design R1): residents' food-at-home spending per square mile, the market; 5 quantile classes
    tracts["geoid"] = tracts["GEOID"]
    full = load("tracts_access").set_index("GEOID").loc[tracts["GEOID"]]  # areas from the unsimplified shapes
    cls, _, SPEND_LABELS = market.spend_classes(full)
    tracts["spend_cls"] = cls
    tract_layer = folium.GeoJson(
        tracts[["geoid", "tip", "pop_html", "spend_cls", "geometry"]],
        name="Food-at-home spending per sq mi (estimate)",
        style_function=lambda f: {"fillColor": BLUES[f["properties"]["spend_cls"]], "fillOpacity": 0.8,
                                  "color": "white", "weight": 0.5},
        highlight_function=lambda f: {"weight": 3, "color": BLUE},
    )  # hover tip: delayed, in the page script (areaTips)
    tract_layer.add_to(m)

    # Community reach, off by default: distance to a store in a grey ramp (never the spending blue), with the USDA
    # low-access outlines and the low access + low income hatch in the same layer
    reach = folium.FeatureGroup(name="Community reach: miles to nearest grocery store", show=False)
    folium.GeoJson(
        tracts[["dist_mi", "low_access", "geometry"]], interactive=False,
        style_function=lambda f: {
            "fillColor": GREYS[BINS_IDX(f["properties"]["dist_mi"])], "fillOpacity": 0.6,
            "color": NAVY if f["properties"]["low_access"] else "white",
            "weight": 2.0 if f["properties"]["low_access"] else 0.4},
    ).add_to(reach)
    folium.GeoJson(  # the same diagonal hatch as print map 2 (an SVG pattern, see #lila-hatch)
        tracts.loc[tracts["lila"], ["geometry"]], interactive=False,
        style_function=lambda f: {"fillColor": "url(#lila-hatch)", "fillOpacity": 1, "stroke": False},
    ).add_to(reach)
    reach.add_to(m)

    la = bgs[bgs["beyond"]].copy()
    la["tip"] = la.apply(lambda r: f"<b>{r['dist_mi']:.1f} mi to {store_name(r['near_store'])}</b><br>"
                                   f"Block group {r['GEOID'][-1]}, tract {int(r['GEOID'][5:9])}.{r['GEOID'][9:11]}, "
                                   f"{r['county']} County<br>{int(r['pop']):,} residents beyond the cutoff; "
                                   f"{int(r['nocar_hh']):,} no-car households", axis=1)
    bg_layer = folium.GeoJson(
        la[["tip", "geometry"]], name="Block groups beyond the cutoff (detail)", show=False,
        style_function=lambda f: {"fillColor": "#A8CDEF", "fillOpacity": 0.7, "color": NAVY, "weight": 0.8},
    )  # hover tip: delayed, in the page script (areaTips)
    bg_layer.add_to(m)

    folium.GeoJson(counties, name="County boundaries", interactive=False,
                   style_function=lambda f: {"fill": False, "color": COUNTY, "weight": 1}).add_to(m)

    fg = folium.FeatureGroup(name="Grocery stores (OpenStreetMap)")
    for _, r in stores.iterrows():
        where = r["city"] or ("" if r["in_study"] else "outside the two counties")
        folium.CircleMarker([r.geometry.y, r.geometry.x], radius=4, color="white", weight=1.5,
                            fill=True, fill_color=STORE, fill_opacity=1,
                            tooltip=f"<b>{store_name(r['name']).replace('nearest store (no name in OSM)', 'Store (no name in OSM)')}</b><br>{str(r['store_type']).capitalize()}"
                                    + (f"<br>{html.escape(where)}" if where else "")).add_to(fg)
    fg.add_to(m)

    # Candidate sites are drawn by the page script (web_shell.JS) from this list, so the 2D map, the 3D view,
    # the sites list and the details card share one source
    assert list(sites["rank"]) == list(range(1, len(sites) + 1)), "site ranks must run 1..N"
    mp = market_parts(s, sites)
    site_js = [{"rank": int(r["rank"]), "place": html.escape(r["place"]), "lat": round(r.geometry.y, 5),
                "lon": round(r.geometry.x, 5), "reach": f"{int(r['pop_served']):,}", "card": site_card(r)}
               for _, r in sites.iterrows()]
    pp = s.get("pipeline")
    pipe_js = [{"id": x["id"], "lat": x["lat"], "lon": x["lon"], "st": x["status"].replace(" ", "-"),
                "tip": html.escape(f"{x['format'][:1].upper() + x['format'][1:]}, {x['city']}: {lower1(pipe_status(x))}"
                                   + (" (approximate location)" if x["approximate"] == "yes" else "")),
                "card": pipe_card(x)} for x in (pp["projects"] if pp else [])]
    if pp:  # one line on a site's card for each store project near it
        by_id = {x["id"]: x for x in pp["projects"]}
        for n in pp["near"]:
            site_js[n["site"] - 1]["card"] += pipe_line(by_id[n["id"]])
    bz = ((pp or {}).get("sensitivity") or {}).get("business") or {}
    for d in bz.get("dropped", []):  # Research: say it on the card an analyst would open first
        site_js[d - 1]["card"] += ("<p class='pipe-note'><b>Replaced if approved projects open:</b> counting the "
                                   "approved or rezoned store projects as open, the model picks a different "
                                   "site instead of this one.</p>")
    if mp:
        rows_by = sites.set_index("rank")
        for j in site_js:
            mr = mp["by_rank"][j["rank"]]  # (m is the folium map)
            # card: header, market screen, community reach (one line), then nearby store projects and parcels
            head, _, pipes = j["card"].partition("</h3>")
            j.update({"spend": mr["spend_text"],
                      "card": head + "</h3>" + market_card(mr, mp["n"]) + reach_line(rows_by.loc[j["rank"]]) + pipes})
        for rank, (pcard, pins) in parcel_parts(s).items():
            j = site_js[rank - 1]
            j["card"] += pcard
            if pins:
                j["parcels"] = pins

    for _, r in places.iterrows():
        p = r.geometry.representative_point()
        dx, dy = LABEL_NUDGE_PX.get(r["NAME"], (0, 0))
        folium.Marker([p.y, p.x], pane="labels", interactive=False,
                      icon=folium.DivIcon(html=f'<div class="city">{r["NAME"]}</div>', icon_size=(120, 16),
                                          icon_anchor=(60 - dx, 8 - dy))).add_to(m)

    lc = folium.LayerControl(collapsed=True, position="topright")
    lc.add_to(m)
    minx, miny, maxx, maxy = counties.total_bounds
    # no folium fit_bounds: the page script fits the counties itself, without animation, so a deep link's
    # jump to a site isn't undone by a queued zoom animation

    legend_rows = "".join(f'<div><span class="sw" style="background:{c}"></span>{l}</div>'
                          for c, l in zip(BLUES, LABELS))
    has3d = scene_is_real()
    figs = "".join(f'<a href="img/{n.replace(".png", ".jpg")}"><img src="img/{n.replace(".png", ".jpg")}" '
                   f'alt="{alt}" loading="lazy"></a>' for n, alt in FIGS)
    osm_date = json.loads((RAW / "MANIFEST.json").read_text())["osm/overpass_grocery_nwa.json"]["downloaded"]
    how = how_built(s, osm_date, test_count())
    spend_rows = "".join(f'<div><span class="sw" style="background:{c}"></span>{l}</div>' for c, l in zip(BLUES, SPEND_LABELS))
    grey_rows = "".join(f'<div><span class="sw" style="background:{c}"></span>{l}</div>' for c, l in zip(GREYS, LABELS))
    legend = (f'<div class="ramp2d"><b>Food-at-home spending per sq mi, a year (estimate)</b>{spend_rows}</div><div class="extra3d"></div>'
              f'<div class="only2d-ui reach-leg"><b>Miles to nearest grocery store (context)</b>'
              '<span class="muted">Community reach layer, off by default: turn it on in the map\'s layers.</span>'
              f'{grey_rows}<div><span class="sw" style="background:#fff;border:2px solid {NAVY}"></span>Low-access tract (USDA)</div>'
              f'<div><span class="sw" style="border:2px solid {NAVY};background:repeating-linear-gradient(135deg,{LILA} 0 1.2px,#fff 1.2px 4.5px)"></span>Low access + low income</div></div>'
              '<div><span class="dot"></span>Grocery store (OpenStreetMap)*</div>'
              '<div class="only2d-ui"><span class="pin"></span>Proposed site, numbered in build order</div>'
              + ('<div class="pipe-leg"><b>Grocery pipeline, since 2024</b><span><i class="pdot s-approved"></i>'
                 'Approved</span><span><i class="pdot s-announced"></i>Announced, no approval found</span><span><i '
                 'class="pdot s-land-only"></i>Land purchase, no announced plan</span><span><i class="pdot s-opened">'
                 '</i>Opened</span></div>' if s.get("pipeline") else "")
              + '<div class="muted" style="font-size:11px;margin-top:3px">*Includes stores just outside the counties.</div>')
    assert mp, "the page needs the market screen (outputs/summary.json market)"
    shell = web_shell.panel_html(kpis=mp["kpis"], intro=mp["intro"], legend=legend, switch=has3d, title=TITLE,
                                 n_sites=len(sites), market_items=mp["items"])
    page = f"""
    <style>
      :root{{--navy:{NAVY};--blue:{BLUE};--blue-press:#0062B4;--sun:{SUN};--ink:{INK};--gray2:{GRAY2};
             --hair:rgba(0,0,0,.10);--fill:#F5F5F7;--ease:cubic-bezier(.25,.1,.25,1);
             --text:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;
             --display:-apple-system,"SF Pro Display","Segoe UI Variable Display","Segoe UI",system-ui,sans-serif}}
      html,body{{height:auto!important;overflow:auto!important;position:static!important}}
      body{{margin:0;font:14px/1.5 var(--text);color:var(--navy);background:#fff;-webkit-font-smoothing:antialiased}}
      a{{color:var(--blue);text-decoration:none}} a:hover{{color:var(--blue-press);text-decoration:underline}}
      :focus-visible{{outline:2px solid var(--blue);outline-offset:2px}}
      path.leaflet-interactive:focus{{outline:none}}  /* no browser ring around a clicked tract */
      .folium-map{{position:absolute!important;inset:0;z-index:0;height:100%!important;width:100%!important;font-family:var(--text)}}
      .gray-tiles{{filter:grayscale(1) brightness(1.05) contrast(.92)}}
      .site-icon{{background:none;border:0}}
      .site-pin{{width:26px;height:26px;border-radius:50%;background:var(--sun);color:var(--navy);box-sizing:border-box;
                 font:700 12px/22px var(--text);font-variant-numeric:tabular-nums;text-align:center;
                 border:2px solid var(--navy);box-shadow:0 0 0 1.5px #fff,0 1px 3px rgba(4,30,66,.3);
                 transition:transform .2s var(--ease),box-shadow .2s var(--ease)}}
      .site-icon:hover .site-pin{{transform:scale(1.15);box-shadow:0 0 0 1.5px #fff,0 4px 12px rgba(4,30,66,.25)}}
      .city{{font:600 12px/16px var(--text);color:var(--navy);text-align:center;white-space:nowrap;
             text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff,0 0 3px #fff}}
      /* frosted light panels: info panel, legend, layer list, tooltips */
      .panel,.leaflet-control-layers,.leaflet-tooltip{{
        background:rgba(255,255,255,.96);color:var(--navy);border:1px solid rgba(0,0,0,.08);border-radius:14px;
        box-shadow:0 1px 2px rgba(4,30,66,.06),0 8px 28px rgba(4,30,66,.12)}}
      @supports ((-webkit-backdrop-filter:blur(1px)) or (backdrop-filter:blur(1px))){{
        .panel,.leaflet-control-layers{{background:rgba(255,255,255,.78);
          -webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px)}}}}
      /* tooltips float over dark tracts, so they stay near-opaque for legible grey text */
      .leaflet-tooltip{{font:13px/1.45 var(--text);padding:8px 12px;width:max-content;max-width:min(360px,80vw);
                        background:rgba(255,255,255,.94);
                        white-space:normal;font-variant-numeric:tabular-nums}}
      .leaflet-tooltip-left:before,.leaflet-tooltip-right:before,.leaflet-tooltip-top:before,.leaflet-tooltip-bottom:before{{display:none}}
      .muted{{color:var(--gray2)}}
      /* the map (z 0, with Leaflet's own panes and controls inside) sits under the panels and the switch */
      .panel{{position:absolute;z-index:640;padding:14px 16px}}
      .leaflet-tooltip{{opacity:1!important}}
      .chip{{display:inline-block;width:22px;height:22px;border-radius:50%;background:var(--sun);color:var(--navy);
             border:2px solid var(--navy);box-sizing:border-box;font:700 11px/18px var(--text);text-align:center;
             font-variant-numeric:tabular-nums}}
      .kpis{{flex:none;display:flex;gap:6px;margin:12px -6px 0;padding:6px;background:var(--fill);border-radius:18px}}
      .kpis div{{flex:1;min-width:0;background:#fff;border-radius:12px;padding:8px 9px}}
      .kpis b{{display:block;font:700 19px/1.1 var(--display);letter-spacing:-.02em;color:var(--navy);
               font-variant-numeric:tabular-nums}}
      .kpis em{{display:block;font-style:normal;font-size:11px;color:var(--gray2);margin-top:2px}}
      .kpis span{{display:block;font-size:11.5px;line-height:1.3;color:var(--gray2);margin-top:3px}}
      .legend .sw{{display:inline-block;width:16px;height:11px;margin-right:7px;vertical-align:middle;border-radius:3px;
                   border:1px solid rgba(0,0,0,.10);box-sizing:border-box}}
      .legend .dot{{display:inline-block;width:9px;height:9px;border-radius:50%;background:{STORE};margin:0 10px 0 3px;
                    box-shadow:0 0 0 1.5px #fff}}
      .legend .pin{{display:inline-block;width:12px;height:12px;border-radius:50%;background:var(--sun);
                    border:2px solid var(--navy);box-sizing:border-box;margin:0 7px 0 2px;vertical-align:-1px}}
      .legend b{{display:block;margin-bottom:5px;font-weight:600;font-size:13px;color:var(--navy)}}
      .legend div{{line-height:1.7}}
      /* controls: white rounded zoom stack, iOS-style layer switches */
      .leaflet-bar{{border:1px solid rgba(0,0,0,.08)!important;border-radius:12px!important;overflow:hidden;
                    box-shadow:0 1px 2px rgba(4,30,66,.06),0 8px 28px rgba(4,30,66,.12)!important}}
      .leaflet-bar a{{width:36px!important;height:36px!important;line-height:36px!important;color:var(--navy)!important;
                      border-bottom:1px solid var(--hair)!important;font:500 18px/36px var(--text)!important;
                      transition:background .15s var(--ease)}}
      .leaflet-bar a:last-child{{border-bottom:0!important}} .leaflet-bar a:hover{{background:var(--fill)!important}}
      .leaflet-control-layers-toggle{{border-radius:14px}}
      .leaflet-control-layers-expanded{{padding:12px 14px;font:13px/1.4 var(--text)}}
      .leaflet-control-layers label{{display:block;margin:4px 0}}
      .leaflet-control-layers-separator{{border-top:1px solid var(--hair)}}
      .leaflet-control-layers input[type=checkbox]{{appearance:none;-webkit-appearance:none;width:30px;height:18px;
        border-radius:9px;background:#D2D2D7;position:relative;vertical-align:-4px;margin:0 8px 0 0;cursor:pointer;
        transition:background .2s var(--ease)}}
      .leaflet-control-layers input[type=checkbox]::after{{content:"";position:absolute;top:2px;left:2px;width:14px;
        height:14px;border-radius:50%;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.25);transition:transform .2s var(--ease)}}
      .leaflet-control-layers input[type=checkbox]:checked{{background:var(--blue)}}
      .leaflet-control-layers input[type=checkbox]:checked::after{{transform:translateX(12px)}}
      .leaflet-control-layers input[type=radio]{{accent-color:var(--blue)}}
      .leaflet-control-scale-line{{border-color:var(--navy);color:var(--ink);background:rgba(255,255,255,.8)}}
      .leaflet-tooltip-pane > *{{animation:rise .25s var(--ease)}}
      @keyframes rise{{from{{opacity:0;translate:0 4px}}to{{opacity:1;translate:0 0}}}}
      main{{max-width:880px;margin:0 auto;padding:28px 18px 48px}}
      main h2{{font:700 26px/1.15 var(--display);letter-spacing:-.02em;margin:6px 0 10px}}
      main h3{{font:600 18px/1.25 var(--display);margin:28px 0 8px}}
      main p{{color:#1D1D1F}}
      main table{{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}}
      main th,main td{{padding:7px 8px;border-bottom:1px solid var(--hair);text-align:right}}
      main th:nth-child(2),main td:nth-child(2){{text-align:left}} main th{{font-weight:600;color:var(--gray2)}}
      main td:first-child{{font-weight:600;color:var(--navy)}}
      .figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}}
      .figs img{{width:100%;display:block;border-radius:14px;box-shadow:0 1px 2px rgba(4,30,66,.06),0 8px 28px rgba(4,30,66,.10);
                 transition:transform .2s var(--ease)}}
      .figs a:hover img{{transform:translateY(-2px)}}
      .src{{font-size:12px;color:var(--gray2)!important}}
      main .tscroll{{overflow-x:auto;max-width:100%;-webkit-overflow-scrolling:touch}}
      @media (max-width:600px){{main .tscroll{{-webkit-mask-image:linear-gradient(90deg,#000 88%,transparent);mask-image:linear-gradient(90deg,#000 88%,transparent)}}
        main .tscroll table{{min-width:560px}}}}
      main .rec{{margin:4px 0 14px;padding:14px 16px;background:var(--fill);border-radius:14px}}
      main .rec p{{margin:0 0 4px}} .limits{{margin:0;padding-left:18px;font-size:14px}} .limits li{{margin:0 0 6px}}
      .how{{margin:36px 0 18px;padding:22px 24px;background:var(--fill);border-radius:18px}}
      .how summary{{list-style:none;cursor:pointer}} .how summary::-webkit-details-marker{{display:none}}
      .how summary h3{{display:inline;margin:0;font:700 26px/1.15 var(--display);letter-spacing:-.02em}}
      .how summary h3::after{{content:"";display:inline-block;width:7px;height:7px;margin:0 0 3px 10px;
        border-right:2px solid var(--gray2);border-bottom:2px solid var(--gray2);transform:rotate(45deg);
        transition:transform .2s var(--ease)}}
      .how:not([open]) summary h3::after{{transform:rotate(-45deg)}}
      .how-grid{{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:14px}}
      .how h4{{font:600 13px/1.3 var(--text);color:var(--gray2);margin:14px 0 6px;letter-spacing:.01em}}
      .how h4:first-child{{margin-top:0}}
      .how ul,.how ol{{margin:0;padding-left:18px;font-size:13.5px}} .how li{{margin:0 0 8px}}
      .how p{{font-size:13.5px;margin:0}} .how-src{{list-style:none;padding-left:0!important}}
      .how-links{{margin-top:16px!important;padding-top:12px;border-top:1px solid var(--hair)}}
      .how code{{color:var(--navy);background:#E8E8ED;border-radius:6px;padding:1px 6px;
                 font:12.5px ui-monospace,"SF Mono","Cascadia Mono",Consolas,monospace}}
      @media (max-width:640px){{
        main{{padding:20px 16px 40px}}
        .how{{padding:16px}} .how-grid{{grid-template-columns:1fr;gap:4px}}
        main table{{font-size:12px}} main th,main td{{padding:5px 4px}}
      }}
      {web_shell.CSS}
      @media (prefers-reduced-motion:reduce){{
        *,*::before,*::after{{transition:none!important;animation:none!important}}
        .site-icon:hover .site-pin{{transform:none}}
      }}
    </style>
    <svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
      <pattern id="lila-hatch" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)">
        <rect width="1.2" height="6" fill="{LILA}"/></pattern></defs></svg>
    {shell}
    <main>
      <h2>What the map shows</h2>
      {business_lead(s)}
      {pipeline_section(s.get("pipeline"), {})}
      <h3 id="community-reach">Community reach (context)</h3>
      <p>The U.S. Department of Agriculture counts people as having low access to a grocery store when they live
         more than 1 mile from one in a town, or more than 10 miles in the country. Measured from where people live
         (each tract's population-weighted centroid) to the nearest of {s['stores']['full_grocery_stores']} full grocery
         stores mapped in OpenStreetMap, half of residents in the two counties live within
         {t['median_dist_mi_pop_weighted']:.1f} miles of one. <b>{t['pop_beyond_cutoff']:,}</b> residents
         ({t['pop_beyond_cutoff_share']:.1%}) live beyond that cutoff, and <b>{t['low_access_units']} of {t['units']}</b>
         census tracts are low access by the USDA rule ({t['lila_units']} also low income, with {t['lila_pop']:,}
         residents).</p>
      <p>This is context, not a factor in the ranking. It can still matter to a site team: the federal
         <a href="https://www.investinginfood.com/">Healthy Food Financing Initiative</a> offers grants and loans for
         grocery stores in underserved areas, using the USDA's low-income, low-access tracts to decide eligibility.</p>
      <p>Together the {len(sites)} sites would bring <b>{ss['top10_pop_served']:,}</b> residents who now live beyond the
         cutoff within it. The <b>Community reach</b> and <b>Block groups beyond the cutoff</b> map layers show where
         they live.</p>
      {drive_p}
      <h3>Print maps</h3>
      <div class="figs">{figs}</div>
      {how}
      <p class="src">Public data: Census ACS, BLS Consumer Expenditure Survey, OpenStreetMap (&copy; OpenStreetMap
         contributors, ODbL), Arkansas parcels and city zoning, ARDOT traffic counts; terrain in the 3D view from
         Mapzen Terrain Tiles (USGS 3DEP). Store data is volunteer-mapped and may be incomplete. Analysis and maps by
         Max Dodson.</p>
    </main>""" + (web_shell.JS
                  .replace("__MAP__", m.get_name()).replace("__TRACTS__", tract_layer.get_name())
                  .replace("__AREAS__", f"[{tract_layer.get_name()}, {bg_layer.get_name()}, {fg.get_name()}]")
                  .replace("__LC__", lc.get_name()).replace("__HAS3D__", "true" if has3d else "false")
                  .replace("__SITES__", json.dumps(site_js, separators=(",", ":")).replace("</", "<\\/"))
                  .replace("__PIPE__", json.dumps(pipe_js, separators=(",", ":")).replace("</", "<\\/"))
                  .replace("__BOUNDS__", json.dumps([[round(miny, 5), round(minx, 5)], [round(maxy, 5), round(maxx, 5)]]))
                  .replace("__NAVY__", NAVY).replace("__BLUE__", BLUE)
                  .replace("__HELP2D__", json.dumps(web_shell.HELP_2D)).replace("__HELP2DT__", json.dumps(web_shell.HELP_2D_TOUCH))
                  .replace("__HELP3D__", json.dumps(web_shell.HELP_3D)))
    m.get_root().html.add_child(Element(page))
    m.get_root().header.add_child(Element(
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{TITLE}</title>"
        f'<meta property="og:title" content="{TITLE}">'
        f'<meta name="description" content="{SUBTITLE}: 10 proposed grocery sites, in build order, in Benton and Washington counties, '
        'Arkansas. Directional estimates from public data.">'
        f'<meta property="og:description" content="{SUBTITLE}: 10 proposed grocery sites in Benton and Washington '
        'counties, Arkansas. Directional estimates from public data.">'
        + og_url_tags +
        '<meta name="twitter:card" content="summary_large_image">'
        '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 16 16%27%3E'
        '%3Ccircle cx=%278%27 cy=%278%27 r=%276%27 fill=%27%23FFC220%27 stroke=%27%23041E42%27 stroke-width=%272%27/%3E%3C/svg%3E">'))
    out = DOCS / "index.html"
    m.save(str(out))
    # folium names every element with a random uuid; renumber them so rebuilds diff cleanly
    text, ids = out.read_text(encoding="utf-8"), {}
    text = re.sub(r"_[0-9a-f]{32}(?![0-9a-f])", lambda mo: ids.setdefault(mo.group(0), f"_{len(ids):04d}"), text)
    out.write_text(text, encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    print(main())
