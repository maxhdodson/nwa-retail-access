"""README hero image: a headless-browser screenshot of the web map (docs/webmap-preview.jpg).

Uses a locally installed Edge or Chrome; if neither is found the step is skipped and
the committed image stays. The image stores a hash of the page it shows (JPEG
comment), so it's only re-captured when docs/index.html actually changes.
"""
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
OUT = ROOT / "docs" / "webmap-preview.jpg"
BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "msedge", "google-chrome", "chromium", "chrome",
]


def browser() -> str | None:
    for b in BROWSERS:
        if Path(b).exists() or shutil.which(b):
            return b
    return None


def page_hash() -> str:
    return hashlib.sha256(PAGE.read_bytes()).hexdigest()[:16]


def main(force: bool = False) -> Path | None:
    h = page_hash()
    if OUT.exists() and not force:
        if Image.open(OUT).info.get("comment", b"").decode(errors="ignore") == h:
            return None  # already shows this page
    exe = browser()
    if not exe:
        print("    (no Edge/Chrome found; keeping the existing preview image)")
        return None
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "shot.png"
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={tmp}", "--window-size=1280,800",
                        "--virtual-time-budget=10000", f"--screenshot={png}", PAGE.as_uri()],
                       check=True, capture_output=True, timeout=120)
        # the map fills the top 656 px of a 1280x800 window; the text section starts below it
        im = Image.open(png).convert("RGB").crop((0, 0, 1280, 656)).resize((1200, 615), Image.LANCZOS)
    im.save(OUT, quality=86, optimize=True, comment=h.encode())
    return OUT


if __name__ == "__main__":
    import sys
    print(main(force="--force" in sys.argv))
