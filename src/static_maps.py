"""Print-quality static maps (PNG, 11 x 8.5 in at 300 dpi) with title, legend,
north arrow, scale bar, locator inset and source note. Style follows the
project's map style guide v2 (single-hue blue ramps; yellow, navy-ringed candidate sites).
The set leads with the market: 01 market potential, 02 the 10 sites, 03 competition, 04 community reach.
Every number printed on a map is read from outputs/summary.json."""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.legend_handler import HandlerPatch
from matplotlib.patches import FancyBboxPatch, Patch, Polygon, Rectangle

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
MAPS = ROOT / "maps"
PROJ = "EPSG:3433"  # NAD83 / Arkansas North (US survey feet)
FT_PER_MI = 5280

# System fonts only (no vendored font files): Segoe UI ships with Windows, where the maps are built.
plt.rcParams["font.family"] = ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"]
import logging  # noqa: E402
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)  # quiet about the absent fallbacks

# Map style v2 tokens
NAVY, BLUE, SUN = "#041E42", "#0071CE", "#FFC220"
INK, GRAY2, HAIR = "#1D1D1F", "#6E6E73", "#D2D2D7"
INK2 = MUTED = GRAY2
STORE = INK
BLUES = ["#E8F1FA", "#A8CDEF", "#4F9BDB", "#0A63B8", "#062A5C"]
DIST_BINS = [0, 0.5, 1, 2, 5, 99]
DIST_LABELS = ["Under 0.5", "0.5 to 1", "1 to 2", "2 to 5", "5 or more"]
WATER, SHORE, ROAD, COUNTY = "#D9D9DE", "#AEAEB2", "#AEAEB2", "#6E6E73"
ACCESS_OK, LOW_ACCESS, LILA_HATCH, VEH = "#F2F2F4", "#A8CDEF", "#062A5C", NAVY
HALO = [pe.withStroke(linewidth=2.6, foreground="white")]
# Hand-placed city labels (dx, dy in feet from the city's label point) so
# names stay off store dots and each other.
CITY_LABELS = {
    "Bella Vista": (0, 9000), "Bentonville": (-21000, 0), "Rogers": (16000, 3000),
    "Springdale": (27000, 7500), "Fayetteville": (-24000, -2000),
    "Siloam Springs": (0, 6500), "Prairie Grove": (0, -6000), "Gentry": (0, 4000),
}
STORE_NOTE = "*Includes stores just outside the two counties, which count for distance."


def load():
    L = {n: gpd.read_file(PROC / f"{n}.geojson").to_crs(PROJ) for n in
         ["counties", "tracts_access", "blockgroups_access", "grocery_stores", "candidate_sites"]}
    study = L["counties"]
    roads = gpd.read_file(RAW / "tiger" / "tl_2024_05_prisecroads.zip").to_crs(PROJ)
    L["roads"] = roads[roads["RTTYP"].isin(["I", "U"])].clip(study.buffer(2000).union_all())
    water = pd.concat([gpd.read_file(RAW / "tiger" / f"tl_2024_{c}_areawater.zip") for c in ("05007", "05143")])
    water = gpd.GeoDataFrame(water, crs=water.crs).to_crs(PROJ)
    L["water"] = water[water.geometry.area > 2.5e6]  # lakes and large ponds only
    places = gpd.read_file(RAW / "tiger" / "tl_2024_05_place.zip").to_crs(PROJ)
    L["places"] = places[places["NAME"].isin(CITY_LABELS) & (places["LSAD"] == "25")]
    tr = gpd.read_file(RAW / "tiger" / "tl_2024_05_tract.zip").to_crs(PROJ)
    L["arkansas"] = gpd.GeoSeries([tr.union_all().simplify(3000)], crs=PROJ)
    L["summary"] = json.loads((ROOT / "outputs" / "summary.json").read_text())
    manifest = json.loads((RAW / "MANIFEST.json").read_text())
    L["osm_date"] = manifest["osm/overpass_grocery_nwa.json"]["downloaded"]
    return L


