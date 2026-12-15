#!/usr/bin/env python3
"""Generuje podglad-gui.png — wierny obraz okna BananCleaner (wymaga Pillow).

Nazwy i opisy kategorii bierze prosto z banancleaner.py, więc podgląd
zawsze pokazuje to samo, co prawdziwe GUI (też opisy pod kategoriami).
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from banancleaner import build_categories

HERE = Path(__file__).resolve().parent
W = 1280
BG = (15, 20, 32)
PANEL = (26, 34, 51)
TEXT = (245, 247, 250)
MUTED = (159, 176, 199)
ACCENT = (255, 210, 31)
GREEN = (46, 204, 113)
BLUE = (59, 130, 246)

# Przykładowe rozmiary tylko do podglądu.
SAMPLE_SIZES = {
    "user_temp": "1,8 GB",
    "windows_temp": "640 MB",
    "browser_cache": "2,4 GB",
    "recycle_bin": "3,1 GB",
    "thumbnails": "180 MB",
    "directx_cache": "920 MB",
    "windows_logs": "450 MB",
    "windows_update": "1,2 GB",
}


def font(size: int, bold: bool = False):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_width: int) -> list[str]:
    """Dzieli opis na linie mieszczące się w max_width pikseli."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def main() -> None:
    categories = build_categories()
    desc_font = font(24)
    line_h = 32

    # Najpierw policz wysokość, żeby dłuższe opisy się zmieściły.
    probe = ImageDraw.Draw(Image.new("RGB", (W, 10)))
    wrapped = [wrap(probe, cat.description, desc_font, W - 48 - 150 - 230)
               for cat in categories]
    row_heights = [max(112, 64 + line_h * len(lines) + 14) for lines in wrapped]
    header_h = 215
    footer_h = 330
    height = header_h + sum(h + 16 for h in row_heights) + footer_h

    img = Image.new("RGB", (W, height), BG)
    d = ImageDraw.Draw(img)

    icon_path = HERE / "banancleaner.png"
    if icon_path.exists():
        icon = Image.open(icon_path).convert("RGBA").resize((130, 130))
        img.paste(icon, (48, 40), icon)

    d.text((210, 52), "BananCleaner", font=font(58, bold=True), fill=TEXT)
    d.text((212, 128), "Bezpieczne czyszczenie komputera — usuwa tylko to, co zaznaczysz.",
           font=font(27), fill=MUTED)
    d.text((W - 48, 62), "Dysk: wolne 84 GB", font=font(28, bold=True), fill=ACCENT, anchor="ra")
    d.text((W - 48, 104), "z 476 GB", font=font(28, bold=True), fill=ACCENT, anchor="ra")

    y = header_h
    for cat, lines, row_h in zip(categories, wrapped, row_heights):
        d.rounded_rectangle([48, y, W - 48, y + row_h], radius=18, fill=PANEL)
        # Checkbox
        d.rounded_rectangle([76, y + 34, 120, y + 78], radius=10,
                            outline=ACCENT, width=4,
                            fill=(35, 47, 71) if cat.default_checked else PANEL)
        if cat.default_checked:
            d.line([(86, y + 56), (98, y + 68), (112, y + 44)], fill=ACCENT, width=7)
        name = cat.name + ("  (admin)" if cat.needs_admin else "")
        d.text((150, y + 16), name, font=font(32, bold=True), fill=TEXT)
        for i, line in enumerate(lines):
            d.text((150, y + 62 + i * line_h), line, font=desc_font, fill=MUTED)
        d.text((W - 80, y + 36), SAMPLE_SIZES.get(cat.id, "—"),
               font=font(36, bold=True), fill=ACCENT, anchor="ra")
        y += row_h + 16

    y += 6
    d.text((48, y), "Zaznaczone do zwolnienia: 5,9 GB  (12 483 plików)",
           font=font(34, bold=True), fill=TEXT)
    y += 62
    d.rounded_rectangle([48, y, W - 48, y + 22], radius=11, fill=PANEL)
    d.rounded_rectangle([48, y, W - 48, y + 22], radius=11, fill=ACCENT)
    y += 52
    d.rounded_rectangle([48, y, 640, y + 92], radius=24, fill=BLUE)
    d.text((344, y + 46), "SKANUJ", font=font(38, bold=True), fill=(255, 255, 255), anchor="mm")
    d.rounded_rectangle([672, y, W - 48, y + 92], radius=24, fill=GREEN)
    d.text(((672 + W - 48) // 2, y + 46), "WYCZYŚĆ", font=font(38, bold=True),
           fill=(11, 26, 16), anchor="mm")
    y += 122
    d.text((48, y), "Skan gotowy. Zaznacz kategorie i kliknij WYCZYŚĆ.",
           font=font(27), fill=MUTED)

    out = HERE / "podglad-gui.png"
    img.save(out)
    print(f"Zapisano {out} ({W}x{height})")


if __name__ == "__main__":
    main()
