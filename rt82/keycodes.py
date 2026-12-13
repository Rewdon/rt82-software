"""Kody klawiszy (numeracja QMK, sprawdzona w firmware Epomaker/rt82) i ich nazwy."""

NONE = 0x0000
TRANSPARENT = 0x0001  # "to samo co na warstwie nizej"
RGB_TOGGLE = 0x7820  # standardowy wlacznik RGB: aplikacja widzi jego stan
EPOMAKER_RGB_TOGGLE = 0x7E0A  # fabryczny Fn+Backspace: osobny, niewidoczny dla aplikacji
MACRO_0 = 0x7700

# Modyfikatory dodawane do zwyklego klawisza, np. Ctrl+C = 0x0100 + kod C
CTRL, SHIFT, ALT, WIN = 0x0100, 0x0200, 0x0400, 0x0800
MODIFIERS = (("Ctrl", CTRL), ("Shift", SHIFT), ("Alt", ALT), ("Win", WIN))


def _numbered(first, names):
    return [(first + index, name) for index, name in enumerate(names)]


# Zwykle klawisze: do nich mozna dodac modyfikatory.
BASIC = (
    _numbered(0x04, "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    + _numbered(0x1E, "1234567890")
    + _numbered(0x28, ["Enter", "Esc", "Backspace", "Tab", "Spacja", "-", "=", "[", "]", "\\"])
    + _numbered(0x33, [";", "'", "`", ",", ".", "/", "Caps Lock"])
    + _numbered(0x3A, [f"F{n}" for n in range(1, 13)])
    + _numbered(0x46, ["Print Screen", "Scroll Lock", "Pause", "Insert", "Home", "Page Up",
                       "Delete", "End", "Page Down", "→", "←", "↓", "↑"])
    + [(0x65, "Menu kontekstowe")]
    + _numbered(0x68, [f"F{n}" for n in range(13, 25)])
)

# Funkcje pogrupowane w kategorie (tak wybiera sie je w oknie). Pierwsza = zwykle klawisze.
CATEGORIES = (
    ("Zwykłe klawisze", BASIC),
    ("Media i system",
     _numbered(0xA8, ["Wycisz", "Głośniej", "Ciszej", "Następny utwór", "Poprzedni utwór",
                      "Stop", "Odtwarzaj/pauza", "Odtwarzacz"])
     + _numbered(0xB1, ["Poczta", "Kalkulator", "Mój komputer"])
     + _numbered(0xBD, ["Jasność ekranu +", "Jasność ekranu −"])
     + [(0xC1, "Widok zadań (Mac)"), (0xC2, "Launchpad (Mac)")]),
    ("Ctrl, Shift, Alt, Win",
     _numbered(0xE0, ["Lewy Ctrl", "Lewy Shift", "Lewy Alt", "Lewy Win",
                      "Prawy Ctrl", "Prawy Shift", "Prawy Alt", "Prawy Win"])),
    ("Makra", [(MACRO_0 + n, f"Makro {n}") for n in range(16)]),
    ("Światło",
     [(RGB_TOGGLE, "RGB: włącz/wyłącz"), (0x7821, "RGB: następny efekt"),
      (0x7823, "RGB: odcień +"), (0x7824, "RGB: odcień −"),
      (0x7825, "RGB: nasycenie +"), (0x7826, "RGB: nasycenie −"),
      (0x7827, "RGB: jasność +"), (0x7828, "RGB: jasność −"),
      (0x7829, "RGB: prędkość +"), (0x782A, "RGB: prędkość −")]),
    ("Warstwy i tryby",
     [(0x5222, "Fn (Windows)"), (0x5223, "Fn (Mac)"), (0x5200, "Tryb Windows"), (0x5201, "Tryb Mac")]),
    ("Funkcje Epomakera",
     _numbered(0x7E00, ["Tryb 2.4G", "Bluetooth 1", "Bluetooth 2", "Bluetooth 3", "Tryb USB",
                        "Stan baterii", "Blokada Win", "6KRO/NKRO", "Test kolorów", "Siri",
                        "Światła wł./wył. (Epomaker)", "Reset klawiatury", "Czułość klawiszy",
                        "Ustawianie czasu"])
     + [(0x7E12, "Ekran: widok"), (0x7E13, "Ekran: animacja"),
        (0x7E14, "Ekran: wyłącz"), (0x7E17, "Ekran: przywróć")]),
    ("Inne", [(NONE, "Nic"), (TRANSPARENT, "Jak warstwę niżej")]),
)

# Funkcje przelaczajace warstwy: ich zmiana wymaga potwierdzenia.
LAYER_CODES = (0x5200, 0x5201, 0x5222, 0x5223)

NAMES = dict(choice for _title, choices in CATEGORIES for choice in choices)
BASIC_CODES = {code for code, _name in BASIC}


def name(code):
    """Czytelna nazwa dowolnego kodu, np. 'Ctrl+C'."""
    if code in NAMES:
        return NAMES[code]
    base = code & 0x00FF
    if 0x0100 <= code <= 0x1FFF and base in BASIC_CODES:
        side = "Prawy " if code & 0x1000 else ""
        held = [title for title, bit in MODIFIERS if code & bit]
        return side + "+".join(held + [NAMES[base]])
    return f"0x{code:04X}"
