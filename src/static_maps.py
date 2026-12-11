"""Print-quality static maps (PNG, 11 x 8.5 in at 300 dpi) with title, legend,
north arrow, scale bar, locator inset and source note. Style follows the
project's map style guide (YlGnBu distance ramp, orange candidate sites).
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
from matplotlib.patches import Patch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
MAPS = ROOT / "maps"
PROJ = "EPSG:3433"  # NAD83 / Arkansas North (US survey feet)
FT_PER_MI = 5280

# House fonts (SIL OFL, vendored in assets/fonts with their licences): Instrument Sans for text,
# Bricolage Grotesque for titles and key numbers. DejaVu Sans is matplotlib's built-in fallback.
from matplotlib import font_manager  # noqa: E402
for _f in sorted((Path(__file__).resolve().parents[1] / "assets" / "fonts").glob("*.ttf")):
    font_manager.fontManager.addfont(str(_f))
plt.rcParams["font.family"] = ["Instrument Sans", "DejaVu Sans"]
DISPLAY = "Bricolage Grotesque"

INK, INK2, MUTED, HAIR = "#111827", "#4b5563", "#6b7280", "#c2c2c2"
STORE = "#1f2937"
YLGNBU = ["#ffffcc", "#c7e9b4", "#7fcdbb", "#2c7fb8", "#253494"]
DIST_BINS = [0, 0.5, 1, 2, 5, 99]
DIST_LABELS = ["Under 0.5", "0.5 to 1", "1 to 2", "2 to 5", "5 or more"]
SITE = "#d9480f"
ACCESS_OK, LOW_ACCESS, LILA_HATCH, VEH = "#eeeeee", "#f8c4a4", "#c2410c", "#1e3a8a"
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
    fig.text(0.035, 0.955, title, fontsize=21, weight="bold", family=DISPLAY, color=INK, va="top")
    fig.text(0.035, 0.905, subtitle, fontsize=11, color=INK2, va="top", linespacing=1.4)
    return fig, ax


def context(ax, L, labels=True):
    L["water"].plot(ax=ax, color="#dbe4ea", linewidth=0, zorder=2)
    L["roads"].plot(ax=ax, color=MUTED, linewidth=0.7, zorder=3)
    L["counties"].boundary.plot(ax=ax, color=INK, linewidth=1.0, zorder=6)
    if labels:
        for _, r in L["places"].iterrows():
            p = r.geometry.representative_point()
            dx, dy = CITY_LABELS[r["NAME"]]
            ax.annotate(r["NAME"], (p.x + dx, p.y + dy), fontsize=8, color=INK, ha="center", va="center",
                        weight="semibold", path_effects=HALO, zorder=12)
    for _, r in L["counties"].iterrows():
        bx = r.geometry.bounds
        y = bx[3] - 5000 if r["county"] == "Benton" else bx[1] + 26000
        x = bx[0] + 3000 if r["county"] == "Benton" else bx[0] + 26000
        ax.annotate(f"{r['county'].upper()} CO.", (x, y), fontsize=8.5, color=MUTED, weight="semibold",
                    path_effects=HALO, zorder=12)


def stores(ax, L, size=10):
    L["grocery_stores"].plot(ax=ax, color=STORE, markersize=size, edgecolor="white", linewidth=0.6, zorder=9)


def scalebar(ax, L):
    """0 / 5 / 10 mi in alternating black and white segments, bottom right."""
    xmin, ymin, xmax, ymax = L["counties"].total_bounds
    seg = 2.5 * FT_PER_MI
    # Sits just below the map frame (clip_on=False) so it never covers data.
    x0, y0, h = xmax - 4 * seg - 2000, ymin - 3600, 1000
    for i in range(4):
        ax.add_patch(Rectangle((x0 + i * seg, y0), seg, h, facecolor=INK if i % 2 == 0 else "white",
                               edgecolor=INK, linewidth=0.6, zorder=20, clip_on=False))
    for i, lab in [(0, "0"), (2, "5"), (4, "10 mi")]:
        ax.annotate(lab, (x0 + i * seg, y0 - 700), fontsize=7.5, ha="center", va="top", color=INK,
                    zorder=20, annotation_clip=False)


def furniture(fig, ax, L, note=""):
    scalebar(ax, L)
    # North arrow beside the scale bar (grid north; convergence here is under 1 degree).
    xmin, ymin, xmax, ymax = L["counties"].total_bounds
    ax.annotate("", xy=(xmax + 10500, ymin + 3200), xytext=(xmax + 10500, ymin - 2600),
                arrowprops=dict(facecolor=INK, edgecolor=INK, width=2.5, headwidth=8, headlength=8),
                annotation_clip=False, zorder=20)
    ax.annotate("N", (xmax + 10500, ymin - 4400), ha="center", va="top", fontsize=10, weight="semibold",
                color=INK, annotation_clip=False)
    # Locator inset: Arkansas with the study area filled.
    ins = fig.add_axes([0.68, 0.675, 0.16, 0.115])
    ins.set_axis_off()
    L["arkansas"].plot(ax=ins, facecolor="white", edgecolor="#9ca3af", linewidth=0.8)
    L["counties"].plot(ax=ins, color=SITE, linewidth=0)
    ins.set_title("Study area in Arkansas", fontsize=7.5, color=MUTED, loc="left", pad=2)
    src = ("Sources: U.S. Census Bureau ACS 2020-2024 5-year estimates and TIGER/Line 2024; 2020 Census centers of "
           f"population; store locations (c) OpenStreetMap contributors (ODbL), retrieved {L['osm_date']}.\n"
           "Distance: straight line from each area's population-weighted centroid. Low access, low income and the "
           "vehicle flag follow USDA ERS food-access definitions.\nProjection: NAD83 / Arkansas North (EPSG:3433). "
           "Map: Max Dodson, December 2026." + (f"   {note}" if note else ""))
    fig.text(0.035, 0.02, src, fontsize=7, color=MUTED, va="bottom", linespacing=1.4)


def legend(ax, handles, title=None, y=0.76):
    leg = ax.legend(handles=handles, title=title, loc="upper left", bbox_to_anchor=(1.03, y), fontsize=8.5,
                    title_fontsize=9, frameon=False, alignment="left", labelspacing=0.75, handlelength=1.6)
    leg.set_zorder(30)
    return leg


def key_numbers(fig, items, y0=0.40):
    """Two headline numbers in the right margin."""
    y = y0
    for big, small in items:
        fig.text(0.68, y, big, fontsize=21, weight="bold", family=DISPLAY, color=INK, va="top")
        fig.text(0.68, y - 0.042, small, fontsize=8.5, color=INK2, va="top", linespacing=1.3)
        y -= 0.10


def store_handle(label="Full grocery store (OSM)*"):
    return Line2D([], [], marker="o", ls="", markerfacecolor=STORE, markeredgecolor="white",
                  markersize=5.5, label=label)


def save(fig, name):
    out = MAPS / name
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    return out


def map_distance(L):
    s = L["summary"]
    tr = s["tracts"]
    t = L["tracts_access"].copy()
    t["cls"] = pd.cut(t["dist_mi"], DIST_BINS, labels=False)
    fig, ax = base(L, "Where Northwest Arkansas is far from groceries",
                   f"Half of residents live within {tr['median_dist_mi_pop_weighted']:.1f} miles of a full grocery "
                   f"store. Outlined tracts are low access by the USDA test.\nStraight-line miles from where people "
                   f"live in each census tract to the nearest of {s['stores']['full_grocery_stores']} mapped stores.")
    for i, c in enumerate(YLGNBU):
        t[t["cls"] == i].plot(ax=ax, color=c, edgecolor="white", linewidth=0.3, zorder=1)
    t[t["low_access"]].boundary.plot(ax=ax, color=INK, linewidth=1.1, zorder=4)
    context(ax, L)
    stores(ax, L)
    h = [Patch(facecolor=c, edgecolor="#d1d5db", linewidth=0.4, label=l) for c, l in zip(YLGNBU, DIST_LABELS)]
    h += [Patch(facecolor="none", edgecolor=INK, linewidth=1.2, label="Low-access tract (USDA)"),
          store_handle(), Line2D([], [], color=MUTED, lw=1, label="Interstate / U.S. highway")]
    legend(ax, h, "Miles to nearest grocery store")
    key_numbers(fig, [
        (f"{tr['low_access_units']} of {tr['units']}", "census tracts are low access"),
        (f"{tr['pop_beyond_cutoff']:,}", f"residents ({tr['pop_beyond_cutoff_share']:.0%}) live beyond the\n"
                                          "USDA cutoff: 1 mi in town, 10 mi rural"),
    ])
    furniture(fig, ax, L, STORE_NOTE)
    return save(fig, "01_distance_to_grocery.png")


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
    h = [Patch(facecolor=ACCESS_OK, edgecolor="#d1d5db", label="Has access"),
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
    fig, ax = base(L, "Where would a new grocery store reach the most underserved people?",
                   f"Top {len(sites)} of {ss['candidates_evaluated']:,} candidate points on a half-mile grid, ranked by "
                   f"low-access residents brought within reach, weighted\ntoward households without a car. Together they "
                   f"reach {ss['top10_pop_served']:,} residents who live beyond the USDA cutoff today.")
    bg[~bg["beyond"]].plot(ax=ax, color="#f4f4f4", edgecolor="white", linewidth=0.25, zorder=1)
    bg[bg["beyond"]].plot(ax=ax, color=LOW_ACCESS, edgecolor="white", linewidth=0.25, zorder=1)
    context(ax, L)
    stores(ax, L, size=6)
    sites.buffer(FT_PER_MI).boundary.plot(ax=ax, color=SITE, linewidth=0.9, linestyle="--", zorder=7)
    sites.plot(ax=ax, color=SITE, markersize=150, edgecolor="white", linewidth=1.0, zorder=10)
    for _, r in sites.iterrows():
        ax.annotate(str(r["rank"]), (r.geometry.x, r.geometry.y), ha="center", va="center",
                    fontsize=7, color="white", weight="semibold", zorder=11)
    h = [Patch(facecolor=LOW_ACCESS, edgecolor="white", label="Block group beyond the USDA cutoff"),
         Line2D([], [], marker="o", ls="", markerfacecolor=SITE, markeredgecolor="white", markersize=10,
                label="Candidate site (rank)"),
         Line2D([], [], color=SITE, ls="--", lw=1, label="1-mile reach"),
         store_handle("Existing grocery store (OSM)*")]
    legend(ax, h)
    lines = [f"{'Rank':<5}{'Area':<15}{'New residents':>14}{'No-car HH':>10}"]
    for _, r in sites.iterrows():
        lines.append(f"{r['rank']:<5}{r['place'][:14]:<15}{r['pop_served']:>14,}{r['nocar_hh']:>10}")
    fig.text(0.68, 0.50, "\n".join(lines), fontsize=7.6, family="monospace", va="top", color=INK, linespacing=1.45)
    fig.text(0.68, 0.235, "Each site counts only people that a higher-ranked\nsite doesn't already reach. "
                          "Ranks follow need: a\nresident = 1, below poverty +1, household with\nno car +2. "
                          f"Population-only scoring picks the\nsame {ss['same_sites_if_population_only_weights']} "
                          "locations.", fontsize=7.8, color=INK2, va="top", linespacing=1.35)
    furniture(fig, ax, L, STORE_NOTE)
    return save(fig, "03_candidate_sites.png")


def main():
    MAPS.mkdir(exist_ok=True)
    L = load()
    return [map_distance(L), map_low_access(L), map_sites(L)]


if __name__ == "__main__":
    for p in main():
        print(p)
