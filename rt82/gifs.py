"""Biblioteka GIF-ow na komputerze. Ten plik nie rozmawia z klawiatura.

Folder biblioteki to zwykle pliki pod oryginalnymi nazwami plus zestawy.json
(ktory plik ma byc na ktorym miejscu ekranu). Biblioteka niczego nie kasuje
i nie nadpisuje dodanych plikow.
"""

import json
import shutil
from pathlib import Path

from PIL import Image, ImageOps, ImageSequence

SCREEN = (240, 135)  # piksele ekranu RT82
SLOTS = 3  # tyle miejsc na obrazki pokazuja przechwycenia z narzedzia producenta
EXTENSIONS = (".gif", ".png", ".jpg", ".jpeg")
# Pillow rozpoznaje format po zawartosci, nie po rozszerzeniu. Bez tej listy plik PostScript nazwany
# "cos.gif" trafilby do zewnetrznego programu Ghostscript. Uzywaj jej w kazdym Image.open.
FORMATS = ("GIF", "PNG", "JPEG")
PREVIEW_FRAMES = 200  # dluzsze animacje w podgladzie ucinamy


class GifError(Exception):
    """Blad z komunikatem dla uzytkownika."""


class Library:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.sets_file = self.folder / "zestawy.json"

    def path(self, name):
        return self.folder / name

    def names(self):
        if not self.folder.is_dir():
            return []
        return sorted((p.name for p in self.folder.iterdir() if p.suffix.lower() in EXTENSIONS),
                      key=str.lower)

    def add(self, source):
        """Kopiuje plik do biblioteki i zwraca jego nazwe w bibliotece."""
        source = Path(source)
        if source.suffix.lower() not in EXTENSIONS:
            raise GifError(f"{source.name}: obsługuję tylko GIF, PNG i JPG.")
        try:
            with Image.open(source, formats=FORMATS) as image:
                for frame in ImageSequence.Iterator(image):
                    frame.load()  # uszkodzony plik ma odpasc tutaj, nie przy wysylaniu
            data = source.read_bytes()
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
            raise GifError(f"{source.name}: nie da się otworzyć tego obrazka.") from error

        self.folder.mkdir(parents=True, exist_ok=True)
        name, number = source.name, 1
        while self.path(name).exists():
            if self.path(name).read_bytes() == data:
                return name  # ten sam plik juz tu jest
            number += 1
            name = f"{source.stem} ({number}){source.suffix}"
        shutil.copyfile(source, self.path(name))
        return name

    def describe(self, name):
        with Image.open(self.path(name), formats=FORMATS) as image:
            width, height = image.size
            count = getattr(image, "n_frames", 1)
        size = max(1, round(self.path(name).stat().st_size / 1024))
        return f"{width}×{height} · klatki: {count} · {size} KB"

    def sets(self):
        """{nazwa zestawu: [miejsce, ...]}; miejsce to None albo {"file": ..., "fill": ...}."""
        if not self.sets_file.exists():
            return {}
        try:
            return json.loads(self.sets_file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:  # nie nadpisujemy zepsutego pliku
            raise GifError(f"Nie mogę odczytać {self.sets_file}.") from error

    def save_set(self, title, slots):
        sets = self.sets()
        sets[title] = slots
        self.folder.mkdir(parents=True, exist_ok=True)
        temporary = self.sets_file.with_suffix(".tmp")
        temporary.write_text(json.dumps(sets, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.sets_file)


def frames(path, fill=False, formats=FORMATS):
    """Klatki przyciete do ekranu: [(obrazek 240x135, czas w ms), ...].

    fill=False: caly obraz z czarnymi pasami; fill=True: wypelnia ekran i przycina boki.
    """
    result = []
    with Image.open(path, formats=formats) as image:
        for frame in ImageSequence.Iterator(image):
            rgba = frame.convert("RGBA")
            flat = Image.new("RGBA", rgba.size, "black")
            flat.alpha_composite(rgba)  # przezroczystosc na ekranie jest czarna
            fitted = ImageOps.fit(flat, SCREEN) if fill else ImageOps.pad(flat, SCREEN, color="black")
            result.append((fitted.convert("RGB"), frame.info.get("duration") or 100))
            if len(result) >= PREVIEW_FRAMES:
                break
    return result