def base(L, title, subtitle):
    fig = plt.figure(figsize=(11, 8.5), dpi=300)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0.035, 0.10, 0.60, 0.74])
    ax.set_anchor("W")
    ax.set_aspect("equal")
    ax.set_axis_off()
    xmin, ymin, xmax, ymax = L["counties"].total_bounds
    ax.set_xlim(xmin - 3000, xmax + 3000)
    ax.set_ylim(ymin - 3000, ymax + 3000)
    fig.text(0.035, 0.955, title, fontsize=22, weight="semibold", color=NAVY, va="top")
    fig.text(0.035, 0.905, subtitle, fontsize=11.5, color=GRAY2, va="top", linespacing=1.4)
    # hairlines instead of frames: map | margin, and above the source line
    fig.add_artist(Line2D([0.535, 0.535], [0.12, 0.82], color=HAIR, lw=0.5))
    fig.add_artist(Line2D([0.035, 0.965], [0.085, 0.085], color=HAIR, lw=0.5))
    return fig, ax


def context(ax, L, labels=True, county_on_dark=False):
    # water is neutral grey, never blue: on a blue ramp blue water would read as the best class
    L["water"].plot(ax=ax, facecolor=WATER, edgecolor=SHORE, linewidth=0.4, zorder=2)
    L["roads"].plot(ax=ax, color=ROAD, linewidth=0.5, zorder=3)
    L["counties"].boundary.plot(ax=ax, color=COUNTY, linewidth=0.6, zorder=6)
    if labels:
        for _, r in L["places"].iterrows():
            p = r.geometry.representative_point()
            dx, dy = CITY_LABELS[r["NAME"]]
            ax.annotate(r["NAME"], (p.x + dx, p.y + dy), fontsize=8, color=NAVY, ha="center", va="center",
                        weight="semibold", path_effects=HALO, zorder=12)
    for _, r in L["counties"].iterrows():
        bx = r.geometry.bounds
        y = bx[3] - 5000 if r["county"] == "Benton" else bx[1] + 26000
        x = bx[0] + 3000 if r["county"] == "Benton" else bx[0] + 26000
        # plain label, no halo: white where it sits on the dark ramp classes, grey on light fills
        ax.annotate(f"{r['county'].upper()} CO.", (x, y), fontsize=8.5, weight="semibold", zorder=12,
                    color="white" if county_on_dark else MUTED)


def stores(ax, L, size=10):
    L["grocery_stores"].plot(ax=ax, color=STORE, markersize=size, edgecolor="white", linewidth=0.6, zorder=9)


def scalebar(ax, L):
    """0 / 5 / 10 mi in alternating navy and white segments, bottom right."""
    xmin, ymin, xmax, ymax = L["counties"].total_bounds
    seg = 2.5 * FT_PER_MI
    # Sits just below the map frame (clip_on=False) so it never covers data.
    x0, y0, h = xmax - 4 * seg - 2000, ymin - 3600, 1000
    for i in range(4):
        ax.add_patch(Rectangle((x0 + i * seg, y0), seg, h, facecolor=NAVY if i % 2 == 0 else "white",
                               edgecolor=NAVY, linewidth=0.6, zorder=20, clip_on=False))
    for i, lab in [(0, "0"), (2, "5"), (4, "10 mi")]:
        ax.annotate(lab, (x0 + i * seg, y0 - 700), fontsize=7.5, ha="center", va="top", color=INK,
                    zorder=20, annotation_clip=False)


