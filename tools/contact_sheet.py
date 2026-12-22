"""Build a labelled contact sheet from stills named t<seconds>.png (as tools/snap.mjs writes them).

    .venv/Scripts/python.exe -I tools/contact_sheet.py [stills_dir] [out.png] [--cols 12] [--width 180]

Each thumbnail gets its second in a black box with yellow text in the top-left corner, like the
guide's sheets. Sheets with more than --per-sheet stills are split into numbered files.
"""
import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def load_font(size: int) -> ImageFont.ImageFont:
    for f in (ROOT / "coded-short/assets/fonts/Poppins-Bold.ttf", Path("C:/Windows/Fonts/arialbd.ttf")):
        if f.exists():
            return ImageFont.truetype(str(f), size)
    return ImageFont.load_default()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stills", nargs="?", default=str(ROOT / "coded-short/out/stills"))
    ap.add_argument("out", nargs="?", default=str(ROOT / "coded-short/out/sheets/sheet.png"))
    ap.add_argument("--cols", type=int, default=12)
    ap.add_argument("--width", type=int, default=180)
    ap.add_argument("--per-sheet", type=int, default=48)
    a = ap.parse_args()

    files = sorted(Path(a.stills).glob("t*.png"), key=lambda p: float(re.sub(r"[^0-9.]", "", p.stem) or 0))
    if not files:
        raise SystemExit(f"no t*.png stills in {a.stills}")
    font = load_font(max(12, a.width // 10))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    chunks = [files[i : i + a.per_sheet] for i in range(0, len(files), a.per_sheet)]
    for n, chunk in enumerate(chunks, 1):
        with Image.open(chunk[0]) as im0:
            h = round(a.width * im0.height / im0.width)
        rows = -(-len(chunk) // a.cols)
        sheet = Image.new("RGB", (a.cols * a.width, rows * h), "#202020")
        draw = ImageDraw.Draw(sheet)
        for i, f in enumerate(chunk):
            x, y = (i % a.cols) * a.width, (i // a.cols) * h
            with Image.open(f) as im:
                sheet.paste(im.convert("RGB").resize((a.width, h), Image.LANCZOS), (x, y))
            label = f"{float(re.sub(r'[^0-9.]', '', f.stem)):g}"
            box = draw.textbbox((x + 4, y + 2), label, font=font)
            draw.rectangle((x, y, box[2] + 6, box[3] + 4), fill="black")
            draw.text((x + 4, y + 2), label, fill="#FFE600", font=font)
        target = out if len(chunks) == 1 else out.with_name(f"{out.stem}-{n:02d}{out.suffix}")
        sheet.save(target)
        print(f"{len(chunk)} stills -> {target}")


if __name__ == "__main__":
    main()
