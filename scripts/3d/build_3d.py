"""Rebuild everything in docs/3d from the analysis outputs, in one command.

    python scripts/3d/build_3d.py            # after run_all.py / build.py
    python scripts/3d/build_3d.py --js-only  # just re-bundle app.js

Steps:
1. elevation tiles -> scripts/3d/.cache/dem (downloaded once, keyless AWS Terrain Tiles)
2. build_scene.py  -> docs/3d/data/{scene.bin.gz,dem512.webp,dem1024.webp}
   (reads outputs/web/nwa_3d_export.json and outputs/summary.json; fails if they are missing)
3. esbuild         -> docs/3d/app.js

Needs: requirements.txt + scripts/3d/requirements-3d.txt, and Node.js 18+ (npx).
mapshaper and esbuild are run at pinned versions through npx.
"""
import argparse, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / "scripts" / "3d"
CACHE = HERE / ".cache" / "dem"
MAPSHAPER = "mapshaper@0.8.21"
ESBUILD = "esbuild@0.25.12"


def npx():
    exe = shutil.which("npx") or shutil.which("npx.cmd")
    if not exe:
        sys.exit("build_3d: Node.js (npx) not found. Install Node 18+ to bundle the 3D page.")
    return exe


def run(cmd):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)


def write_meta():
    """Link-preview tags for docs/3d/index.html, from outputs/summary.json (no typed numbers).
    og:url and an absolute og:image use the published address from src/site_config.py, shared with
    docs/index.html; SITE_URL overrides it, and an empty SITE_URL leaves them out (relative og:image
    URLs don't render on LinkedIn or Slack)."""
    import json, re
    sys.path.insert(0, str(ROOT / "src"))
    from site_config import site_url
    s = json.loads((ROOT / "outputs" / "summary.json").read_text(encoding="utf-8"))
    rec = (s.get("site_selection") or {}).get("recommended") or {}
    tot = (s.get("market") or {}).get("total_captured")
    sig2 = lambda v: float(f"{v / 1e6:.2g}")
    desc = "The 10 proposed grocery sites in Benton and Washington counties, Arkansas, with the most spending captured in the model"
    if rec.get("place") and rec.get("alone_text"):
        desc += f"; #1, in {rec['place']}: {rec['alone_text']} if built next (estimate)"
    elif tot:
        desc += f"; all 10 built: ${sig2(tot[0]):g}–{sig2(tot[1]):g} million a year (estimate)"
    desc += ". An interactive 3D model on real terrain."
    tags = ['<meta property="og:title" content="Where should the next grocery store go? (3D)">',
            f'<meta property="og:description" content="{desc}">',
            '<meta name="twitter:card" content="summary_large_image">']
    site = site_url()
    if site:
        site += "3d/"
        tags += [f'<meta property="og:url" content="{site}">', f'<meta property="og:image" content="{site}preview.jpg">',
                 '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">']
    page = ROOT / "docs" / "3d" / "index.html"
    html = page.read_text(encoding="utf-8")
    new = re.sub(r"(<!-- og:begin[^>]*-->\n).*?(<!-- og:end -->)", lambda m: m.group(1) + "\n".join(tags) + "\n" + m.group(2), html, flags=re.S)
    new = re.sub(r"<title>.*?</title>", "<title>Where should the next grocery store go? (3D)</title>", new, count=1)
    page.write_text(new, encoding="utf-8", newline="\n")
    print("og tags:", f"absolute ({site})" if site else "without og:url/og:image (SITE_URL is empty)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--js-only", action="store_true")
    a = ap.parse_args()
    if not a.js_only:
        if not (CACHE / "dem_grid_1024.npy").exists():
            run([sys.executable, HERE / "fetch_dem.py", CACHE])
        # build_scene shells out to mapshaper; a small .cmd/.sh shim keeps its interface ("<mapshaper> args")
        shim = HERE / ".cache" / ("mapshaper.cmd" if sys.platform == "win32" else "mapshaper.sh")
        shim.parent.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            shim.write_text(f'@"{npx()}" --yes {MAPSHAPER} %*\r\n')
        else:
            shim.write_text(f'#!/bin/sh\nexec "{npx()}" --yes {MAPSHAPER} "$@"\n'); shim.chmod(0o755)
        run([sys.executable, HERE / "build_scene.py", "--cache", CACHE, "--mapshaper", f'"{shim}"'])
        write_meta()
    run([npx(), "--yes", ESBUILD, "scripts/3d/src/main.js", "--bundle", "--format=esm", "--minify",
         "--target=es2020", "--legal-comments=none", "--loader:.css=text", "--outfile=docs/3d/app.js"])


if __name__ == "__main__":
    main()
