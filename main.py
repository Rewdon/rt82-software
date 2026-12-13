"""Start aplikacji.

python main.py               normalne uruchomienie
python main.py --demo        bez klawiatury (udawana)
python main.py --check PLIK  tylko odczyt z klawiatury, wynik do pliku (test zbudowanego .exe)
"""

import sys
from pathlib import Path

from rt82.app import run
from rt82.keyboard import Keyboard, KeyboardError


def check(output):
    try:
        keyboard = Keyboard.open()
        result = str(keyboard.read())
        keyboard.close()
    except KeyboardError as error:
        result = f"BLAD: {error}"
    Path(output).write_text(result, encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        check(sys.argv[2])
    elif "--demo" in sys.argv:
        from rt82.demo import FakeDevice, FakeLcd, sample_library

        run(open_keyboard=lambda: Keyboard(FakeDevice()), backup_file=None, open_lcd=FakeLcd,
            gif_dir=sample_library())
    else:
        run()