def furniture(fig, ax, L, note="", access=False):
    if note == STORE_NOTE and not access:
        note = "*Includes stores just outside the two counties, which compete for the same shoppers in the model."
    scalebar(ax, L)
    # North arrow beside the scale bar (grid north; convergence here is under 1 degree).
    xmin, ymin, xmax, ymax = L["counties"].total_bounds
    nx = xmax + 10500
    ax.add_patch(Polygon([(nx, ymin + 3200), (nx - 1500, ymin - 2600), (nx + 1500, ymin - 2600)], closed=True,
                         facecolor=NAVY, edgecolor="none", zorder=20, clip_on=False))
    ax.annotate("N", (nx, ymin - 3400), ha="center", va="top", fontsize=10, weight="semibold",
                color=NAVY, annotation_clip=False)
    # Locator inset: Arkansas with the study area filled.
    ins = fig.add_axes([0.68, 0.675, 0.16, 0.115])
    ins.set_axis_off()
    L["arkansas"].plot(ax=ins, facecolor="white", edgecolor=SHORE, linewidth=0.8)
    L["counties"].plot(ax=ins, color=BLUE, linewidth=0)
    ins.set_title("Study area in Arkansas", fontsize=7.5, color=MUTED, loc="left", pad=2)
    src = ("Sources: U.S. Census Bureau ACS 2020-2024 5-year estimates and TIGER/Line 2024; 2020 Census centers of "
           f"population; store locations (c) OpenStreetMap contributors (ODbL), retrieved {L['osm_date']}.\n"
           + ("Distance: straight line from each area's population-weighted centroid. Low access and low income follow "
              "USDA ERS food-access definitions.\n" if access else
              "Spending: ACS household counts times BLS Consumer Expenditure Survey food-at-home spending (estimate).\n")
           + "Projection: NAD83 / Arkansas North (EPSG:3433). "
           "Map: Max Dodson, December 2026." + (f"   {note}" if note else ""))
    fig.text(0.035, 0.02, src, fontsize=7, color=MUTED, va="bottom", linespacing=1.4)


class RoundSwatch(HandlerPatch):
    """14 x 10 pt legend swatch with 2 pt rounded corners."""
    def create_artists(self, legend, orig, xdescent, ydescent, width, height, fontsize, trans):
        w, h = 14, 10
        p = FancyBboxPatch((-xdescent + (width - w) / 2, -ydescent + (height - h) / 2), w, h,
                           boxstyle="round,pad=0,rounding_size=2", facecolor=orig.get_facecolor(),
                           edgecolor=orig.get_edgecolor(), linewidth=orig.get_linewidth(),
                           hatch=orig.get_hatch(), linestyle=orig.get_linestyle(), transform=trans)
        return [p]


def legend(ax, handles, title=None, y=0.76):
    leg = ax.legend(handles=handles, title=title, loc="upper left", bbox_to_anchor=(1.03, y), fontsize=8.5,
                    title_fontsize=9, frameon=False, alignment="left", labelspacing=0.9, handlelength=1.6,
                    handleheight=1.1, labelcolor=INK, handler_map={Patch: RoundSwatch()})
    leg.get_title().set_color(NAVY)
    leg.get_title().set_fontweight("semibold")
    leg.set_zorder(30)
    return leg


def key_numbers(fig, items, y0=0.40):
    """Two headline numbers in the right margin."""
    y = y0
    for big, small in items:
        fig.text(0.68, y, big, fontsize=21, weight="semibold", color=NAVY, va="top")
        fig.text(0.68, y - 0.042, small, fontsize=8.5, color=GRAY2, va="top", linespacing=1.3)
        y -= 0.10


def site_marks(ax, xs, ys, size=150):
    """Candidate sites: yellow fill, navy ring, white outer halo (yellow alone fails contrast)."""
    ax.scatter(xs, ys, s=size * 1.45, color="white", linewidths=0, zorder=10)
    ax.scatter(xs, ys, s=size, color=SUN, edgecolors=NAVY, linewidths=0.9, zorder=11)


PARENT_MARKS = [  # plain markers by parent company (no logos); the rest share one grey dot
    ("Walmart Inc.", dict(marker="o", color=NAVY, edgecolor="white", s=26, linewidths=0.6)),
    ("Harps", dict(marker="s", color="white", edgecolor=NAVY, s=20, linewidths=1.0)),
    ("ALDI", dict(marker="^", color=NAVY, edgecolor="white", s=30, linewidths=0.6)),
]


