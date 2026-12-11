"""Link-preview (Open Graph) card, 1200 x 630: docs/og-image.jpg.

Navy headline on a light band at left; a crop of print map 2 (the yellow candidate
sites) at right with rounded corners and a soft shadow. Built from maps/02 and
outputs/summary.json. It needs Segoe UI (ships with Windows); without it the step is
skipped and the committed image stays.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "og-image.jpg"
W, H = 1200, 630
BG, NAVY, GRAY2 = (245, 245, 247), (4, 30, 66), (110, 110, 115)
FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
HEAD, BODY = FONTS / "seguisb.ttf", FONTS / "segoeui.ttf"


def wrap(draw, text, font, width):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=font) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def main() -> Path | None:
    if not (HEAD.exists() and BODY.exists()):
        print("    (Segoe UI not found; keeping the existing og image)")
        return None
    mk = json.loads((ROOT / "outputs" / "summary.json").read_text())["market"]
    sig2 = lambda v: f"{float(f'{v / 1e6:.2g}'):g}"
    tot = f"${sig2(sum(m['spend_lo'] for m in mk['sites']))}–{sig2(sum(m['spend_hi'] for m in mk['sites']))}M"
    card = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(card)
    left, text_w = 64, int(W * 0.45) - 64 - 16

    head = ImageFont.truetype(str(HEAD), 50)
    lines = wrap(d, "Where should the next grocery store go in Northwest Arkansas?", head, text_w)
    assert len(lines) <= 4, lines
    sub = ImageFont.truetype(str(BODY), 23)
    small = ImageFont.truetype(str(BODY), 19)
    sublines = wrap(d, f"10 sites · residents' grocery spending captured: {tot} a year (estimate)", sub, text_w)
    block = len(lines) * 58 + 22 + len(sublines) * 32 + 34
    y = (H - block) // 2
    for ln in lines:
        d.text((left, y), ln, font=head, fill=NAVY)
        y += 58
    y += 22
    for ln in sublines:
        d.text((left, y), ln, font=sub, fill=GRAY2)
        y += 32
    y += 8
    d.text((left, y), "Interactive 2D/3D map · site and parcel screen", font=small, fill=GRAY2)

    # right: map 2 around the city corridor, where the candidate sites are. The window sits
    # inside the study area (all map, no white outside it) and clear of the edge city labels.
    m = Image.open(ROOT / "maps" / "02_candidate_sites.png").convert("RGB")
    mw, mh = m.size
    crop = m.crop((int(mw * 0.150), int(mh * 0.185), int(mw * 0.420), int(mh * 0.620)))
    box_h = H - 2 * 48
    box_w = round(crop.width * box_h / crop.height)
    crop = crop.resize((box_w, box_h), Image.LANCZOS)
    x0, y0 = W - 56 - box_w, 48
    mask = Image.new("L", (box_w, box_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, box_w - 1, box_h - 1), radius=18, fill=255)
    shadow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shadow).rounded_rectangle((x0, y0 + 8, x0 + box_w, y0 + box_h + 8), radius=18, fill=46)
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    card = Image.composite(Image.new("RGB", (W, H), NAVY), card, shadow)
    card.paste(crop, (x0, y0), mask)
    card.save(OUT, quality=88, optimize=True)
    return OUT


if __name__ == "__main__":
    print(main())
