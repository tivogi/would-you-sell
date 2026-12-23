"""Puts the pictures of one screen side by side: python e2e/sheet.py desk 3"""

import sys
from pathlib import Path

from PIL import Image

OUT = Path(__file__).parent / "out"
name, wide = sys.argv[1], int(sys.argv[2])
shots = [Image.open(OUT / f"{name}-{n}.png") for n in (1, 2, 3, 4, 6, 7, 10, 11, 12, 13)]
shots.append(Image.open(OUT / f"{name}-14.png"))
w, h = shots[0].size
k = min(1, 1980 / wide / w)
w, h = int(w * k), int(h * k)
sheet = Image.new("RGB", (wide * (w + 8), -(-len(shots) // wide) * (h + 8)), "white")
for i, shot in enumerate(shots):
    sheet.paste(shot.resize((w, h)), (i % wide * (w + 8), i // wide * (h + 8)))
sheet.save(OUT / f"sheet-{name}.png")