def store_parents(L):
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    import market
    g = L["grocery_stores"].copy()
    g["parent"] = [market.parent_of(b or "", n or "") for b, n in zip(g["brand"], g["name"])]
    return g


def stores_by_parent(ax, L):
    g = store_parents(L)
    named = [n for n, _ in PARENT_MARKS]
    rest = g[~g["parent"].isin(named)]
    ax.scatter(rest.geometry.x, rest.geometry.y, s=12, color=GRAY2, edgecolor="white", linewidths=0.5, zorder=9)
    for n, kw in PARENT_MARKS:
        sub = g[g["parent"] == n]
        ax.scatter(sub.geometry.x, sub.geometry.y, zorder=9, **kw)
    return g


def parent_handles(g):
    h = []
    for n, kw in PARENT_MARKS:
        h.append(Line2D([], [], marker=kw["marker"], ls="", markerfacecolor=kw["color"],
                        markeredgecolor=kw["edgecolor"], markersize=6, label=f"{n} store ({(g['parent'] == n).sum()})"))
    other = (~g["parent"].isin([n for n, _ in PARENT_MARKS])).sum()
    h.append(Line2D([], [], marker="o", ls="", markerfacecolor=GRAY2, markeredgecolor="white", markersize=5,
                    label=f"Other grocery store ({other})*"))
    return h


def spend_density(L):
    """Residents' food-at-home spending per sq mi by tract (midpoint of the lo/hi estimate), 5 quantile classes:
    the same classes as the web map's base layer."""
    t = L["tracts_access"].copy()
    t["spend_sqmi"] = (t["fah_lo"] + t["fah_hi"]) / 2 / (t.geometry.area / FT_PER_MI ** 2)
    cuts = list(t["spend_sqmi"].quantile([.2, .4, .6, .8]))
    t["cls"] = pd.cut(t["spend_sqmi"], [-1] + cuts + [float("inf")], labels=False)
    r = lambda v: (f"\\${float(f'{v / 1e6:.2g}'):g}M" if v >= 1e6  # \$: a bare $ starts matplotlib math text
                   else f"\\${float(f'{v / 1e3:.2g}'):g}K")
    labels = ([f"Under {r(cuts[0])}"] + [f"{r(a)} to {r(b)}" for a, b in zip(cuts, cuts[1:])]
              + [f"{r(cuts[-1])} or more"])
    return t, labels


def store_handle(label="Full grocery store (OSM)*"):
    return Line2D([], [], marker="o", ls="", markerfacecolor=STORE, markeredgecolor="white",
                  markersize=5.5, label=label)


def save(fig, name):
    out = MAPS / name
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    return out


def map_market(L):
    s = L["summary"]
    mk = s["market"]
    t, labels = spend_density(L)
    lo, hi = mk["region_food_at_home"]["lo"], mk["region_food_at_home"]["hi"]
    cg = mk["growth"]["county_estimates_v2025"]["Both counties"]  # the same figure as the web page
    fig, ax = base(L, "Where Northwest Arkansas spends on groceries",
                   "Residents' food-at-home spending per square mile by census tract (estimate: household counts from the "
                   "ACS\ntimes BLS Consumer Expenditure Survey spending), with today's full grocery stores by parent company.")
    for i, c in enumerate(BLUES):
        t[t["cls"] == i].plot(ax=ax, color=c, edgecolor="white", linewidth=0.3, zorder=1)
    context(ax, L)
    g = stores_by_parent(ax, L)
    h = [Patch(facecolor=c, edgecolor=HAIR, linewidth=0.4, label=l) for c, l in zip(BLUES, labels)]
    h += parent_handles(g) + [Line2D([], [], color=ROAD, lw=1, label="Interstate / U.S. highway")]
    legend(ax, h, "Food-at-home spending per sq mi, a year")
    key_numbers(fig, y0=0.33, items=[
        (f"${lo / 1e9:.1f}–{hi / 1e9:.1f} billion", "residents' food-at-home spending a year\nin the two counties (estimate)"),
        (f"+{cg['growth_pct']:.0%}", f"residents since 2020 ({cg['jul_2025']:,} in July 2025,\nCensus population estimates)"),
    ])
    furniture(fig, ax, L, STORE_NOTE)
    return save(fig, "01_market_potential.png")


