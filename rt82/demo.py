"""Udawana klawiatura i ekran: do testow i trybu --demo. Zachowuja sie jak firmware."""

from .keyboard import BRIGHTNESS, COLOR, EFFECT, GET_VALUE, SAVE, SET_VALUE, SPEED
from .keymap import (COLS, GET_KEY, KEYMAP_GET, LAYER_COUNT, MACRO_COUNT, MACRO_GET, MACRO_SET,
                     MACRO_SIZE, ROWS, SET_KEY)
from .layout import FN_BACKSPACE

MACRO_BYTES = 338


class FakeDevice:
    def __init__(self):
        self.values = {BRIGHTNESS: [255], EFFECT: [36], SPEED: [127], COLOR: [32, 239]}
        self.log = []  # wszystkie odebrane wiadomosci
        self.replies = []
        self.keymap = bytearray(4 * ROWS * COLS * 2)
        self.macros = bytearray(MACRO_BYTES)
        for position, code in (((0, 0, 0), 0x29), ((0, 3, 1), 0x04), ((0, 5, 10), 0x5222),
                               *((place, 0x7E0A) for place in FN_BACKSPACE)):
            start = self._key_offset(*position)
            self.keymap[start : start + 2] = code.to_bytes(2, "big")

    @staticmethod
    def _key_offset(layer, row, col):
        return (layer * ROWS * COLS + row * COLS + col) * 2

    def _other_command(self, message):
        """Komendy ukladu i makr oraz aktywacja ekranu. False = nieznana."""
        command = message[0]
        offset, length = message[1] * 256 + message[2], message[3]
        if command == LAYER_COUNT:
            message[1] = 4
        elif command == KEYMAP_GET:
            message[4 : 4 + length] = self.keymap[offset : offset + length]
        elif command in (GET_KEY, SET_KEY):
            start = self._key_offset(*message[1:4])
            if command == SET_KEY:
                self.keymap[start : start + 2] = bytes(message[4:6])
            message[4:6] = self.keymap[start : start + 2]
        elif command == MACRO_COUNT:
            message[1] = 16
        elif command == MACRO_SIZE:
            message[1:3] = MACRO_BYTES.to_bytes(2, "big")
        elif command == MACRO_GET:
            message[4 : 4 + length] = self.macros[offset : offset + length]
        elif command == MACRO_SET:
            self.macros[offset : offset + length] = bytes(message[4 : 4 + length])
        elif command != 0xAA:
            return False
        return True

    def write(self, report):
        message = list(report[1:])  # bez bajtu report ID
        self.log.append(message)
        command, value_id = message[0], message[2]  # value_id ma sens tylko dla RGB
        if command == GET_VALUE:
            data = self.values[value_id]
            message[3 : 3 + len(data)] = data
        elif command == SET_VALUE:
            off = self.values[EFFECT] == [0]
            if value_id == EFFECT or not off:  # firmware ignoruje reszte, gdy RGB wylaczone
                self.values[value_id] = message[3 : 3 + len(self.values[value_id])]
        elif command != SAVE and not self._other_command(message):
            message[0] = 0xFF
        self.replies.append(message)
        return len(report)

    def read(self, _size, _timeout_ms):
        return self.replies.pop(0) if self.replies else []

    def close(self):
        pass


class FakeLcd:
    def __init__(self):
        self.commands = []

    def command(self, command, p4=0, data=b""):
        self.commands.append((command, p4, bytes(data)))

    def close(self):
        pass


def sample_library():
    """Folder tymczasowy z jednym wygenerowanym GIF-em do trybu demo."""
    import tempfile
    from pathlib import Path

    from PIL import Image, ImageDraw

    folder = Path(tempfile.mkdtemp(prefix="rt82-demo-"))
    images = []
    for step in range(12):
        image = Image.new("RGB", (240, 135), "#101828")
        ImageDraw.Draw(image).ellipse((step * 16, 45, step * 16 + 44, 89), fill="#57c8ff")
        images.append(image)
    images[0].save(folder / "przyklad.gif", save_all=True, append_images=images[1:], duration=80, loop=0)
    return folder
