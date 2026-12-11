"""Road-network (driving) distance, kept as a comparison to the straight-line measure.

The drive network comes from OpenStreetMap through OSMnx, once, for the same box as
the store query. It is stored as a small dated snapshot of nodes and edge lengths
(data/raw/osm/drive_network_nwa.npz) so rebuilds are reproducible and fast.

Distance from each population-weighted centroid = straight hop to the nearest road
node + shortest road path to the node nearest any store + straight hop to the store.
The network is treated as two-way (one-way streets ignored), which slightly
understates some urban trips.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REL = "osm/drive_network_nwa.npz"
SNAP = RAW / REL
BBOX = (-94.80, 35.59, -93.60, 36.66)  # left, bottom, right, top; same as the store query
PROJ = "EPSG:3433"
FT_PER_MI = 5280.0


def fetch(force: bool = False) -> Path:
    if SNAP.exists() and not force:
        return SNAP
    import osmnx as ox  # only needed to (re)build the snapshot

    ox.settings.use_cache = True
    ox.settings.cache_folder = str(RAW / "osm" / ".osmnx_cache")
    ox.settings.requests_timeout = 300
    print("OSM: downloading the drive network with OSMnx (several Overpass requests)")
    g = ox.graph_from_bbox(BBOX, network_type="drive", simplify=True, retain_all=False)
    g = ox.project_graph(g, to_crs=PROJ)
    ids = list(g.nodes)
    pos = {n: i for i, n in enumerate(ids)}
    xy = np.array([[g.nodes[n]["x"], g.nodes[n]["y"]] for n in ids], dtype=np.float64)
    best: dict[tuple[int, int], float] = {}
    for u, v, d in g.edges(data=True):
        a, b = sorted((pos[u], pos[v]))
        ln = float(d["length"])  # metres in OSMnx
        if (a, b) not in best or ln < best[(a, b)]:
            best[(a, b)] = ln
    e = np.array(list(best.keys()), dtype=np.int32)
    ln_ft = np.array(list(best.values())) / 0.3048006096  # US survey feet, like EPSG:3433
    if SNAP.exists():
        man = json.loads((RAW / "MANIFEST.json").read_text())
        old = man.get(REL, {}).get("downloaded", "undated")
        SNAP.replace(SNAP.with_name(f"drive_network_nwa_{old}.npz"))
    np.savez_compressed(SNAP, xy=xy.astype(np.float32), edges=e, length_ft=ln_ft.astype(np.float32))
    sys.path.insert(0, str(ROOT / "src"))
    import download
    man = download.load_manifest()
    download.record(man, REL, "https://overpass-api.de/api/interpreter",
                    f"OSMnx {ox.__version__} drive network, {len(xy)} nodes, {len(e)} edges, bbox {BBOX}; "
                    "(c) OpenStreetMap contributors, ODbL")
    print(f"  saved {SNAP.name}: {len(xy):,} nodes, {len(e):,} edges ({date.today()})")
    return SNAP


class DriveNetwork:
    def __init__(self, path: Path = SNAP):
        z = np.load(path)
        self.xy = z["xy"].astype(np.float64)
        g = nx.Graph()
        g.add_weighted_edges_from((int(a), int(b), float(w)) for (a, b), w in zip(z["edges"], z["length_ft"]))
        # keep the largest connected piece so every origin can reach a store
        keep = max(nx.connected_components(g), key=len)
        self.g = g.subgraph(keep).copy()
        self.nodes = np.array(sorted(keep))
        self.tree = shapely.STRtree(shapely.points(self.xy[self.nodes]))

    def snap(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        pts = shapely.points(np.c_[x, y])
        idx = self.tree.query_nearest(pts, return_distance=False, all_matches=False)[1]
        node = self.nodes[idx]
        hop = np.hypot(self.xy[node, 0] - x, self.xy[node, 1] - y)
        return node, hop

    def nearest_store_miles(self, ox_: np.ndarray, oy: np.ndarray, st: gpd.GeoDataFrame) -> np.ndarray:
        s_node, s_hop = self.snap(st.geometry.x.values, st.geometry.y.values)
        # a virtual source joined to each store's node by its access hop
        g = self.g.copy()
        src = -1
        for n, h in zip(s_node, s_hop):
            n = int(n)
            if not g.has_edge(src, n) or g[src][n]["weight"] > h:
                g.add_edge(src, n, weight=float(h))
        dist = nx.single_source_dijkstra_path_length(g, src, weight="weight")
        o_node, o_hop = self.snap(ox_, oy)
        return np.array([dist[int(n)] for n in o_node]) / FT_PER_MI + o_hop / FT_PER_MI


if __name__ == "__main__":
    p = fetch(force="--force" in sys.argv)
    n = DriveNetwork(p)
    print(n.g.number_of_nodes(), "nodes in the main component")
