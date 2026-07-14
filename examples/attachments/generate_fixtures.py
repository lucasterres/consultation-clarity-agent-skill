#!/usr/bin/env python3
"""Generate unmistakably synthetic raster fixtures for repository tests."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
output = ROOT / "synthetic-shoulder-image.png"
image = Image.new("RGB", (1400, 900), "#e8f4f5")
draw = ImageDraw.Draw(image)
draw.rectangle((40, 40, 1360, 860), outline="#14758a", width=12)
font_candidates = [Path("C:/Windows/Fonts/arial.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
font_path = next((path for path in font_candidates if path.is_file()), None)
font = ImageFont.truetype(str(font_path), 48) if font_path else ImageFont.load_default(size=38)
small = ImageFont.truetype(str(font_path), 30) if font_path else ImageFont.load_default(size=25)
title = "SYNTHETIC TEST IMAGE — NOT A REAL PATIENT"
draw.multiline_text((110, 250), title, fill="#153647", font=font, spacing=20, align="center")
draw.text((310, 500), "DOCUMENT LAYOUT FIXTURE ONLY", fill="#14758a", font=small)
image.save(output, "PNG")
print(output)
