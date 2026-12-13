"""Uklad klawiszy i makra (standard VIA). UWAGA: zapisy sa od razu trwale w klawiaturze."""

import json
from pathlib import Path

from .keyboard import KeyboardError

GET_KEY, SET_KEY = 0x04, 0x05
MACRO_COUNT, MACRO_SIZE, MACRO_GET, MACRO_SET = 0x0C, 0x0D, 0x0E, 0x0F
LAYER_COUNT, KEYMAP_GET = 0x11, 0x12

LAYER_NAMES = ("Windows", "Mac", "Fn (Windows)", "Fn (Mac)")
ROWS, COLS = 6, 16  # tabela polaczen elektrycznych (nie wszystkie pola maja klawisz)
CHUNK = 28  # tyle bajtow danych miesci sie w jednej wiadomosci


class Keymap:
    def __init__(self, keyboard):
        self.keyboard = keyboard

    def _read_block(self, command, size):
        data = bytearray()
        for offset in range(0, size, CHUNK):
            length = min(CHUNK, size - offset)
            reply = self.keyboard.exchange((command, offset >> 8, offset & 255, length))
            data += bytes(reply[4 : 4 + length])
        return bytes(data)

    # ---------- klawisze ----------

    def read_keys(self):
        """Wszystkie kody jako slownik {(warstwa, wiersz, kolumna): kod}."""
        layers = self.keyboard.exchange((LAYER_COUNT,))[1]
        if layers != len(LAYER_NAMES):
            raise KeyboardError(f"Nieoczekiwana liczba warstw: {layers}.")
        data = self._read_block(KEYMAP_GET, layers * ROWS * COLS * 2)
        keys = {}
        for index in range(len(data) // 2):
            layer, rest = divmod(index, ROWS * COLS)
            keys[(layer, *divmod(rest, COLS))] = int.from_bytes(data[index * 2 : index * 2 + 2], "big")
        return keys

    def set_key(self, position, code):
        """Zmienia jeden klawisz i sprawdza, ze klawiatura to zapisala."""
        self.keyboard.exchange((SET_KEY, *position), code.to_bytes(2, "big"))
        reply = self.keyboard.exchange((GET_KEY, *position))
        if int.from_bytes(bytes(reply[4:6]), "big") != code:
            raise KeyboardError("Klawiatura nie przyjęła zmiany klawisza.")

    # ---------- makra ----------

    def read_macro_buffer(self):
        reply = self.keyboard.exchange((MACRO_SIZE,))
        return self._read_block(MACRO_GET, int.from_bytes(bytes(reply[1:3]), "big"))

    def read_macros(self):
        """Lista makr jako bajty. Makra leza jedno za drugim, rozdzielone zerem."""
        count = self.keyboard.exchange((MACRO_COUNT,))[1]
        parts = self.read_macro_buffer().split(b"\0")
        return (parts + [b""] * count)[:count]

    def write_macros(self, macros):
        old = self.read_macro_buffer()
        data = b"".join(macro + b"\0" for macro in macros)
        if len(data) > len(old):
            raise KeyboardError(f"Makra nie mieszczą się: {len(data)} z {len(old)} bajtów.")
        self._write_macro_buffer(data.ljust(len(old), b"\0"), old)

    def _write_macro_buffer(self, new, old):
        size = len(new)
        # Niezerowy ostatni bajt = "trwa zapis": firmware nie odpali wtedy niepelnego makra.
        self._write_chunk(size - 1, b"\xff")
        for offset in range(0, size - 1, CHUNK):
            chunk = new[offset : min(offset + CHUNK, size - 1)]
            if chunk != old[offset : offset + len(chunk)]:  # oszczedzamy pamiec klawiatury
                self._write_chunk(offset, chunk)
        self._write_chunk(size - 1, new[-1:])

    def _write_chunk(self, offset, chunk):
        self.keyboard.exchange((MACRO_SET, offset >> 8, offset & 255, len(chunk)), chunk)

    # ---------- kopia i przywracanie ----------

    def snapshot(self):
        return {
            "keys": [[*position, code] for position, code in self.read_keys().items()],
            "macros": self.read_macro_buffer().hex(),
        }

    def restore(self, snapshot):
        """Przywraca wszystko z kopii; zapisuje tylko to, co sie rozni."""
        current = self.read_keys()
        for layer, row, col, code in snapshot["keys"]:
            if current[(layer, row, col)] != code:
                self.set_key((layer, row, col), code)
        old, new = self.read_macro_buffer(), bytes.fromhex(snapshot["macros"])
        if old != new:
            self._write_macro_buffer(new, old)


def load_or_create_snapshot(path, keymap):
    """Pierwsza kopia ukladu trafia do pliku i nigdy nie jest nadpisywana."""
    if path is None:
        return keymap.snapshot()
    path = Path(path)
    try:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(keymap.snapshot()), encoding="utf-8")
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise KeyboardError(f"Problem z kopią układu: {path}") from error


def key_from_snapshot(snapshot, position):
    for layer, row, col, code in snapshot["keys"]:
        if (layer, row, col) == position:
            return code
    raise KeyboardError("Brak klawisza w kopii układu.")


def encode_macro(text):
    """Tekst na bajty makra. Klawiatura umie wpisac tylko znaki z ukladu US."""
    bad = sorted({char for char in text if not (" " <= char <= "~" or char in "\n\t")})
    if bad:
        raise KeyboardError("Makro nie obsłuży znaków: " + " ".join(bad))
    return text.encode("ascii")


def decode_macro(data):
    """Bajty makra na tekst. None = makro ma sekwencje, ktorych tu nie edytujemy."""
    if any(not (32 <= byte <= 126 or byte in (9, 10)) for byte in data):
        return None
    return data.decode("ascii")
