#!/usr/bin/env python3
"""Generuje ikonę BananCleaner: miotła i banan obok siebie.

Wynik: banancleaner.png (1024x1024) oraz banancleaner.ico (16-256 px).
Uruchomienie: python make_icon.py   (wymaga Pillow)
"""

from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 1024
HERE = Path(__file__).resolve().parent


def draw_icon() -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Ciemne granatowe tło ze złotą ramką.
    d.rounded_rectangle([16, 16, SIZE - 16, SIZE - 16], radius=180,
                        fill=(15, 20, 32, 255), outline=(255, 210, 31, 255), width=22)
    # Delikatny połysk u góry.
    d.rounded_rectangle([60, 48, SIZE - 60, 430], radius=150, fill=(28, 38, 60, 255))

    # --- Miotła po lewej ---------------------------------------------------
    # Trzonek (ukośny, brązowy).
    d.line([(330, 150), (470, 560)], fill=(146, 90, 40, 255), width=64)
    d.line([(330, 150), (470, 560)], fill=(180, 118, 58, 255), width=34)
    d.ellipse([292, 112, 368, 188], fill=(180, 118, 58, 255), outline=(110, 64, 26, 255), width=8)

    # Opaska nad włosiem.
    d.polygon([(408, 520), (548, 560), (528, 648), (392, 606)],
              fill=(59, 130, 246, 255), outline=(30, 80, 170, 255))
    d.line([(400, 560), (540, 600)], fill=(255, 210, 31, 255), width=16)

    # Włosie miotły (wachlarz żółto-pomarańczowych kresek).
    base_x, base_y = 462, 620
    tips = [(250, 900), (330, 930), (420, 945), (510, 930), (590, 895), (640, 830)]
    d.polygon([(base_x, base_y)] + tips, fill=(238, 160, 52, 255))
    for i, (tx, ty) in enumerate(tips):
        color = (245, 176, 65, 255) if i % 2 == 0 else (232, 145, 42, 255)
        d.line([(base_x, base_y), (tx, ty)], fill=color, width=52)
    for tx, ty in tips:
        d.ellipse([tx - 26, ty - 26, tx + 26, ty + 26], fill=(245, 176, 65, 255))
    # Cienkie ciemniejsze linie we włosiu.
    for tx, ty in tips:
        d.line([(base_x, base_y + 30), (tx, ty - 10)], fill=(190, 110, 30, 255), width=8)

    # --- Banan po prawej ---------------------------------------------------
    # Sierp banana: zewnętrzny łuk elipsy + wewnętrzny łuk w drugą stronę.
    import math

    def ellipse_points(cx, cy, rx, ry, start_deg, end_deg, steps=60):
        points = []
        for i in range(steps + 1):
            angle = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            points.append((cx + rx * math.cos(angle), cy + ry * math.sin(angle)))
        return points

    outer = ellipse_points(690, 540, 265, 350, -78, 128)
    inner = ellipse_points(618, 528, 205, 305, 128, -78)
    d.polygon(outer + inner, fill=(255, 210, 31, 255))
    # Krawędź i jaśniejszy grzbiet banana.
    d.line(outer, fill=(214, 158, 10, 255), width=12)
    ridge = ellipse_points(668, 534, 238, 330, -70, 118)
    d.line(ridge, fill=(255, 232, 120, 255), width=34)
    d.line(inner, fill=(230, 175, 20, 255), width=10)

    # Ogonek banana (zielony) na górnym czubku.
    top_x, top_y = outer[0]
    d.polygon([(top_x - 18, top_y + 26), (top_x + 52, top_y - 78),
               (top_x + 108, top_y - 44), (top_x + 44, top_y + 44)],
              fill=(46, 204, 113, 255), outline=(30, 150, 80, 255))
    # Dolny czubek banana.
    tip_x, tip_y = outer[-1]
    d.ellipse([tip_x - 34, tip_y - 34, tip_x + 34, tip_y + 34],
              fill=(120, 72, 20, 255))

    # --- Błyski czystości --------------------------------------------------
    def sparkle(cx, cy, r, color=(255, 255, 255, 255)):
        d.polygon([(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
                   (cx + r // 4, cy + r // 4), (cx, cy + r), (cx - r // 4, cy + r // 4),
                   (cx - r, cy), (cx - r // 4, cy - r // 4)], fill=color)

    sparkle(215, 300, 62)
    sparkle(150, 520, 44, color=(255, 232, 120, 255))
    sparkle(880, 120, 48)
    sparkle(700, 920, 40, color=(255, 232, 120, 255))

    return img


def main() -> None:
    icon = draw_icon()
    png_path = HERE / "banancleaner.png"
    ico_path = HERE / "banancleaner.ico"
    icon.save(png_path)
    icon.save(ico_path, sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                               (64, 64), (128, 128), (256, 256)])
    print(f"Zapisano {png_path} i {ico_path}")


if __name__ == "__main__":
    main()