def map_competition(L):
    s = L["summary"]
    mk = s["market"]
    sites = L["candidate_sites"].sort_values("rank")
    ms = {m["rank"]: m for m in mk["sites"]}
    groups = [("Walmart Inc.", NAVY), ("Harps", "#0A63B8"), ("ALDI", "#4F9BDB"),
              ("Other operators", "#A8CDEF"), ("Other proposed sites", SUN)]
    mid = lambda m, k: (m["share_b15"].get(k, 0) + m["share_b2"].get(k, 0)) / 2
    rows = []
    for r in sites["rank"]:
        m = ms[r]
        named = {k: mid(m, k) for k in ("Walmart Inc.", "Harps", "ALDI", "Other proposed sites")}
        named["Other operators"] = max(0.0, 1 - sum(named.values()))
        rows.append((r, m, named))
    wl = [m[k]["Walmart Inc."] for _, m, _ in rows for k in ("share_b15", "share_b2")]  # full range, as on the page
    fig, ax = base(L, "Whose shoppers would the new stores draw?",
                   "Where each site's spending captured would come from, by today's operator (Huff model estimate, midpoint "
                   "of the model runs),\nand the share that would come from a chain's own stores if it ran the site.")
    t, _ = spend_density(L)
    for i, c in enumerate(BLUES):
        t[t["cls"] == i].plot(ax=ax, color=c, alpha=0.45, edgecolor="white", linewidth=0.25, zorder=1)
    context(ax, L)
    g = stores_by_parent(ax, L)
    site_marks(ax, sites.geometry.x, sites.geometry.y)
    for _, r in sites.iterrows():
        ax.annotate(str(r["rank"]), (r.geometry.x, r.geometry.y), ha="center", va="center",
                    fontsize=7, color=NAVY, weight="bold", zorder=12)
    h = parent_handles(g) + [Line2D([], [], marker="o", ls="", markerfacecolor=SUN, markeredgecolor=NAVY,
                                    markeredgewidth=0.9, markersize=10, label="Proposed site (rank)")]
    legend(ax, h, "Today's stores", y=1.0)
    bx = fig.add_axes([0.70, 0.17, 0.27, 0.27])
    for i, (r, m, named) in enumerate(rows):
        x0 = 0
        for k, c in groups:
            v = named[k]
            bx.barh(i, v, left=x0, color=c, height=0.62, edgecolor="white", linewidth=0.6)
            x0 += v
    bx.set_yticks(range(len(rows)), [f"#{r}" for r, _, _ in rows], fontsize=7.5, color=INK)
    bx.invert_yaxis()
    bx.set_xlim(0, 1)
    bx.set_xticks([0, .25, .5, .75, 1], ["0", "25%", "50%", "75%", "100%"], fontsize=7, color=GRAY2)
    for sp in bx.spines.values():
        sp.set_visible(False)
    bx.tick_params(length=0)
    bx.set_title("Share of spending captured, by source", fontsize=8.5, color=NAVY, weight="semibold", loc="left")
    bx.legend(handles=[Patch(facecolor=c, label=k) for k, c in groups], loc="upper left", bbox_to_anchor=(0, -0.08),
              ncol=2, fontsize=7, frameon=False, handlelength=1.2, columnspacing=0.8, labelcolor=INK)
    cn = {op: [min(ms[r]["cannibalization"][op]["own"][0] for r in ms), max(ms[r]["cannibalization"][op]["own"][1] for r in ms)]
          for op in ("Walmart Inc.", "Harps", "ALDI")}
    fig.text(0.68, 0.565, f"{min(wl):.0%}–{max(wl):.0%}", fontsize=21, weight="semibold", color=NAVY, va="top")
    fig.text(0.68, 0.523, "of each site's spending captured would come from Walmart Inc.\nstores' shoppers. If the "
             "chain ran the site, the share from its own\nstores: " + ", ".join(f"{op} {a:.0%}–{b:.0%}" for op, (a, b)
                                                                                in cn.items()) + ".",
             fontsize=8.2, color=GRAY2, va="top", linespacing=1.35)
    furniture(fig, ax, L, STORE_NOTE)
    return save(fig, "03_competition.png")


