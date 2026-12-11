"""Pack everything the 3D showpiece needs into two tiny static files.

    docs/3d/data/scene.bin.gz   geometry (SNORM16, delta coded) + attributes JSON
    docs/3d/data/dem{512,1024}.webp   masked elevation grid, 1 m steps

Usage:
    python scripts/3d/build_scene.py --cache <dir> [--mapshaper <cmd>] [--real <analysis export>]

Without --real the tract values are PLACEHOLDERS computed here only so the
renderer has realistic-looking input; the page shows a "prototype data"
banner whenever meta.placeholder is true. With --real every value shown on
the page comes from the analysis export (see load_real()).

Size tricks (see scripts/3d/PERF.md):
  * coordinates normalised to [-1, 1] and stored as int16, so the browser
    uploads them to the GPU as SNORM16 with no parsing at all;
  * Visvalingam simplification with shared topology (mapshaper), so tract
    edges still meet exactly after simplification and quantisation;
  * every coordinate stream is delta coded before gzip (small, repetitive
    numbers compress far better than absolute positions);
  * top faces are triangulated here, not in the browser (no earcut);
  * the elevation grid is flattened outside the two counties (never seen)
    and quantised to whole metres before lossless WebP.
"""
import argparse, gzip, io, json, math, pathlib, struct, subprocess, sys, tempfile
import numpy as np
import geopandas as gpd
import shapely
from shapely.geometry import Polygon, MultiPolygon, LineString, MultiLineString, mapping, shape
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from common import LON0, LAT0, S, KX, KY, to_norm  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "3d" / "data"
Q = 32767  # int16 scale

ap = argparse.ArgumentParser()
ap.add_argument("--cache", required=True)
ap.add_argument("--mapshaper", default="npx mapshaper")
ap.add_argument("--real", default="outputs/web/nwa_3d_export.json", help="the analysis web export (GeoJSON/JSON)")
ap.add_argument("--placeholder", action="store_true", help="build the clearly-labelled prototype data instead (never publish)")
args = ap.parse_args()
cache = pathlib.Path(args.cache)
tmp = pathlib.Path(tempfile.mkdtemp(dir=cache))


# ----------------------------------------------------------------- helpers
def mapshaper(gdf, cmd, name):
    """Run mapshaper on a GeoDataFrame, return the result as a GeoDataFrame."""
    src, dst = tmp / f"{name}_in.json", tmp / f"{name}_out.json"
    gdf.to_crs(4326).to_file(src, driver="GeoJSON")
    full = f'{args.mapshaper} "{src}" {cmd} -o "{dst}" format=geojson precision=0.000001'
    subprocess.run(full, shell=True, check=True, capture_output=True)
    return gpd.read_file(dst).set_crs(4326, allow_override=True)


def q(lon, lat):
    x, y = to_norm(np.asarray(lon), np.asarray(lat))
    return (np.clip(np.round(x * Q), -Q, Q).astype(np.int16),
            np.clip(np.round(y * Q), -Q, Q).astype(np.int16))


def ring_q(coords):
    a = np.asarray(coords)[:, :2]
    x, y = q(a[:, 0], a[:, 1])
    pts = np.stack([x, y], 1)
    keep = np.ones(len(pts), bool)
    keep[1:] = np.any(pts[1:] != pts[:-1], axis=1)
    pts = pts[keep]
    if len(pts) > 1 and (pts[0] == pts[-1]).all():
        pts = pts[:-1]
    return pts


def polys(geom):
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return [g for g in getattr(geom, "geoms", []) if isinstance(g, (Polygon, MultiPolygon))]


def lines(geom):
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom]
    out = []
    for g in getattr(geom, "geoms", []):
        out += lines(g)
    return out


