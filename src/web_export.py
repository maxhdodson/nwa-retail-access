"""Web export for the 3D view (docs/3d): one JSON file in WGS84 (EPSG:4326).

    outputs/web/nwa_3d_export.json
      meta        vintages, distance method, height metric and its definition
      tracts      GeoJSON FeatureCollection, one feature per census tract
      stores      list of {lon, lat, name, type, city}
      candidates  list of ranked candidate sites

Every number is copied from the analysis layers in outputs/nwa_retail_access.gpkg;
nothing is recomputed here.
"""
import hashlib
import json
from pathlib import Path

import geopandas as gpd

from market import money_range, spend_classes, store_label, store_owner

ROOT = Path(__file__).resolve().parents[1]
GPKG = ROOT / "outputs" / "nwa_retail_access.gpkg"
OUT = ROOT / "outputs" / "web" / "nwa_3d_export.json"

DIST_BREAKS = [(0.5, "under 0.5 mi"), (1, "0.5-1 mi"), (2, "1-2 mi"), (5, "2-5 mi"), (float("inf"), "5+ mi")]


def dist_class(d: float) -> str:
    return next(label for cut, label in DIST_BREAKS if d < cut)


def _num(v, nd=None):
    if v is None or v != v:  # NaN
        return None
    return round(float(v), nd) if nd is not None else int(v)