def map_distance(L):
    s = L["summary"]
    tr = s["tracts"]
    t = L["tracts_access"].copy()
    t["cls"] = pd.cut(t["dist_mi"], DIST_BINS, labels=False)
    fig, ax = base(L, "Community reach: who lives far from a grocery store",
                   f"Half of residents live within {tr['median_dist_mi_pop_weighted']:.1f} miles of a full grocery "
                   f"store. Outlined tracts are low access by the USDA rule (1 mile in town,\n10 in the country); hatched "
                   f"ones are also low income. Straight-line miles from where people live to the nearest of "
                   f"{s['stores']['full_grocery_stores']} mapped stores.")
    for i, c in enumerate(BLUES):
        t[t["cls"] == i].plot(ax=ax, color=c, edgecolor="white", linewidth=0.3, zorder=1)
    plt.rcParams["hatch.color"] = "white"
    plt.rcParams["hatch.linewidth"] = 0.7
    t[t["lila"]].plot(ax=ax, facecolor="none", edgecolor="white", linewidth=0, hatch="////", zorder=2)
    t[t["low_access"]].boundary.plot(ax=ax, color=NAVY, linewidth=1.2, zorder=4)
    context(ax, L, county_on_dark=True)
    stores(ax, L)
    h = [Patch(facecolor=c, edgecolor=HAIR, linewidth=0.4, label=l) for c, l in zip(BLUES, DIST_LABELS)]
    h += [Patch(facecolor="none", edgecolor=NAVY, linewidth=1.2, label="Low-access tract (USDA)"),
          Patch(facecolor=BLUES[3], edgecolor="white", hatch="////", linewidth=0, label="Also low income (USDA)"),
          Patch(facecolor=WATER, edgecolor=SHORE, linewidth=0.4, label="Lake or reservoir"),
          store_handle(), Line2D([], [], color=ROAD, lw=1, label="Interstate / U.S. highway")]
    legend(ax, h, "Miles to nearest grocery store")
    key_numbers(fig, y0=0.33, items=[
        (f"{tr['pop_beyond_cutoff']:,}", f"residents ({tr['pop_beyond_cutoff_share']:.0%}) live beyond the\n"
                                          f"USDA cutoff; {tr['low_access_units']} of {tr['units']} tracts are low access"),
        (f"{L['summary']['site_selection']['top10_pop_served']:,}", "of them the 10 proposed sites would\nbring within it"),
    ])
    furniture(fig, ax, L, STORE_NOTE, access=True)
    return save(fig, "04_community_reach.png")


