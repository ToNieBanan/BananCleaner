#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BananCleaner — bezpieczne czyszczenie komputera z Windows.

Skanuje i pokazuje rozmiar śmieciowych plików (temp, %temp%, C:\\Windows\\Temp,
cache przeglądarek, kosz, miniaturki, pamięć podręczna DirectX, logi Windows,
pobrane aktualizacje), a usuwa tylko zaznaczone kategorie, po potwierdzeniu.
Pliki używane przez inne programy są pomijane, a nie wymuszane.

Uruchomienie:  python banancleaner.py
Self-test:     python banancleaner.py --self-test   (nic prawdziwego nie usuwa)
"""

from __future__ import annotations

import fnmatch
import glob
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

APP_NAME = "BananCleaner"
VERSION = "1.0"


# ----------------------------------------------------------------------------
# Formatowanie
# ----------------------------------------------------------------------------

def format_size(num_bytes: float) -> str:
    """1234567 -> '1,2 MB' (polski przecinek)."""
    size = float(max(0, num_bytes))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(size)} B"
            text = f"{size:.1f}".replace(".", ",")
            if text.endswith(",0"):
                text = text[:-2]
            return f"{text} {unit}"
        size /= 1024
    return f"{size:.1f} TB"  # pragma: no cover


# ----------------------------------------------------------------------------
# Kategorie czyszczenia
# ----------------------------------------------------------------------------

@dataclass
class Category:
    id: str
    name: str
    icon: str
    description: str
    roots: list[Path] = field(default_factory=list)
    root_globs: list[str] = field(default_factory=list)
    # Jeśli ustawione, usuwane są tylko pliki o pasującej nazwie.
    file_patterns: list[str] | None = None
    default_checked: bool = True
    needs_admin: bool = False
    special: str | None = None  # np. "recycle_bin"

    def resolved_roots(self) -> list[Path]:
        roots: list[Path] = []
        seen: set[str] = set()
        candidates = list(self.roots)
        for pattern in self.root_globs:
            candidates.extend(Path(p) for p in glob.glob(pattern))
        for path in candidates:
            key = str(path).lower()
            if key not in seen:
                seen.add(key)
                roots.append(path)
        return roots


def build_categories(env: dict | None = None) -> list[Category]:
    """Kategorie z prawdziwymi ścieżkami Windows (na innych systemach też się zbudują)."""
    env = os.environ if env is None else env
    home = Path(env.get("USERPROFILE") or Path.home())
    local = Path(env.get("LOCALAPPDATA") or home / "AppData" / "Local")
    roaming = Path(env.get("APPDATA") or home / "AppData" / "Roaming")
    windir = Path(env.get("WINDIR") or env.get("SystemRoot") or r"C:\Windows")
    temp_env = env.get("TEMP") or env.get("TMP")

    user_temp_roots: list[Path] = []
    if temp_env:
        user_temp_roots.append(Path(temp_env))
    user_temp_roots.append(local / "Temp")

    browser_globs: list[str] = []
    chromium_bases = [
        local / "Google" / "Chrome" / "User Data",
        local / "Microsoft" / "Edge" / "User Data",
        local / "BraveSoftware" / "Brave-Browser" / "User Data",
        local / "Chromium" / "User Data",
    ]
    for base in chromium_bases:
        for cache_name in ("Cache", "Code Cache", "GPUCache"):
            browser_globs.append(str(base / "*" / cache_name))
            browser_globs.append(str(base / cache_name))
    browser_globs += [
        str(roaming / "Opera Software" / "Opera Stable" / "Cache"),
        str(roaming / "Opera Software" / "Opera GX Stable" / "Cache"),
        str(roaming / "Mozilla" / "Firefox" / "Profiles" / "*" / "cache2"),
        str(roaming / "Mozilla" / "Firefox" / "Profiles" / "*" / "startupCache"),
    ]

    return [
        Category(
            id="user_temp",
            name="Pliki tymczasowe (%temp%)",
            icon="🗑️",
            description="Resztki po programach i instalatorach z folderu %temp% Twojego konta. "
            "✔ Bezpiecznie usuwać — programy zrobią nowe, gdy będą potrzebne.",
            roots=user_temp_roots,
        ),
        Category(
            id="windows_temp",
            name="Pliki tymczasowe Windows",
            icon="🪟",
            description=r"Tymczasowe pliki samego Windowsa (C:\Windows\Temp). "
            "✔ Bezpiecznie usuwać; część może wymagać administratora, używane pliki są pomijane.",
            roots=[windir / "Temp"],
            needs_admin=True,
        ),
        Category(
            id="browser_cache",
            name="Cache przeglądarek",
            icon="🌐",
            description="Zdjęcia i pliki stron zapisane przez Chrome, Edge, Brave, Operę i Firefoksa, "
            "żeby strony ładowały się szybciej. ✔ Bezpiecznie usuwać — przeglądarka pobierze "
            "je znowu. Zamknij przeglądarkę przed czyszczeniem.",
            root_globs=browser_globs,
        ),
        Category(
            id="recycle_bin",
            name="Kosz",
            icon="♻️",
            description="Pliki, które już wyrzuciłeś do Kosza. ⚠️ Po opróżnieniu nie da się ich "
            "odzyskać — zaznaczaj tylko, gdy jesteś pewien.",
            special="recycle_bin",
            default_checked=False,
        ),
        Category(
            id="thumbnails",
            name="Miniaturki i ikony (cache)",
            icon="🖼️",
            description="Małe podglądy zdjęć i ikon w Eksploratorze plików. "
            "✔ Bezpiecznie usuwać — Windows sam zrobi je od nowa.",
            roots=[local / "Microsoft" / "Windows" / "Explorer"],
            file_patterns=["thumbcache_*.db", "iconcache_*.db"],
        ),
        Category(
            id="directx_cache",
            name="Pamięć podręczna DirectX / shaderów",
            icon="🎮",
            description="Gotowe efekty graficzne (shadery) zapisane przez gry i kartę graficzną. "
            "✔ Bezpiecznie usuwać — gry zrobią je znowu, pierwsze uruchomienie może chwilę potrwać.",
            roots=[
                local / "D3DSCache",
                local / "NVIDIA" / "DXCache",
                local / "NVIDIA" / "GLCache",
                local / "AMD" / "DxCache",
                local / "AMD" / "GLCache",
                local / "Intel" / "ShaderCache",
            ],
        ),
        Category(
            id="windows_logs",
            name="Logi i zrzuty błędów Windows",
            icon="📋",
            description="Stare raporty o błędach Windowsa (logi i zrzuty błędów). ✔ Zwykle bezpiecznie "
            "usuwać; zostaw, jeśli ktoś naprawia Ci komputer i chce je zobaczyć.",
            roots=[windir / "Logs", windir / "Minidump", windir / "MEMORY.DMP"],
            default_checked=False,
            needs_admin=True,
        ),
        Category(
            id="windows_update",
            name="Pobrane aktualizacje Windows",
            icon="⬇️",
            description="Instalatory aktualizacji, które Windows już pobrał i zainstalował. "
            "✔ Bezpiecznie usuwać po zainstalowaniu aktualizacji; wymaga administratora.",
            roots=[windir / "SoftwareDistribution" / "Download"],
            default_checked=False,
            needs_admin=True,
        ),
    ]


# ----------------------------------------------------------------------------
# Bezpieczne skanowanie i usuwanie
# ----------------------------------------------------------------------------

@dataclass
class ScanResult:
    size: int = 0
    files: int = 0
    skipped: int = 0


@dataclass
class CleanResult:
    freed: int = 0
    deleted: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)


def _is_within(path: Path, root: Path) -> bool:
    """True tylko, gdy path leży wewnątrz root (albo jest samym plikiem-rootem)."""
    try:
        path_resolved = Path(os.path.abspath(path))
        root_resolved = Path(os.path.abspath(root))
    except (OSError, ValueError):
        return False
    if path_resolved == root_resolved:
        return root_resolved.is_file()
    return root_resolved in path_resolved.parents


def _matches_patterns(name: str, patterns: list[str] | None) -> bool:
    if not patterns:
        return True
    lowered = name.lower()
    return any(fnmatch.fnmatch(lowered, p.lower()) for p in patterns)


def _iter_category_files(category: Category):
    """Generuje (ścieżka, rozmiar) plików kategorii. Nie podąża za symlinkami."""
    for root in category.resolved_roots():
        try:
            if root.is_symlink():
                continue
            if root.is_file():
                if _matches_patterns(root.name, category.file_patterns):
                    yield root, root.stat().st_size
                continue
            if not root.is_dir():
                continue
        except OSError:
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            # Nie schodź w symlinki ani junctiony.
            dirnames[:] = [
                d for d in dirnames
                if not os.path.islink(os.path.join(dirpath, d))
            ]
            for filename in filenames:
                if not _matches_patterns(filename, category.file_patterns):
                    continue
                path = Path(dirpath) / filename
                try:
                    if path.is_symlink():
                        continue
                    yield path, path.stat().st_size
                except OSError:
                    continue


def scan_category(category: Category) -> ScanResult:
    if category.special == "recycle_bin":
        size, count = recycle_bin_info()
        return ScanResult(size=size, files=count)
    result = ScanResult()
    for _path, size in _iter_category_files(category):
        result.size += size
        result.files += 1
    return result


def clean_category(category: Category, progress=None) -> CleanResult:
    """Usuwa pliki kategorii. Używane/zablokowane pliki są pomijane."""
    if category.special == "recycle_bin":
        return _clean_recycle_bin()

    result = CleanResult()
    roots = category.resolved_roots()
    files = list(_iter_category_files(category))
    total = max(1, len(files))
    for index, (path, size) in enumerate(files, start=1):
        if progress is not None:
            progress(index / total)
        # Bezpiecznik: nigdy nie usuwaj spoza dozwolonych folderów kategorii.
        if not any(_is_within(path, root) for root in roots):
            result.skipped += 1
            continue
        try:
            os.chmod(path, 0o666)
        except OSError:
            pass
        try:
            path.unlink()
            result.freed += size
            result.deleted += 1
        except OSError:
            # Plik używany przez program / brak uprawnień — pomijamy.
            result.skipped += 1

    # Usuń puste podfoldery (nie same korzenie kategorii, nie przy wzorcach plików).
    if not category.file_patterns:
        for root in roots:
            if root.is_dir() and not root.is_symlink():
                for dirpath, _dirnames, _filenames in os.walk(root, topdown=False):
                    if Path(dirpath) == root:
                        continue
                    try:
                        os.rmdir(dirpath)  # tylko gdy pusty
                    except OSError:
                        pass
    return result


# ----------------------------------------------------------------------------
# Kosz Windows (przez WinAPI, bez dodatkowych bibliotek)
# ----------------------------------------------------------------------------

def recycle_bin_info() -> tuple[int, int]:
    """(rozmiar bajtów, liczba elementów) Kosza; (0, 0) poza Windows."""
    if sys.platform != "win32":
        return 0, 0
    try:
        import ctypes

        class SHQUERYRBINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", ctypes.c_uint32),
                ("i64Size", ctypes.c_int64),
                ("i64NumItems", ctypes.c_int64),
            ]

        info = SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(SHQUERYRBINFO)
        hr = ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
        if hr != 0:
            return 0, 0
        return int(info.i64Size), int(info.i64NumItems)
    except Exception:
        return 0, 0


def _clean_recycle_bin() -> CleanResult:
    result = CleanResult()
    if sys.platform != "win32":
        return result
    size_before, count_before = recycle_bin_info()
    if size_before <= 0 and count_before <= 0:
        return result
    try:
        import ctypes

        # SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
        flags = 0x00000001 | 0x00000002 | 0x00000004
        hr = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, flags)
        size_after, count_after = recycle_bin_info()
        result.freed = max(0, size_before - size_after)
        result.deleted = max(0, count_before - count_after)
        if hr != 0 and result.deleted == 0:
            result.skipped = count_before
            result.errors.append("Nie udało się opróżnić Kosza.")
    except Exception as exc:  # pragma: no cover - tylko Windows
        result.errors.append(f"Kosz: {exc}")
        result.skipped = count_before
    return result


def is_admin() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin() -> bool:
    """Uruchamia BananCleaner ponownie jako administrator (okno UAC)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        if getattr(sys, "frozen", False):
            exe, params = sys.executable, ""
        else:
            exe, params = sys.executable, f'"{os.path.abspath(__file__)}"'
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
        return rc > 32
    except Exception:
        return False