def triangulate(rings_q):
    """Constrained Delaunay of a quantised polygon -> (verts int16 Nx2, idx)."""
    shell, holes = rings_q[0], rings_q[1:]
    poly = Polygon(shell.astype(float), [h.astype(float) for h in holes if len(h) >= 3])
    if not poly.is_valid:
        poly = shapely.make_valid(poly)
    verts, index, idx = [], {}, []
    for p in polys(poly):
        tris = shapely.constrained_delaunay_triangles(p)
        for t in tris.geoms:
            c = np.asarray(t.exterior.coords)[:3]
            if abs((c[1, 0] - c[0, 0]) * (c[2, 1] - c[0, 1]) - (c[2, 0] - c[0, 0]) * (c[1, 1] - c[0, 1])) < 0.5:
                continue  # degenerate after quantisation
            tri = []
            for x, y in c:
                k = (int(round(x)), int(round(y)))
                if k not in index:
                    index[k] = len(verts)
                    verts.append(k)
                tri.append(index[k])
            # counter-clockwise (+z up)
            (x0, y0), (x1, y1), (x2, y2) = (verts[i] for i in tri)
            if (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0:
                tri = [tri[0], tri[2], tri[1]]
            idx += tri
    return np.asarray(verts, np.int16).reshape(-1, 2), np.asarray(idx, np.uint32)


def haversine_mi(lon1, lat1, lon2, lat2):
    r = 3958.7613
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp, dl = p2 - p1, np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def dist_class(mi):
    """Fallback only (no class in the analysis export): the same 0.5 / 1 / 2 / 5 mi breaks as the 2D map."""
    if mi is None or (isinstance(mi, float) and math.isnan(mi)):
        return 0
    return 1 if mi < 0.5 else 2 if mi < 1 else 3 if mi < 2 else 4 if mi < 5 else 5


# ----------------------------------------------------------- tract values
tr = gpd.read_file(RAW / "tiger" / "tl_2024_05_tract.zip")
tr = tr[tr.COUNTYFP.isin(["007", "143"])].sort_values("GEOID").reset_index(drop=True)
tr["county"] = tr.COUNTYFP.map({"007": "Benton", "143": "Washington"})


def acs(table, col):
    d = __import__("pandas").read_csv(RAW / "acs" / f"acs5_2024_{table}_nwa.csv", sep="|", dtype=str)
    d = d[d.GEO_ID.str.startswith("1400000US")]
    d["GEOID"] = d.GEO_ID.str[-11:]
    return d.set_index("GEOID")[col]


def placeholder_values():
    """PLACEHOLDER ONLY. Rough numbers so the renderer can be designed.
    Real values come from the analysis export (load_real)."""
    import pandas as pd
    pop = pd.to_numeric(acs("b01003", "B01003_E001"), errors="coerce")
    nv = (pd.to_numeric(acs("b25044", "B25044_E003"), errors="coerce")
          + pd.to_numeric(acs("b25044", "B25044_E010"), errors="coerce"))
    inc = pd.to_numeric(acs("b19013", "B19013_E001"), errors="coerce")
    inc = inc.where(inc > 0)
    cp = pd.read_csv(RAW / "cenpop" / "CenPop2020_Mean_TR05.txt", dtype=str, encoding="utf-8-sig")
    cp["GEOID"] = cp.STATEFP + cp.COUNTYFP + cp.TRACTCE
    cp = cp.set_index("GEOID")
    osm = json.loads((RAW / "osm" / "overpass_grocery_nwa.json").read_text(encoding="utf-8"))["elements"]
    stores = []
    for e in osm:
        t = e.get("tags", {})
        ok = t.get("shop") == "supermarket" or (t.get("shop") == "department_store" and t.get("brand:wikidata") == "Q483551")
        if not ok:
            continue
        lat, lon = (e["lat"], e["lon"]) if "lat" in e else (e["center"]["lat"], e["center"]["lon"])
        stores.append({"lon": lon, "lat": lat, "name": t.get("name", "Supermarket"),
                       "type": "supercenter" if "Supercenter" in t.get("name", "") else "grocery",
                       "city": t.get("addr:city", "")})
    slon = np.array([s["lon"] for s in stores]); slat = np.array([s["lat"] for s in stores])
    rows = []
    for g in tr.GEOID:
        lon, lat = float(cp.loc[g, "LONGITUDE"]), float(cp.loc[g, "LATITUDE"])
        d = float(haversine_mi(lon, lat, slon, slat).min())
        rows.append({"geoid": g, "cx": lon, "cy": lat, "pop": int(pop.get(g, 0)), "hh_noveh": int(nv.get(g, 0)),
                     "med_hhinc": None if pd.isna(inc.get(g)) else int(inc.get(g)), "dist_mi": round(d, 2)})
    v = pd.DataFrame(rows)
    # placeholder height: no-vehicle households x miles (NOT the study's metric)
    v["metric"] = v.hh_noveh * v.dist_mi
    # placeholder candidates: the 5 highest-metric tracts' centroids (NOT results)
    top = v.sort_values("metric", ascending=False).head(5).reset_index(drop=True)
    cands = []
    for i, r in top.iterrows():
        dd = haversine_mi(r.cx, r.cy, v.cx.values, v.cy.values)
        cands.append({"rank": i + 1, "lon": r.cx, "lat": r.cy, "area": f"Tract {tr.set_index('GEOID').loc[r.geoid, 'NAME']}",
                      "score": None, "pop_served": None, "nearest_mi": None, "why": "Placeholder site (not a result).",
                      "served_geoids": v.geoid[dd < 4].tolist()})
    meta = {"placeholder": True, "class_labels": ["No data", "Under 0.5", "0.5 to 1", "1 to 2", "2 to 5", "5 or more"], "breaks": [0.5, 1, 2, 5],
            "metric_label": "PLACEHOLDER: no-vehicle households × miles",
            "metric_def": "Prototype value only. The study's own need measure replaces this.",
            "distance_method": "PLACEHOLDER straight-line miles from the 2020 population-weighted tract centroid to the nearest OSM supermarket",
            "sources": "U.S. Census Bureau TIGER/Line 2024, ACS 2020–2024 5-year, 2020 centers of population; stores © OpenStreetMap contributors (ODbL); elevation USGS 3DEP via AWS Terrain Tiles."}
    return v, stores, cands, meta


def load_real(path):
    """The analysis web export (outputs/web/nwa_3d_export.json) plus the
    headline numbers in outputs/summary.json. Nothing here is computed except
    re-labelling: every value shown on the page comes from the analysis."""
    import pandas as pd
    d = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    m = d["meta"]
    v = pd.DataFrame([f["properties"] for f in d["tracts"]["features"]])
    v["geoid"] = v.geoid.astype(str)
    order = m["dist_classes"]                      # the export's class order, nearest first
    v["cls"] = v.dist_class.map(lambda c: order.index(c) + 1 if c in order else 0)
    v["metric"] = v[m.get("metric_field", "la_pop")]
    v["metric2"] = v["nocar_far"] if "nocar_far" in v else None
    # market height: residents' food-at-home spending a year, from outputs/tracts_access.csv
    ta = pathlib.Path(path).parents[1] / "tracts_access.csv"
    if ta.exists():
        fa = pd.read_csv(ta, dtype={"GEOID": str}, usecols=lambda c: c in ("GEOID", "fah_lo", "fah_hi", "ALAND"))
        if {"fah_lo", "fah_hi"} <= set(fa.columns):
            v = v.merge(fa.rename(columns={"GEOID": "geoid"}), on="geoid", how="left")

    def pretty(c):
        c = c.replace("under ", "Under ").replace(" mi", "").replace("-", " to ")   # same wording as the 2D legend and print maps
        return c.replace("+", " or more")
    nums = sorted({float(x) for c in order for x in __import__("re").findall(r"[\d.]+", c)})
    summ = json.loads((pathlib.Path(path).parents[1] / "summary.json").read_text(encoding="utf-8"))
    t, ss = summ["tracts"], summ["site_selection"]
    stores = [{"lon": s_["lon"], "lat": s_["lat"], "name": s_["name"], "type": s_["type"], "city": s_.get("city", ""),
               "in": int(bool(s_.get("in_study", True)))} for s_ in d["stores"]]
    cands = []
    mk = summ.get("market", {})
    # one ranking (sites ranked by spending captured): sites are keyed by "rank"; older outputs had access_rank
    msite = {x.get("rank", x.get("access_rank")): x for x in mk.get("sites", [])}
    for c in d["candidates"]:
        c = dict(c)
        c["radius_mi"] = 1.0            # the score counts people newly within 1 mile
        c["score_def"] = None
        x = msite.get(c["rank"])
        if x:                           # market lens: residents' grocery spending a site could capture (estimate), in tiers
            p = x.get("draw_top_parent")
            sh = [x.get("share_b15", {}).get(p), x.get("share_b2", {}).get(p)]
            sh = [v for v in sh if v is not None]
            own = ((x.get("cannibalization") or {}).get(p) or {}).get("own")
            c["market"] = {"rank": x.get("rank", x.get("market_rank")), "tier": x["tier"], "place": x.get("place"), "spend_text": x["spend_text"],
                           "spend_lo": x["spend_lo"], "spend_hi": x["spend_hi"], **({"both": bool(x["both"])} if "both" in x else {}),
                           "own": own, "from_proposed": x.get("from_proposed"), "reach_pop": x.get("pop_served"), "runs": x.get("runs_selected"),
                           "draw_parent": p, "draw_share": [round(min(sh), 3), round(max(sh), 3)] if sh else None}
        if c.get("market") is not None:
            # if built next (the figure the cards lead with) and with the approved projects open; from the export
            for k in ("alone_lo", "alone_hi", "approved_lo", "approved_hi", "alone_text"):
                if c.get(k) is None and x and x.get(k) is not None: c[k] = x[k]
                if c.get(k) is not None: c["market"][k] = c[k]
            if c.get("area_name"): c["market"]["area_name"] = c["area_name"]
        cands.append(c)
    # opportunity areas: a light dashed outline with the area name (the sites inside are alternative pads)
    areas = []
    for a in d.get("areas") or []:
        ring = a["outline"]["coordinates"][0] if isinstance(a.get("outline"), dict) else a["outline"]
        if ring and isinstance(ring[0][0], (list, tuple)): ring = ring[0]
        xy = [to_norm(float(lo), float(la)) for lo, la in ring]
        areas.append({"name": a["name"], "short_name": a.get("short_name") or a["name"], "ranks": a.get("ranks", []), "note": a.get("note"),
                      "ring": [round(float(v), 4) for p_ in xy for v in p_]})
    rec = d.get("recommended") or ss.get("recommended")
    meta = {
        "placeholder": False,
        "metric_label": m["metric_label"], "metric_def": m["metric_def"],
        "metric2_label": "Households without a car beyond 0.5 mi",
        **({"metric3_label": "Residents' food-at-home spending a year (estimate)",
            "metric3d_label": "Food-at-home spending per square mile, a year (estimate)"} if "fah_hi" in v else {}),
        "metric2_def": "Households with no vehicle living more than half a mile from a full grocery store (the USDA vehicle measure's distance).",
        "score_def": m.get("score_def"), "distance_method": m["distance_method"],
        "class_labels": ["No data"] + [pretty(c) for c in order], "breaks": nums,
        "vintages": m.get("vintages", {}), "built_from": m.get("built_from"), "export_built": m.get("built"),
        "headline": {
            "pop": t["pop"], "pop_beyond_cutoff": t["pop_beyond_cutoff"], "pop_beyond_cutoff_share": t["pop_beyond_cutoff_share"],
            "low_access_units": t["low_access_units"], "units": t["units"], "lila_units": t["lila_units"],
            "nocar_hh_total": t["nocar_hh_total"], "nocar_hh_beyond_half_mile": t["nocar_hh_beyond_half_mile"],
            "top10_pop_served": ss["top10_pop_served"], "full_grocery_stores": summ["stores"]["full_grocery_stores"],
            "stores_in_study_area": summ["stores"]["in_study_area"],
            "lila_pop": t.get("lila_pop"), "veh_flag_units": t.get("veh_flag_units"),
            "veh_flag_units_uncertain": t.get("veh_flag_units_uncertain"),
            "low_access_units_drive": summ.get("network_comparison", {}).get("low_access_units_drive"),
            "drive_ratio": summ.get("network_comparison", {}).get("median_drive_to_straight_ratio"),
        },
        "market": {
            "region_spend": [mk.get("region_food_at_home", {}).get("lo"), mk.get("region_food_at_home", {}).get("hi")],
            "growth": mk.get("growth", {}).get("county_estimates_v2025"),
            "parents": mk.get("parents"),
            "total": mk.get("total_captured"),   # all 10 built together: the figures add up
        } if mk else None,
        **({"areas": areas} if areas else {}),
        **({"recommended": rec} if rec else {}),
        "summary_sha256": m.get("summary_sha256"),
        "sources": "U.S. Census Bureau TIGER/Line 2024, ACS 2020–2024 5-year, 2020 centers of population and urban areas; stores © OpenStreetMap contributors (ODbL), retrieved " + m.get("vintages", {}).get("osm_retrieved", "") + "; elevation: Terrain Tiles (Mapzen, on AWS Open Data) from USGS 3DEP, SRTM and GMTED.",
    }
    return v, stores, cands, meta


if not args.placeholder and not pathlib.Path(args.real).exists():
    sys.exit(f"build_scene: {args.real} not found. Run the analysis first, or pass --placeholder for prototype data.")
vals, stores, cands, meta = placeholder_values() if args.placeholder else load_real(args.real)
vals = vals.set_index("geoid").reindex(tr.GEOID).reset_index().rename(columns={"index": "geoid", "GEOID": "geoid"})

# ------------------------------------------------------------- geometry
simp = mapshaper(tr[["GEOID", "county", "geometry"]],
                 "-simplify visvalingam weighted interval=50 keep-shapes", "tracts")
simp = simp.set_index("GEOID").reindex(tr.GEOID).reset_index()
counties = mapshaper(tr[["county", "geometry"]], "-simplify visvalingam weighted interval=50 keep-shapes -dissolve county", "counties")
island = shapely.union_all(counties.geometry.values).buffer(0)

# A constrained Delaunay triangulation adds no new vertices, so the top faces
# index straight into the ring vertex stream: positions are stored once.
tri_idx, ring_pos, ring_len, ring_id = [], [], [], []
base = 0


def ring_index(rings, start):
    look, k = {}, start
    for r in rings:
        for x, y in r:
            look.setdefault((int(x), int(y)), k)
            k += 1
    return look


for i, g in enumerate(simp.geometry):
    tid = i + 1
    for p in polys(g):
        rings = [ring_q(p.exterior.coords)] + [ring_q(h.coords) for h in p.interiors]
        rings = [r for r in rings if len(r) >= 3]
        if not rings:
            continue
        look = ring_index(rings, base)
        v_, ix = triangulate(rings)
        remap = np.array([look[(int(x), int(y))] for x, y in v_], np.uint32)
        tri_idx.append(remap[ix])
        for r in rings:
            ring_pos.append(r); ring_len.append(len(r)); ring_id.append(tid)
            base += len(r)

tri_idx = np.concatenate(tri_idx)
ring_pos = np.concatenate(ring_pos)
print("tract verts", base, "tris", len(tri_idx) // 3, "ring pts", len(ring_pos))

# island outline (for the diorama wall) and the Benton/Washington line
isl_pos, isl_len = [], []
for p in polys(island):
    r = ring_q(p.exterior.coords)
    isl_pos.append(r); isl_len.append(len(r))
isl_pos = np.concatenate(isl_pos)
bw = counties.geometry.iloc[0].boundary.intersection(counties.geometry.iloc[1].boundary)
cl_pos, cl_len = [], []
for ln in lines(shapely.line_merge(bw) if not bw.is_empty else bw):
    r = ring_q(list(ln.coords))
    cl_pos.append(r); cl_len.append(len(r))
cl_pos = np.concatenate(cl_pos) if cl_pos else np.zeros((0, 2), np.int16)

# roads: interstate/US divided (S1100) + US & state highways (S1200)
rd = gpd.read_file(RAW / "tiger" / "tl_2024_05_prisecroads.zip")
rd = rd[(rd.MTFCC == "S1100") | rd.RTTYP.isin(["U", "S"])]
rd = gpd.clip(rd.to_crs(4269), gpd.GeoSeries([island], crs=4326).to_crs(4269).buffer(0.002))
rd["cls"] = np.where(rd.MTFCC == "S1100", 1, 2)
rd = mapshaper(rd[["cls", "geometry"]], "-dissolve cls -simplify visvalingam interval=60", "roads")
road_pos, road_len, road_cls = [], [], []
for c, g in zip(rd.cls, rd.geometry):
    for ln in lines(shapely.line_merge(g) if g.geom_type == "MultiLineString" else g):
        a = np.asarray(ln.coords)[:, :2]
        x, y = q(a[:, 0], a[:, 1])
        pts = np.stack([x, y], 1)
        k = np.ones(len(pts), bool); k[1:] = np.any(pts[1:] != pts[:-1], 1)
        pts = pts[k]
        if len(pts) >= 2:
            road_pos.append(pts); road_len.append(len(pts)); road_cls.append(int(c))
road_pos = np.concatenate(road_pos)
print("road pts", len(road_pos), "lines", len(road_len))

# lakes over 0.5 km²
wat = gpd.GeoDataFrame(pd_concat := __import__("pandas").concat(
    [gpd.read_file(RAW / "tiger" / f"tl_2024_{c}_areawater.zip") for c in ("05007", "05143")]), crs=4269)
wat = wat[wat.AWATER > 500_000]
wat = mapshaper(wat[["geometry"]], "-dissolve -simplify visvalingam interval=90 keep-shapes", "water")
lake_pos, lake_idx, lb = [], [], 0
for g in wat.geometry:
    for p in polys(g.intersection(island)):
        rings = [ring_q(p.exterior.coords)] + [ring_q(h.coords) for h in p.interiors]
        rings = [r for r in rings if len(r) >= 3]
        if not rings:
            continue
        look = ring_index(rings, lb)
        v_, ix = triangulate(rings)
        remap = np.array([look[(int(x), int(y))] for x, y in v_], np.uint32)
        lake_idx.append(remap[ix])
        for r in rings:
            lake_pos.append(r); lb += len(r)
lake_pos = np.concatenate(lake_pos); lake_idx = np.concatenate(lake_idx)
print("lake verts", len(lake_pos))

# cities (labels drawn as HTML so no glyph tiles are needed)
pl = gpd.read_file(RAW / "tiger" / "tl_2024_05_place.zip")
cities = []
for n in ["Bentonville", "Rogers", "Springdale", "Fayetteville", "Siloam Springs", "Lowell"]:
    r = pl[(pl.NAME == n) & (pl.LSAD == "25")].iloc[0]
    x, y = to_norm(float(r.INTPTLON), float(r.INTPTLAT))
    cities.append({"name": n, "x": round(x, 4), "y": round(y, 4)})

# --------------------------------------------------------------- terrain
grids = {n: np.load(cache / f"dem_grid_{n}.npy") for n in (512, 1024)}
emin = math.floor(min(float(g.min()) for g in grids.values()))
ids1024 = None
from rasterio import features as rfeatures
from rasterio.transform import from_bounds


def raster_ids(n):
    tf = from_bounds(-1, -1, 1, 1, n, n)
    shapes = []
    for i, g in enumerate(simp.geometry):
        x, y = to_norm(0, 0)
        shapes.append((shapely.transform(g, lambda c: np.stack(to_norm(c[:, 0], c[:, 1]), 1)), i + 1))
    return rfeatures.rasterize(shapes, out_shape=(n, n), transform=tf, fill=0, dtype="uint8")


tract_elev = {}
for n, g in grids.items():
    ids = raster_ids(n)
    if n == 1024:
        ids1024 = ids
    inside = ids > 0
    # dilate the mask a few px so edge walls sample true heights
    m = inside.copy()
    for _ in range(4):
        m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    qv = np.clip(np.round(g - emin), 0, 65535).astype(np.uint16)
    qv[~m] = int(np.median(qv[inside]))  # invisible outside: flat = compresses to ~nothing
    rgb = np.zeros((n, n, 3), np.uint8)
    rgb[..., 0] = qv >> 8
    rgb[..., 1] = qv & 255
    p = OUT / f"dem{n}.webp"
    Image.fromarray(rgb, "RGB").save(p, "WEBP", lossless=True, method=6, quality=100)
    print(p.name, p.stat().st_size, "bytes")

for i in range(len(tr)):
    sel = grids[1024][ids1024 == i + 1]
    tract_elev[i + 1] = (float(sel.max()) if sel.size else emin, float(sel.mean()) if sel.size else emin)

# ------------------------------------------------------------ attributes
mx = float(np.nanmax(vals.metric.values)) or 1.0
mx2 = float(np.nanmax(vals.metric2.values)) if "metric2" in vals and vals.metric2.notna().any() else 1.0
has3 = "fah_hi" in vals and vals.fah_hi.notna().any()
mx3 = float(np.nanmax((vals.fah_lo + vals.fah_hi).values) / 2) if has3 else 1.0   # height: midpoint of the analysis range
# extruded whole tracts show density, so big rural tracts don't read as big markets
has3d = has3 and "ALAND" in vals and vals.ALAND.notna().all() and (vals.ALAND > 0).all()
dens = ((vals.fah_lo + vals.fah_hi) / 2 / (vals.ALAND / 2589988.11)) if has3d else None
mx3d = float(np.nanmax(dens.values)) if has3d else 1.0
# colour: the spending classes as the analysis defines them (spend_classes in the export: full tract areas in
# EPSG:3433, 5 quantile classes), so a tract is the same blue in 3D, on the web map and in print
spend_cls, spend_labels = {}, None
if not args.placeholder:
    _ex = json.loads(pathlib.Path(args.real).read_text(encoding="utf-8"))
    if _ex.get("spend_classes"):
        spend_labels = list(_ex["spend_classes"]["labels"])
        spend_cls = {str(f["properties"]["geoid"] if "geoid" in f["properties"] else f["properties"]["GEOID"]): int(f["properties"]["spend_cls"])
                     for f in _ex["tracts"]["features"] if f["properties"].get("spend_cls") is not None}
tracts = []
for i, r in vals.iterrows():
    cx, cy = to_norm(float(r.cx), float(r.cy))
    d = None if r.dist_mi is None or (isinstance(r.dist_mi, float) and math.isnan(r.dist_mi)) else float(r.dist_mi)
    tracts.append({
        "id": i + 1, "geoid": r.geoid, "name": str(tr.NAME[i]), "county": tr.county[i],
        "pop": None if r["pop"] is None else int(r["pop"]),
        "hh_noveh": None if r.hh_noveh is None else int(r.hh_noveh),
        "med_hhinc": None if r.med_hhinc is None or (isinstance(r.med_hhinc, float) and math.isnan(r.med_hhinc)) else int(r.med_hhinc),
        "dist_mi": d, "cls": int(r["cls"]) if "cls" in r and r["cls"] == r["cls"] else dist_class(d),
        "metric": None if r.metric is None or math.isnan(float(r.metric)) else round(float(r.metric), 2),
        "h": 0 if r.metric is None or math.isnan(float(r.metric)) else round(float(r.metric) / mx, 4),
        "cx": round(cx, 4), "cy": round(cy, 4),
        **({"drive_mi": round(float(r["dist_drive_mi"]), 2)} if "dist_drive_mi" in r and r["dist_drive_mi"] is not None and r["dist_drive_mi"] == r["dist_drive_mi"] else {}),
        "emax": round(tract_elev[i + 1][0] - emin, 1), "emean": round(tract_elev[i + 1][1] - emin, 1),
        **({"m2": int(r["metric2"]), "h2": round(float(r["metric2"]) / mx2, 4)} if "metric2" in r and r["metric2"] == r["metric2"] and r["metric2"] is not None else {}),
        **({"fl": int(round(r["fah_lo"])), "fh": int(round(r["fah_hi"])), "h3": round((float(r["fah_lo"]) + float(r["fah_hi"])) / 2 / mx3, 4)}
           if has3 and r["fah_hi"] == r["fah_hi"] and r["fah_lo"] == r["fah_lo"] else {}),
        **({"h3d": round(float(dens[i]) / mx3d, 4)} if has3d else {}),
        **({"sc": int(spend_cls[r.geoid])} if r.geoid in spend_cls else {}),
        **{k: bool(r[k]) for k in ("urban", "low_income", "low_access", "la_uncert", "lila", "veh_flag", "veh_uncert") if k in r and r[k] is not None and r[k] == r[k]},
    })

from shapely.geometry import Point
for s in stores:
    s["x"], s["y"] = [round(float(v), 4) for v in to_norm(s["lon"], s["lat"])]
    s["in"] = int(island.buffer(0.002).contains(Point(s["lon"], s["lat"])))  # shown on the map only inside the two counties
for c in cands:
    c["x"], c["y"] = [round(float(v), 4) for v in to_norm(c["lon"], c["lat"])]
    gi = {t["geoid"]: t["id"] for t in tracts}
    c["served"] = [gi[g] for g in c.get("served_geoids", []) if g in gi]
    hit = tr.geometry.contains(Point(c["lon"], c["lat"]))           # the tract the site stands in: its ring sits on that tract's column top
    c["tract"] = int(hit.values.argmax()) + 1 if hit.any() else 0

doc = {
    "meta": {**meta, **({"spend_labels": spend_labels} if spend_labels else {}), "frame": {"lon0": LON0, "lat0": LAT0, "half_side_m": S, "kx": KX, "ky": KY},
             "emin": emin, "metric_max": mx, "metric2_max": mx2, "metric3_max": mx3 if has3 else None},
    "tracts": tracts, "stores": stores, "candidates": cands, "cities": cities,
}


# ------------------------------------------------------------ binary pack
def delta(a):
    """Delta code an (N,2) int16 stream per channel, wrapping like Int16Array."""
    a = a.astype(np.int32)
    d = np.diff(a, axis=0, prepend=np.zeros((1, 2), np.int32))
    return ((d + 32768) % 65536 - 32768).astype(np.int16)


def idx_delta(a):
    """Triangle indices as int16 deltas (neighbouring triangles share vertices)."""
    a = a.astype(np.int64)
    d = np.diff(a, prepend=0)
    assert np.abs(d).max() < 32768
    return d.astype(np.int16)


bufs = [
    ("tri_idx", idx_delta(tri_idx), "i16d1"),
    ("ring_pos", delta(ring_pos), "i16d"), ("ring_len", np.asarray(ring_len, np.uint16), "u16"), ("ring_id", np.asarray(ring_id, np.uint8), "u8"),
    ("isl_pos", delta(isl_pos), "i16d"), ("isl_len", np.asarray(isl_len, np.uint16), "u16"),
    ("cl_pos", delta(cl_pos), "i16d"), ("cl_len", np.asarray(cl_len, np.uint16), "u16"),
    ("road_pos", delta(road_pos), "i16d"), ("road_len", np.asarray(road_len, np.uint16), "u16"), ("road_cls", np.asarray(road_cls, np.uint8), "u8"),
    ("lake_pos", delta(lake_pos), "i16d"), ("lake_idx", idx_delta(lake_idx), "i16d1"),
]
blob, table = bytearray(), {}
for name, arr, kind in bufs:
    while len(blob) % 4:
        blob.append(0)
    table[name] = [kind, len(blob), int(arr.size)]
    blob += np.ascontiguousarray(arr).astype(arr.dtype.newbyteorder("<")).tobytes()
doc["buffers"] = table
js = json.dumps(doc, separators=(",", ":"), ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)).encode()
pad = (-(8 + len(js))) % 4
raw = b"NWA3" + struct.pack("<I", len(js)) + js + b" " * pad + bytes(blob)
gz = gzip.compress(raw, 9, mtime=0)
(OUT / "scene.bin.gz").write_bytes(gz)
print("scene raw", len(raw), "json", len(js), "geom", len(blob), "gz", len(gz))
