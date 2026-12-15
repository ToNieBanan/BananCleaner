#!/usr/bin/env python3
"""Generuje podglad-gui.png — wierny obraz okna BananCleaner (wymaga Pillow)."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W, H = 1280, 1580
BG = (15, 20, 32)
PANEL = (26, 34, 51)
TEXT = (245, 247, 250)
MUTED = (159, 176, 199)
ACCENT = (255, 210, 31)
GREEN = (46, 204, 113)
BLUE = (59, 130, 246)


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


ROWS = [
    ("Pliki tymczasowe (%temp%)", "Folder %temp% Twojego konta", "1,8 GB", True),
    (r"Pliki tymczasowe Windows (C:\Windows\Temp)", "Systemowy folder Temp (admin)", "640 MB", True),
    ("Cache przeglądarek", "Chrome, Edge, Brave, Opera i Firefox", "2,4 GB", True),
    ("Kosz", "Opróżnia Kosz Windows. Tego nie da się cofnąć!", "3,1 GB", False),
    ("Miniaturki i ikony (cache)", "Pamięć podręczna miniaturek Eksploratora", "180 MB", True),
    ("Pamięć podręczna DirectX / shaderów", "Cache shaderów DirectX, NVIDIA i AMD", "920 MB", True),
    ("Logi i zrzuty błędów Windows", "Stare raporty błędów (admin)", "450 MB", False),
    ("Pobrane aktualizacje Windows", "Instalatory pobranych aktualizacji (admin)", "1,2 GB", False),
]


def main() -> None:
    img = Image.new("RGB", (W, H), BG)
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

    y = 215
    for name, desc, size, checked in ROWS:
        d.rounded_rectangle([48, y, W - 48, y + 112], radius=18, fill=PANEL)
        # Checkbox
        d.rounded_rectangle([76, y + 34, 120, y + 78], radius=10,
                            outline=ACCENT, width=4,
                            fill=(35, 47, 71) if checked else PANEL)
        if checked:
            d.line([(86, y + 56), (98, y + 68), (112, y + 44)], fill=ACCENT, width=7)
        d.text((150, y + 18), name, font=font(32, bold=True), fill=TEXT)
        d.text((150, y + 64), desc, font=font(25), fill=MUTED)
        d.text((W - 80, y + 36), size, font=font(36, bold=True), fill=ACCENT, anchor="ra")
        y += 128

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
    print(f"Zapisano {out}")


if __name__ == "__main__":
    main()