def disk_free_info() -> tuple[int, int] | None:
    """(wolne, całkowite) bajty dysku systemowego."""
    try:
        anchor = Path.home().anchor or os.sep
        usage = shutil.disk_usage(anchor)
        return usage.free, usage.total
    except OSError:
        return None


def resource_path(name: str) -> Path:
    """Ścieżka do pliku dołączonego do exe (PyInstaller) albo obok skryptu."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        candidate = Path(base) / name
        if candidate.exists():
            return candidate
    return Path(__file__).resolve().parent / name


# ----------------------------------------------------------------------------
# Self-test (bez usuwania prawdziwych plików użytkownika)
# ----------------------------------------------------------------------------

def run_self_test() -> int:
    assert format_size(0) == "0 B"
    assert format_size(512) == "512 B"
    assert format_size(1536) == "1,5 KB"
    assert format_size(5 * 1024 * 1024) == "5 MB"

    categories = build_categories()
    ids = [c.id for c in categories]
    assert ids == [
        "user_temp", "windows_temp", "browser_cache", "recycle_bin",
        "thumbnails", "directx_cache", "windows_logs", "windows_update",
    ], ids
    for cat in categories:
        assert cat.name and len(cat.description) > 40, cat.id
        # Pod każdą kategorią jest wyjaśnienie, czy bezpiecznie usuwać.
        assert "bezpiecznie usuwać" in cat.description.lower() or "⚠️" in cat.description, cat.id
        if cat.special is None:
            assert cat.roots or cat.root_globs, cat.id
    # Kosz i kategorie systemowe nie są zaznaczone domyślnie.
    by_id = {c.id: c for c in categories}
    assert by_id["recycle_bin"].default_checked is False
    assert by_id["windows_update"].default_checked is False
    assert by_id["user_temp"].default_checked is True

    with tempfile.TemporaryDirectory(prefix="banancleaner-test-") as tmp:
        base = Path(tmp)
        root = base / "temp"
        (root / "podfolder").mkdir(parents=True)
        (root / "a.tmp").write_bytes(b"x" * 100)
        (root / "podfolder" / "b.tmp").write_bytes(b"y" * 50)
        outside = base / "wazny.txt"
        outside.write_bytes(b"nie ruszaj")

        cat = Category(id="test", name="Test", icon="🧪", description="test", roots=[root])
        scan = scan_category(cat)
        assert scan.size == 150 and scan.files == 2, scan

        # Symlink do pliku spoza kategorii nie może zostać usunięty ani policzony.
        try:
            os.symlink(outside, root / "link.tmp")
        except (OSError, NotImplementedError):
            pass
        scan = scan_category(cat)
        assert scan.files == 2, scan

        clean = clean_category(cat)
        assert clean.deleted == 2 and clean.freed == 150, clean
        assert outside.exists() and outside.read_bytes() == b"nie ruszaj"
        assert root.exists()  # korzeń kategorii zostaje
        assert scan_category(cat).files == 0

        # Wzorce plików: miniaturki usuwają tylko thumbcache/iconcache.
        explorer = base / "Explorer"
        explorer.mkdir()
        (explorer / "thumbcache_32.db").write_bytes(b"t" * 10)
        (explorer / "iconcache_32.db").write_bytes(b"i" * 10)
        (explorer / "inny.db").write_bytes(b"z" * 10)
        thumbs = Category(
            id="thumbs", name="Miniaturki", icon="🖼️", description="test",
            roots=[explorer], file_patterns=["thumbcache_*.db", "iconcache_*.db"],
        )
        assert scan_category(thumbs).files == 2
        clean = clean_category(thumbs)
        assert clean.deleted == 2
        assert (explorer / "inny.db").exists()

        # Bezpiecznik ścieżek.
        assert _is_within(root / "a.tmp", root)
        assert not _is_within(outside, root)
        assert not _is_within(root, root)  # samego folderu nie usuwamy

    # Kosz poza Windows jest bezpiecznym no-opem.
    if sys.platform != "win32":
        assert recycle_bin_info() == (0, 0)
        assert _clean_recycle_bin().deleted == 0

    print(f"{APP_NAME} {VERSION} self-test OK")
    return 0


# ----------------------------------------------------------------------------
# GUI (tkinter, ciemny wygląd)
# ----------------------------------------------------------------------------

BG = "#0f1420"
PANEL = "#1a2233"
PANEL_LIGHT = "#232f47"
TEXT = "#f5f7fa"
MUTED = "#9fb0c7"
ACCENT = "#ffd21f"      # bananowa żółć
GREEN = "#2ecc71"
BLUE = "#3b82f6"
RED = "#ef4444"


def run_gui() -> int:
    import queue
    import threading
    import tkinter as tk
    from tkinter import messagebox

    class RoundedButton(tk.Canvas):
        """Duży zaokrąglony przycisk; klik działa po zwolnieniu myszy na przycisku."""

        def __init__(self, master, text, command, bg, fg="#10131a", font_size=15, width=260, height=56):
            super().__init__(master, width=width, height=height, bg=BG,
                             highlightthickness=0, cursor="hand2")
            self._command = command
            self._bg = bg
            self._fg = fg
            self._text = text
            self._font = ("Segoe UI", font_size, "bold")
            self._enabled = True
            self._pressed = False
            self._draw()
            self.bind("<ButtonPress-1>", self._on_press)
            self.bind("<ButtonRelease-1>", self._on_release)
            self.bind("<Enter>", lambda _e: self._draw(hover=True))
            self.bind("<Leave>", lambda _e: self._draw())

        def _draw(self, hover=False):
            self.delete("all")
            w, h, r = int(self["width"]), int(self["height"]), 16
            color = self._bg if self._enabled else "#3a4356"
            if hover and self._enabled and not self._pressed:
                color = self._lighten(color)
            if self._pressed and self._enabled:
                color = self._darken(color)
            self.create_polygon(
                r, 2, w - r, 2, w - 2, r, w - 2, h - r, w - r, h - 2,
                r, h - 2, 2, h - r, 2, r, smooth=True, fill=color, outline=color,
            )
            fg = self._fg if self._enabled else MUTED
            self.create_text(w // 2, h // 2, text=self._text, fill=fg, font=self._font)

        @staticmethod
        def _lighten(hex_color: str) -> str:
            return RoundedButton._shift(hex_color, 28)

        @staticmethod
        def _darken(hex_color: str) -> str:
            return RoundedButton._shift(hex_color, -28)

        @staticmethod
        def _shift(hex_color: str, amount: int) -> str:
            hex_color = hex_color.lstrip("#")
            parts = [int(hex_color[i:i + 2], 16) for i in (0, 2, 4)]
            parts = [max(0, min(255, p + amount)) for p in parts]
            return "#" + "".join(f"{p:02x}" for p in parts)

        def _on_press(self, _event):
            if self._enabled:
                self._pressed = True
                self._draw()

        def _on_release(self, event):
            was_pressed = self._pressed
            self._pressed = False
            self._draw()
            inside = 0 <= event.x <= int(self["width"]) and 0 <= event.y <= int(self["height"])
            if was_pressed and inside and self._enabled:
                self._command()

        def set_enabled(self, enabled: bool):
            self._enabled = enabled
            self._pressed = False
            self._draw()

    class App(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title(f"{APP_NAME} — czyszczenie komputera")
            self.configure(bg=BG)
            self.minsize(720, 640)
            self.geometry("780x820")
            self._set_window_icon()

            self.categories = build_categories()
            self.scan_results: dict[str, ScanResult] = {}
            self.checked: dict[str, tk.BooleanVar] = {}
            self.size_labels: dict[str, tk.Label] = {}
            self.busy = False
            self.events: queue.Queue = queue.Queue()

            self._build_header()
            self._build_category_list()
            self._build_footer()
            self._update_total()
            self.after(100, self._poll_events)
            # Skan od razu po otwarciu, żeby było widać rozmiary.
            self.after(300, self.start_scan)

        def _set_window_icon(self):
            ico = resource_path("banancleaner.ico")
            try:
                if ico.exists():
                    self.iconbitmap(default=str(ico))
            except tk.TclError:
                pass

        # -- budowa okna -----------------------------------------------------
        def _build_header(self):
            header = tk.Frame(self, bg=BG)
            header.pack(fill="x", padx=20, pady=(16, 6))

            png = resource_path("banancleaner.png")
            self._header_image = None
            if png.exists():
                try:
                    image = tk.PhotoImage(file=str(png))
                    factor = max(1, image.width() // 72)
                    self._header_image = image.subsample(factor, factor)
                    tk.Label(header, image=self._header_image, bg=BG).pack(side="left", padx=(0, 14))
                except tk.TclError:
                    self._header_image = None

            titles = tk.Frame(header, bg=BG)
            titles.pack(side="left", anchor="w")
            tk.Label(titles, text="🧹 BananCleaner 🍌", bg=BG, fg=TEXT,
                     font=("Segoe UI", 26, "bold")).pack(anchor="w")
            tk.Label(titles, text="Bezpieczne czyszczenie komputera — usuwa tylko to, co zaznaczysz.",
                     bg=BG, fg=MUTED, font=("Segoe UI", 11)).pack(anchor="w")

            disk = disk_free_info()
            if disk:
                free, total = disk
                tk.Label(header, text=f"Dysk: wolne {format_size(free)}\nz {format_size(total)}",
                         bg=BG, fg=ACCENT, font=("Segoe UI", 11, "bold"),
                         justify="right").pack(side="right", anchor="e")

        def _build_category_list(self):
            container = tk.Frame(self, bg=BG)
            container.pack(fill="both", expand=True, padx=20, pady=8)

            canvas = tk.Canvas(container, bg=BG, highlightthickness=0)
            scrollbar = tk.Scrollbar(container, orient="vertical", command=canvas.yview)
            self.list_frame = tk.Frame(canvas, bg=BG)
            self.list_frame.bind(
                "<Configure>",
                lambda _e: canvas.configure(scrollregion=canvas.bbox("all")),
            )
            window_id = canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
            canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window_id, width=e.width))
            canvas.configure(yscrollcommand=scrollbar.set)
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            canvas.bind_all("<MouseWheel>",
                            lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))

            for cat in self.categories:
                self._build_category_row(cat)

        def _build_category_row(self, cat: Category):
            row = tk.Frame(self.list_frame, bg=PANEL)
            row.pack(fill="x", pady=4, ipady=6)

            var = tk.BooleanVar(value=cat.default_checked)
            self.checked[cat.id] = var
            check = tk.Checkbutton(
                row, variable=var, bg=PANEL, activebackground=PANEL,
                selectcolor=PANEL_LIGHT, fg=ACCENT, activeforeground=ACCENT,
                font=("Segoe UI", 16), command=self._update_total, cursor="hand2",
                bd=0, highlightthickness=0,
            )
            check.pack(side="left", padx=(10, 2))

            texts = tk.Frame(row, bg=PANEL)
            texts.pack(side="left", fill="x", expand=True)
            title = f"{cat.icon}  {cat.name}"
            if cat.needs_admin:
                title += "  (admin)"
            tk.Label(texts, text=title, bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 13, "bold"), anchor="w").pack(fill="x")
            tk.Label(texts, text=cat.description, bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 10), anchor="w", wraplength=470,
                     justify="left").pack(fill="x")

            size_label = tk.Label(row, text="—", bg=PANEL, fg=ACCENT,
                                  font=("Segoe UI", 14, "bold"), width=12, anchor="e")
            size_label.pack(side="right", padx=12)
            self.size_labels[cat.id] = size_label

        def _build_footer(self):
            footer = tk.Frame(self, bg=BG)
            footer.pack(fill="x", padx=20, pady=(4, 16))

            self.total_label = tk.Label(
                footer, text="Zaznaczone do zwolnienia: —", bg=BG, fg=TEXT,
                font=("Segoe UI", 14, "bold"), anchor="w",
            )
            self.total_label.pack(fill="x")

            # Pasek postępu rysowany na canvasie.
            self.progress = tk.Canvas(footer, height=14, bg=PANEL, highlightthickness=0)
            self.progress.pack(fill="x", pady=8)
            self._draw_progress(0)

            buttons = tk.Frame(footer, bg=BG)
            buttons.pack(fill="x")
            self.scan_button = RoundedButton(buttons, "🔍  SKANUJ", self.start_scan,
                                             bg=BLUE, fg="#ffffff", width=300)
            self.scan_button.pack(side="left", padx=(0, 12))
            self.clean_button = RoundedButton(buttons, "🧹  WYCZYŚĆ", self.start_clean,
                                              bg=GREEN, fg="#0b1a10", width=300)
            self.clean_button.pack(side="left")

            self.status_label = tk.Label(footer, text="Gotowy. Skanuję komputer…",
                                         bg=BG, fg=MUTED, font=("Segoe UI", 11), anchor="w")
            self.status_label.pack(fill="x", pady=(10, 0))

            if sys.platform == "win32" and not is_admin():
                admin_link = tk.Label(
                    footer, text="Część plików systemowych wymaga administratora — kliknij, aby uruchomić jako administrator.",
                    bg=BG, fg=BLUE, font=("Segoe UI", 10, "underline"), anchor="w", cursor="hand2",
                )
                admin_link.pack(fill="x", pady=(4, 0))
                admin_link.bind("<Button-1>", lambda _e: self._run_as_admin())

        def _run_as_admin(self):
            if relaunch_as_admin():
                self.destroy()
            else:
                messagebox.showwarning(
                    APP_NAME,
                    "Nie udało się uruchomić jako administrator.\n"
                    "Kliknij BananCleaner.exe prawym przyciskiem myszy i wybierz "
                    "„Uruchom jako administrator”.",
                )

        # -- pomocnicze ------------------------------------------------------
        def _draw_progress(self, fraction: float):
            self.progress.delete("all")
            width = max(1, self.progress.winfo_width())
            filled = int(width * max(0.0, min(1.0, fraction)))
            if filled > 0:
                self.progress.create_rectangle(0, 0, filled, 14, fill=ACCENT, outline=ACCENT)

        def _set_busy(self, busy: bool):
            self.busy = busy
            self.scan_button.set_enabled(not busy)
            self.clean_button.set_enabled(not busy)

        def _selected_categories(self) -> list[Category]:
            return [c for c in self.categories if self.checked[c.id].get()]

        def _update_total(self):
            total = sum(
                self.scan_results[c.id].size
                for c in self._selected_categories()
                if c.id in self.scan_results
            )
            files = sum(
                self.scan_results[c.id].files
                for c in self._selected_categories()
                if c.id in self.scan_results
            )
            if self.scan_results:
                self.total_label.configure(
                    text=f"Zaznaczone do zwolnienia: {format_size(total)}  ({files} plików)"
                )
            else:
                self.total_label.configure(text="Zaznaczone do zwolnienia: —")

        def _poll_events(self):
            try:
                while True:
                    kind, payload = self.events.get_nowait()
                    if kind == "status":
                        self.status_label.configure(text=payload)
                    elif kind == "progress":
                        self._draw_progress(payload)
                    elif kind == "scan_done":
                        self._on_scan_done(payload)
                    elif kind == "clean_done":
                        self._on_clean_done(payload)
            except queue.Empty:
                pass
            self.after(100, self._poll_events)

        # -- skanowanie ------------------------------------------------------
        def start_scan(self):
            if self.busy:
                return
            self._set_busy(True)
            self.status_label.configure(text="🔍 Skanuję…")
            self._draw_progress(0)
            threading.Thread(target=self._scan_worker, daemon=True).start()

        def _scan_worker(self):
            results: dict[str, ScanResult] = {}
            total = len(self.categories)
            for index, cat in enumerate(self.categories, start=1):
                self.events.put(("status", f"🔍 Skanuję: {cat.name}…"))
                try:
                    results[cat.id] = scan_category(cat)
                except Exception:
                    results[cat.id] = ScanResult()
                self.events.put(("progress", index / total))
            self.events.put(("scan_done", results))

        def _on_scan_done(self, results: dict[str, ScanResult]):
            self.scan_results = results
            for cat in self.categories:
                result = results.get(cat.id, ScanResult())
                label = self.size_labels[cat.id]
                if result.files:
                    label.configure(text=format_size(result.size), fg=ACCENT)
                else:
                    label.configure(text="czysto ✓", fg=GREEN)
            self._update_total()
            total = sum(r.size for r in results.values())
            self.status_label.configure(
                text=f"✔ Skan gotowy. Razem śmieci: {format_size(total)}. "
                     "Zaznacz kategorie i kliknij WYCZYŚĆ."
            )
            self._draw_progress(1)
            self._set_busy(False)

        # -- czyszczenie -----------------------------------------------------
        def start_clean(self):
            if self.busy:
                return
            selected = self._selected_categories()
            if not selected:
                messagebox.showinfo(APP_NAME, "Najpierw zaznacz chociaż jedną kategorię.")
                return
            if not self.scan_results:
                messagebox.showinfo(APP_NAME, "Najpierw kliknij SKANUJ, żeby zobaczyć rozmiary.")
                return

            lines = []
            total = 0
            for cat in selected:
                result = self.scan_results.get(cat.id, ScanResult())
                total += result.size
                lines.append(f"• {cat.name}: {format_size(result.size)} ({result.files} plików)")
            if total == 0:
                messagebox.showinfo(APP_NAME, "W zaznaczonych kategoriach jest już czysto ✓")
                return
            answer = messagebox.askyesno(
                APP_NAME,
                "Usunąć zaznaczone śmieci?\n\n" + "\n".join(lines)
                + f"\n\nRazem zwolni się około: {format_size(total)}"
                + "\nPliki używane przez programy zostaną pominięte."
                + "\nTej operacji nie da się cofnąć.",
            )
            if not answer:
                return
            self._set_busy(True)
            self._draw_progress(0)
            threading.Thread(target=self._clean_worker, args=(selected,), daemon=True).start()

        def _clean_worker(self, selected: list[Category]):
            summary: dict[str, CleanResult] = {}
            total = len(selected)
            for index, cat in enumerate(selected, start=1):
                self.events.put(("status", f"🧹 Czyszczę: {cat.name}…"))

                def progress(fraction, i=index):
                    self.events.put(("progress", ((i - 1) + fraction) / total))

                try:
                    summary[cat.id] = clean_category(cat, progress=progress)
                except Exception as exc:
                    failed = CleanResult()
                    failed.errors.append(str(exc))
                    summary[cat.id] = failed
                self.events.put(("progress", index / total))
            self.events.put(("clean_done", summary))

        def _on_clean_done(self, summary: dict[str, CleanResult]):
            freed = sum(r.freed for r in summary.values())
            deleted = sum(r.deleted for r in summary.values())
            skipped = sum(r.skipped for r in summary.values())
            lines = []
            for cat in self.categories:
                if cat.id in summary:
                    r = summary[cat.id]
                    lines.append(f"• {cat.name}: zwolniono {format_size(r.freed)} "
                                  f"({r.deleted} plików, pominięto {r.skipped})")
            message = (
                "🎉 Czyszczenie skończone!\n\n" + "\n".join(lines)
                + f"\n\nRazem zwolniono: {format_size(freed)} ({deleted} plików)."
            )
            if skipped:
                message += (
                    f"\nPominięto {skipped} plików — były używane przez programy "
                    "albo wymagają administratora."
                )
            self.status_label.configure(
                text=f"🎉 Gotowe! Zwolniono {format_size(freed)}. Skanuję jeszcze raz…"
            )
            self._set_busy(False)
            messagebox.showinfo(APP_NAME, message)
            self.start_scan()

    app = App()
    app.mainloop()
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--self-test" in argv:
        return run_self_test()
    return run_gui()


if __name__ == "__main__":
    raise SystemExit(main())