def map_low_access(L):
    s = L["summary"]["tracts"]
    t = L["tracts_access"].copy()
    fig, ax = base(L, "Low food access, low income and households without a car",
                   f"{s['low_access_units']} of {s['units']} tracts are low access, and {s['lila_units']} of them "
                   f"are also low income. {s['veh_flag_units']} tracts have an estimated 100+ households without a car\n"
                   f"more than half a mile from a store; for {s['veh_flag_units_uncertain']} of them the survey margin of "
                   f"error spans 100 ({s['veh_flag_units'] - s['veh_flag_units_uncertain']} clear, "
                   f"{s['veh_flag_units_uncertain']} uncertain). USDA ERS definitions.")
    t[~t["low_access"]].plot(ax=ax, color=ACCESS_OK, edgecolor="white", linewidth=0.3, zorder=1)
    t[t["low_access"]].plot(ax=ax, color=LOW_ACCESS, edgecolor="white", linewidth=0.3, zorder=1)
    plt.rcParams["hatch.color"] = LILA_HATCH
    plt.rcParams["hatch.linewidth"] = 0.8
    t[t["lila"]].plot(ax=ax, facecolor=LOW_ACCESS, edgecolor=LILA_HATCH, linewidth=0, hatch="////", zorder=2)
    unc = t[t["la_uncert"]]
    if len(unc):
        unc.plot(ax=ax, facecolor="none", edgecolor=MUTED, linestyle="--", linewidth=0.6, hatch="...", zorder=3)
    context(ax, L)
    stores(ax, L, size=6)
    v = t[t["veh_flag"]].copy()
    v["geometry"] = gpd.points_from_xy(v.pw_lon, v.pw_lat, crs="EPSG:4326").to_crs(PROJ)
    v.loc[v["veh_flag"] & ~v["veh_uncert"]].plot(ax=ax, marker="s", color=VEH, markersize=34,
                                                  edgecolor="white", linewidth=0.8, zorder=10)
    v.loc[v["veh_uncert"]].plot(ax=ax, marker="s", facecolor="white", edgecolor=VEH, markersize=26,
                                linewidth=1.0, zorder=10)
    h = [Patch(facecolor=ACCESS_OK, edgecolor=HAIR, label="Has access"),
         Patch(facecolor=LOW_ACCESS, edgecolor="white", label="Low access"),
         Patch(facecolor=LOW_ACCESS, edgecolor=LILA_HATCH, hatch="////", linewidth=0, label="Low access + low income")]
    if len(unc):
        h.append(Patch(facecolor="white", edgecolor=MUTED, hatch="...", linestyle="--",
                       label="Uncertain: margin of error crosses the line"))
    h += [Line2D([], [], marker="s", ls="", markerfacecolor=VEH, markeredgecolor="white", markersize=7,
                 label="100+ households without a car\nmore than 1/2 mi from a store"),
          Line2D([], [], marker="s", ls="", markerfacecolor="white", markeredgecolor=VEH, markersize=6.5,
                 label="Same, but the ACS margin of\nerror dips below 100 (uncertain)"),
          store_handle()]
    legend(ax, h)
    key_numbers(fig, [
        (f"{s['lila_units']}", f"tracts are both low access and low income\n({s['lila_pop']:,} residents)"),
        (f"{s['nocar_hh_beyond_half_mile']:,} of {s['nocar_hh_total']:,}",
         "households without a vehicle live more\nthan half a mile from a store"),
    ])
    furniture(fig, ax, L, STORE_NOTE)
    return save(fig, "02_low_access_no_vehicle.png")


