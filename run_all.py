"""Run the whole project end to end: download -> analysis -> maps -> tests.

    python run_all.py           # uses cached raw data if present
    python run_all.py --3d      # also rebuild the 3D scene (needs requirements-3d.txt + Node)
    python run_all.py --refresh # re-download everything (new dated OSM snapshot;
                                # the previous one is kept as overpass_grocery_nwa_<date>.json)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import analysis  # noqa: E402
import download  # noqa: E402
import network  # noqa: E402
import preview  # noqa: E402
import static_maps  # noqa: E402
import web_export  # noqa: E402
import web_map  # noqa: E402

if __name__ == "__main__":
    print("1/5 Downloading public data")
    download.main(force="--refresh" in sys.argv)
    network.fetch(force="--refresh" in sys.argv)
    print("2/5 Running the access analysis")
    analysis.run()
    print("3/5 Rendering static maps")
    for p in static_maps.main():
        print("   ", p.relative_to(ROOT))
    print("4/5 Building the interactive map")
    print("   ", web_map.main().relative_to(ROOT))
    print("    3D export:", web_export.build().relative_to(ROOT))
    shot = preview.main()  # README hero; only re-captured when the page changed
    if shot:
        print("    preview:", shot.relative_to(ROOT))
    if "--3d" in sys.argv:
        print("    Rebuilding the 3D scene (docs/3d/data) from the export")
        cache = ROOT / "scripts" / "3d" / ".cache"
        s3d = ROOT / "scripts" / "3d"
        if not (cache / "dem_grid_1024.npy").exists():
            subprocess.check_call([sys.executable, str(s3d / "fetch_dem.py"), str(cache)])
        subprocess.check_call([sys.executable, str(s3d / "build_scene.py"), "--cache", str(cache),
                               "--real", str(ROOT / "outputs" / "web" / "nwa_3d_export.json")])
    print("5/5 Running reconciliation tests")
    sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q", str(ROOT / "tests")]))
