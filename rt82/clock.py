"""Ustawianie zegara na ekranie. Nie rusza obrazkow (nie wysyla komend kasowania ani zapisu GIF-ow).

Protokol z projektu rickzor/open-keyboard-lcd (MIT).
"""

import datetime
import time

import hid

from .keyboard import KeyboardError

LCD_VENDOR_ID = LCD_PRODUCT_ID = 0x1919
LCD_USAGE_PAGE = 0x00FF
PACKET_SIZE = 64
BEGIN, SET_TIME, END = 0x10, 0x17, 0x11


def time_bytes(now):
    """Data i godzina jako pojedyncze cyfry: RRRR MM, dzien tygodnia (0=niedziela), DD GG MM SS."""
    digits = [int(c) for c in f"{now.year:04d}{now.month:02d}"]
    digits.append((now.weekday() + 1) % 7)
    digits += [int(c) for c in now.strftime("%d%H%M%S")]
    return bytes(digits)


def activate(keyboard):
    """Prosi klawiature o wystawienie ekranu jako osobnego urzadzenia USB."""
    keyboard.exchange((0xAA, 0xE2), also=(0xAA, 0xE0))  # na E2 potrafi odpowiedziec E0
    for _ in range(5):
        keyboard.exchange((0xAA, 0xE0))


class Lcd:
    def __init__(self, device):
        self.device = device

    @classmethod
    def open(cls, wait_seconds=3.0):
        deadline = time.monotonic() + wait_seconds
        while True:
            for info in hid.enumerate(LCD_VENDOR_ID, LCD_PRODUCT_ID):
                if info["usage_page"] == LCD_USAGE_PAGE:
                    device = hid.device()
                    try:
                        device.open_path(info["path"])
                    except OSError as error:
                        raise KeyboardError("Nie mogę otworzyć ekranu.") from error
                    return cls(device)
            if time.monotonic() > deadline:
                raise KeyboardError("Ekran się nie zgłosił. Sprawdź, czy jest założony (Fn+C).")
            time.sleep(0.25)

    def command(self, command, p4=0, data=b""):
        packet = bytes([0xAA, command, 0, 0, 0, p4, 0, 0]) + data
        try:
            while self.device.read(PACKET_SIZE, 1):
                pass
            if self.device.write(b"\x00" + packet.ljust(PACKET_SIZE, b"\x00")) < 0:
                raise KeyboardError("Nie udało się wysłać komendy do ekranu.")
            for _ in range(5):
                reply = self.device.read(PACKET_SIZE, 1000)
                if not reply:
                    break
                if list(reply[:2]) == [0xAA, command]:
                    return
        except (OSError, ValueError) as error:
            raise KeyboardError("Utracono połączenie z ekranem.") from error
        raise KeyboardError("Ekran nie odpowiada.")

    def close(self):
        self.device.close()


def sync_clock(keyboard, open_lcd=Lcd.open, now=None):
    activate(keyboard)
    lcd = open_lcd()
    try:
        lcd.command(BEGIN)
        moment = now or datetime.datetime.now()
        lcd.command(SET_TIME, p4=56, data=time_bytes(moment))
        lcd.command(END)
    finally:
        lcd.close()
    return moment