def map_sites(L):
    ss = L["summary"]["site_selection"]
    bg = L["blockgroups_access"]
    sites = L["candidate_sites"].sort_values("rank")
    mk = {m["rank"]: m for m in L["summary"]["market"]["sites"]}
    tiers = "ABCDEFGHIJ"
    money = lambda lo, hi: f"${lo / 1e6:.0f}–{hi / 1e6:.0f}M"
    sig2 = lambda v: float(f"{v:.2g}")
    tot = (f"${sig2(sum(m['spend_lo'] for m in mk.values()) / 1e6):g}–"
           f"{sig2(sum(m['spend_hi'] for m in mk.values()) / 1e6):g}M")
    fig, ax = base(L, "Where would a new grocery store capture the most spending?",
                   f"{len(sites)} of {ss['candidates_evaluated']:,} half-mile grid points, picked one at a time for the most spending captured, at least 1 mile apart.\n"
                   "Food-at-home spending a Huff model assigns to each site against today's stores and "
                   f"the other sites: together {tot} a year (estimate).")
    # the spending ramp at 72% so the yellow sites carry the eye
    t, labels = spend_density(L)
    for i, c in enumerate(BLUES):
        t[t["cls"] == i].plot(ax=ax, color=c, alpha=0.72, edgecolor="white", linewidth=0.25, zorder=1)
    context(ax, L)
    stores(ax, L, size=6)
    sites.buffer(FT_PER_MI).boundary.plot(ax=ax, color=NAVY, linewidth=0.8, linestyle="--", zorder=7)
    site_marks(ax, sites.geometry.x, sites.geometry.y)
    for _, r in sites.iterrows():
        ax.annotate(str(r["rank"]), (r.geometry.x, r.geometry.y), ha="center", va="center",
                    fontsize=7, color=NAVY, weight="bold", zorder=12)
    h = [Patch(facecolor=c, alpha=0.72, edgecolor=HAIR, linewidth=0.4, label=l) for c, l in zip(BLUES, labels)]
    h += [Line2D([], [], marker="o", ls="", markerfacecolor=SUN, markeredgecolor=NAVY, markeredgewidth=0.9,
                 markersize=10, label="Candidate site (rank)"),
          Line2D([], [], color=NAVY, ls="--", lw=0.8, label="1 mile around each site"),
          store_handle("Existing grocery store (OSM)*")]
    legend(ax, h, "Food-at-home spending per sq mi, a year", y=0.80)
    # ranked list: numbers in the same yellow, navy-ringed circles as the map
    lst = fig.add_axes([0.665, 0.185, 0.31, 0.205])
    lst.set_axis_off()
    lst.set_xlim(0, 1)
    lst.set_ylim(0, 1)
    rows = len(sites) + 1
    yy = [1 - (i + 0.5) / rows for i in range(rows)]
    cols = [(0.13, "Area", "left"), (0.66, "Tier", "center"), (0.98, "Spending captured", "right")]
    for x, lab, ha in cols:
        lst.text(x, yy[0], lab, fontsize=7.6, color=GRAY2, ha=ha, va="center", weight="semibold")
    lst.add_artist(Line2D([0, 1], [1 - 1 / rows, 1 - 1 / rows], color=HAIR, lw=0.5))
    site_marks(lst, [0.04] * len(sites), yy[1:], size=70)
    for (_, r), y in zip(sites.iterrows(), yy[1:]):
        lst.text(0.04, y, str(r["rank"]), fontsize=6.3 if r["rank"] < 10 else 5.2, color=NAVY, weight="bold", ha="center", va="center",
                 zorder=12)
        lst.text(0.13, y, r["place"], fontsize=7.6, color=INK, va="center")
        m = mk[r["rank"]]
        lst.text(0.66, y, tiers[m["tier"] - 1], fontsize=7.6, color=INK, ha="center", va="center")
        lst.text(0.98, y, money(m["spend_lo"], m["spend_hi"]) + " a year", fontsize=7.6, color=INK, ha="right", va="center")
    fig.text(0.68, 0.165, "Estimates, uncalibrated Huff model, with all ten sites\nbuilt. Ranges overlap; tiers group "
                          "sites by how\nmany of 6 model runs pick them. Blue shading: residents'\nfood-at-home spending "
                          "per square mile (estimate).", fontsize=7.8, color=GRAY2, va="top", linespacing=1.35)
    furniture(fig, ax, L, STORE_NOTE)
    return save(fig, "02_candidate_sites.png")


def main():
    MAPS.mkdir(exist_ok=True)
    L = load()
    for old in ("01_distance_to_grocery.png", "02_low_access_no_vehicle.png", "03_candidate_sites.png"):
        (MAPS / old).unlink(missing_ok=True)  # the access-led set this replaces
    return [map_market(L), map_sites(L), map_competition(L), map_distance(L)]


if __name__ == "__main__":
    for p in main():
        print(p)
