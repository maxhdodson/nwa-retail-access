"""Build the self-hosted elevation grid for the 3D scene.

Source: AWS Terrain Tiles (Mapzen "terrarium" encoding, keyless open data,
https://registry.opendata.aws/terrain-tiles/). US data there is USGS 3DEP.
We fetch the z11 tiles covering the square scene domain once (42 tiles),
mosaic them and resample onto the scene's local grid at 256/512/1024 px,
saved as float32 .npy in the cache dir. build_scene.py masks and encodes them.
Usage:  python scripts/3d/fetch_dem.py <cache_dir>
"""
import io, json, math, sys, pathlib, urllib.request
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import S, LON_MIN, LAT_MIN, LON_MAX, LAT_MAX, from_norm

Z = 11
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
OUT = pathlib.Path(__file__).resolve().parents[2] / "docs" / "3d" / "data"
cache = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "dem_cache")
cache.mkdir(parents=True, exist_ok=True)


def tile_xy(lon, lat, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n
    return x, y


x0, y0 = tile_xy(LON_MIN, LAT_MAX, Z)
x1, y1 = tile_xy(LON_MAX, LAT_MIN, Z)
tx0, ty0, tx1, ty1 = int(x0), int(y0), int(x1), int(y1)
W, H = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
mosaic = np.zeros((H, W), np.float32)
for ty in range(ty0, ty1 + 1):
    for tx in range(tx0, tx1 + 1):
        f = cache / f"{Z}_{tx}_{ty}.png"
        if not f.exists():
            req = urllib.request.Request(URL.format(z=Z, x=tx, y=ty), headers={"User-Agent": "portfolio-dem-prep/1.0"})
            f.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        a = np.asarray(Image.open(f).convert("RGB"), np.float32)
        e = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
        mosaic[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = e
print("tiles", (tx1 - tx0 + 1) * (ty1 - ty0 + 1), "mosaic", mosaic.shape)


def sample(n):
    """n x n grid over the domain; row 0 = north (texture v=0 at top)."""
    c = (np.arange(n) + 0.5) / n * 2 - 1
    gx, gy = np.meshgrid(c, -c)
    lon, lat = from_norm(gx, gy)
    px, py = tile_xy(lon, lat, Z)
    px = px - tx0 * 1.0
    py = py - ty0 * 1.0
    px, py = px * 256 - 0.5, py * 256 - 0.5
    ix, iy = np.floor(px).astype(int), np.floor(py).astype(int)
    fx, fy = px - ix, py - iy
    ix = np.clip(ix, 0, W - 2); iy = np.clip(iy, 0, H - 2)
    m = mosaic
    v = (m[iy, ix] * (1 - fx) * (1 - fy) + m[iy, ix + 1] * fx * (1 - fy)
         + m[iy + 1, ix] * (1 - fx) * fy + m[iy + 1, ix + 1] * fx * fy)
    return v


for n in (256, 512, 1024):
    np.save(cache / f"dem_grid_{n}.npy", sample(n).astype(np.float32))
    print("saved grid", n)