def build() -> Path:
    summary = json.loads((ROOT / "outputs" / "summary.json").read_text())
    manifest = json.loads((ROOT / "data" / "raw" / "MANIFEST.json").read_text())
    tr = gpd.read_file(GPKG, layer="tracts_access")
    st = gpd.read_file(GPKG, layer="grocery_stores")
    cs = gpd.read_file(GPKG, layer="candidate_sites")
    ring = gpd.read_file(GPKG, layer="site_service_area_1mi")

    spend_cls, spend_cuts, spend_labels = spend_classes(tr)  # the same classes as the 2D map and the print maps
    tr["spend_cls"] = spend_cls
    tr_w = tr.to_crs(4326)
    tr_w["geometry"] = tr_w.geometry.simplify(0.0001, preserve_topology=True)
    feats = []
    for r in tr_w.itertuples():
        feats.append({
            "type": "Feature",
            "geometry": json.loads(gpd.GeoSeries([r.geometry]).to_json())["features"][0]["geometry"],
            "properties": {
                "geoid": r.GEOID, "name": r.NAMELSAD, "county": r.county, "spend_cls": int(r.spend_cls),
                "pop": _num(r.pop), "hh_noveh": _num(r.nocar_hh), "med_hhinc": _num(r.med_inc),
                "dist_mi": _num(r.dist_mi, 2), "dist_class": dist_class(r.dist_mi),
                "near_store": store_label(r.near_store), "thresh_mi": _num(r.thresh_mi, 1),
                "urban": bool(r.urban), "low_income": bool(r.low_income),
                "low_access": bool(r.low_access), "la_uncert": bool(r.la_uncert), "lila": bool(r.lila),
                "veh_flag": bool(r.veh_flag), "veh_uncert": bool(r.veh_uncert), "veh_possible": bool(r.veh_possible),
                "nocar_far": _num(r.nocar_far), "nocar_far_moe": _num(r.nocar_far_moe, 0),
                "la_pop": _num(r.la_pop), "la_share": _num(r.la_share, 3),
                "dist_drive_mi": _num(getattr(r, "dist_drive_mi", None), 2),
                "low_access_drive": bool(getattr(r, "low_access_drive", False)),
                "cx": round(r.pw_lon, 6), "cy": round(r.pw_lat, 6),
            },
        })

    # tracts each site's 1-mile service circle touches (for highlighting in 3D)
    ring = ring.to_crs(tr.crs)
    hit = gpd.sjoin(tr[["GEOID", "geometry"]], ring[["rank", "geometry"]], predicate="intersects")
    served = hit.groupby("rank").GEOID.apply(lambda s: sorted(s)).to_dict()

    mk = {m["rank"]: m for m in summary.get("market", {}).get("sites", [])}
    appr = summary.get("pipeline", {}).get("sensitivity", {}).get("with_approved", {})
    areas = summary["site_selection"].get("areas", [])
    area_of = {r: a["name"] for a in areas for r in a["ranks"]}
    tiers = {1: "Tier A", 2: "Tier B", 3: "Tier C"}
    cands = []
    for r in cs.sort_values("rank").itertuples():
        m = mk.get(int(r.rank), {})
        ap = appr.get(str(int(r.rank)), {})
        cands.append({
            "rank": int(r.rank), "lon": round(r.lon, 6), "lat": round(r.lat, 6), "area": r.place,
            "score": _num(r.score), "pop_served": _num(r.pop_served),
            "nocar_hh_served": _num(r.nocar_hh), "pov_pop_served": _num(r.pov_pop),
            "nearest_store": store_label(r.near_store), "nearest_mi": _num(r.store_mi, 2),
            "area_name": area_of.get(int(r.rank), ""), "tier": tiers.get(m.get("tier"), ""),
            "alone_lo": _num(m.get("alone_lo")), "alone_hi": _num(m.get("alone_hi")),
            "spend_lo": _num(m.get("spend_lo")), "spend_hi": _num(m.get("spend_hi")),
            "approved_lo": _num(ap.get("alone_lo")), "approved_hi": _num(ap.get("alone_hi")),
            # the market first (editor's pass): spending captured if built next, tier, area
            "why": (f"{money_range(m['alone_lo'], m['alone_hi'])} of residents' food-at-home spending captured if "
                    f"built next (estimate). {tiers.get(m.get('tier'), '')}, in the opportunity area {area_of.get(int(r.rank), '')}; "
                    f"the nearest store today is {r.store_mi:.1f} mi away.") if m else "",
            "served_geoids": served.get(r.rank, []),
        })

    stores = [{"lon": round(r.lon, 6), "lat": round(r.lat, 6), "name": store_owner(r.name) or r.name, "type": r.store_type,
               "city": r.city or "", "in_study": bool(r.in_study)} for r in st.itertuples()]

    osm_date = manifest.get("osm/overpass_grocery_nwa.json", {}).get("downloaded", "")
    doc = {
        "meta": {
            "metric_field": "la_pop",
            "metric_label": "People beyond the USDA cutoff",
            "metric_def": ("Residents of the tract's block groups whose population-weighted centroid is farther "
                           "than 1 mile (urban) or 10 miles (rural) in a straight line from a full grocery store."),
            "score_def": ("Greedy maximal-covering score: people newly within 1 mile of the site, weighted "
                          "1 per resident, +1 per resident below poverty, +2 per household without a car."),
            "dist_classes": [label for _, label in DIST_BREAKS],
            "distance_method": ("Straight-line miles from the 2020 population-weighted centroid to the nearest "
                                "full grocery store in OpenStreetMap, NAD83 / Arkansas North (EPSG:3433)."),
            "vintages": {"acs": "ACS 2020-2024 5-year", "tiger": "TIGER/Line 2024",
                         "centroids": "2020 Census centers of population", "urban_areas": "2020 Census urban areas",
                         "osm_retrieved": osm_date},
            "headline": summary["block_groups"] if "block_groups" in summary else {},
            "crs": "EPSG:4326",
            "summary_sha256": hashlib.sha256((ROOT / "outputs" / "summary.json").read_bytes()).hexdigest()[:12],
            "built_from_osm_snapshot": osm_date,
            "stats": "outputs/summary.json (same source as the README and the 2D map)",
            "built_from": "outputs/nwa_retail_access.gpkg",
        },
        "spend_classes": {"cuts_usd_per_sqmi": [round(c) for c in spend_cuts], "labels": spend_labels},
        "areas": areas,
        "recommended": summary["site_selection"].get("recommended", {}),
        "tracts": {"type": "FeatureCollection", "features": feats},
        "stores": stores,
        "candidates": cands,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False), encoding="utf-8", newline="\n")
    return OUT


if __name__ == "__main__":
    p = build()
    print(p, p.stat().st_size, "bytes")
