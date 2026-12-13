"""Rdzen: rozmowa z klawiatura przez protokol VIA (tylko podswietlenie, bez ekranu)."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import hid

# Po czym rozpoznajemy RT82 wsrod urzadzen USB (tryb kablowy).
VENDOR_ID, PRODUCT_ID = 0x36B0, 0x30A3
USAGE_PAGE, USAGE = 0xFF60, 0x61  # interfejs VIA

REPORT_SIZE = 32  # kazda wiadomosc ma dokladnie 32 bajty
TIMEOUT_MS = 1000

# Pierwszy bajt wiadomosci: co chcemy zrobic.
SET_VALUE, GET_VALUE, SAVE = 0x07, 0x08, 0x09
UNHANDLED = 0xFF  # tak klawiatura odpowiada na nieznana komende
# Drugi bajt: ktorego modulu dotyczy (3 = podswietlenie RGB).
RGB_CHANNEL = 3
# Trzeci bajt: ktorego ustawienia.
BRIGHTNESS, EFFECT, SPEED, COLOR = 1, 2, 3, 4


class KeyboardError(Exception):
    """Blad komunikacji z klawiatura (komunikat pokazujemy w oknie)."""


@dataclass(frozen=True)
class Lighting:
    """Komplet ustawien podswietlenia. Kazda liczba z zakresu 0-255."""

    brightness: int
    effect: int  # 0 = wylaczone
    speed: int
    hue: int  # odcien
    sat: int  # nasycenie (0 = bialy)


class Keyboard:
    def __init__(self, device):
        self._device = device

    @classmethod
    def open(cls):
        """Znajduje RT82 i otwiera jej interfejs VIA."""
        for info in hid.enumerate(VENDOR_ID, PRODUCT_ID):
            if info["usage_page"] == USAGE_PAGE and info["usage"] == USAGE:
                device = hid.device()
                try:
                    device.open_path(info["path"])
                except OSError as error:
                    raise KeyboardError("Nie mogę otworzyć klawiatury.") from error
                return cls(device)
        raise KeyboardError("Nie widzę RT82. Przełącznik na środek i podłącz kabel.")

    def close(self):
        self._device.close()

    def exchange(self, header, data=(), also=None):
        """Wysyla wiadomosc i zwraca odpowiedz na nia.

        header - bajty, ktore klawiatura powtarza w odpowiedzi (po nich ja rozpoznajemy)
        data   - wartosci do ustawienia
        also   - inny dopuszczalny poczatek odpowiedzi
        """
        message = bytes(header) + bytes(data)
        try:
            # Wyrzucamy stare, nieodebrane odpowiedzi.
            while self._device.read(REPORT_SIZE, 1):
                pass
            # Zero na poczatku to "report ID" wymagany przez biblioteke hid.
            if self._device.write(b"\x00" + message.ljust(REPORT_SIZE, b"\x00")) < 0:
                raise KeyboardError("Nie udało się wysłać komendy.")
            # Kilka prob: inny program (np. VIA w przegladarce) tez moze gadac z klawiatura.
            for _ in range(5):
                reply = self._device.read(REPORT_SIZE, TIMEOUT_MS)
                if not reply:
                    break
                if reply[0] == UNHANDLED:
                    raise KeyboardError("Klawiatura nie zna tej komendy.")
                start = list(reply[: len(header)])
                if start == list(header) or (also and start == list(also)):
                    return reply
        except (OSError, ValueError) as error:
            raise KeyboardError("Utracono połączenie z klawiaturą.") from error
        raise KeyboardError("Klawiatura nie odpowiada.")

    def _get(self, value_id):
        reply = self.exchange((GET_VALUE, RGB_CHANNEL, value_id))
        return reply[3], reply[4]

    def _set(self, value_id, *data):
        self.exchange((SET_VALUE, RGB_CHANNEL, value_id), data)

    def read_effect(self):
        """Sam numer efektu (0 = RGB wylaczone). Tansze niz read()."""
        return self._get(EFFECT)[0]

    def read(self):
        hue, sat = self._get(COLOR)
        return Lighting(
            brightness=self._get(BRIGHTNESS)[0],
            effect=self.read_effect(),
            speed=self._get(SPEED)[0],
            hue=hue,
            sat=sat,
        )

    def apply(self, new, old):
        """Ustawia to, czym `new` rozni sie od `old`. Zmiana jest tymczasowa (do save)."""
        # Efekt musi isc pierwszy: przy wylaczonym RGB firmware ignoruje reszte.
        if new.effect != old.effect:
            self._set(EFFECT, new.effect)
        if new.effect == 0:
            return
        was_off = old.effect == 0  # po wlaczeniu wysylamy wszystko od nowa
        if was_off or new.brightness != old.brightness:
            self._set(BRIGHTNESS, new.brightness)
        if was_off or new.speed != old.speed:
            self._set(SPEED, new.speed)
        if was_off or (new.hue, new.sat) != (old.hue, old.sat):
            self._set(COLOR, new.hue, new.sat)

    def save(self):
        """Zapisuje biezace ustawienia na stale w klawiaturze."""
        self.exchange((SAVE, RGB_CHANNEL))


def load_or_create_backup(path, current):
    """Przy pierwszym uruchomieniu zapisuje `current` do pliku. Potem zawsze zwraca tamta kopie."""
    path = Path(path)
    try:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(asdict(current)), encoding="utf-8")
            return current
        return Lighting(**json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError) as error:
        raise KeyboardError(f"Problem z kopią ustawień: {path}") from error
