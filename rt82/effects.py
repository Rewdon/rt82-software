"""Nazwy efektow. Pozycja na liscie = numer efektu w klawiaturze.

Kolejnosc wyliczona z publicznego firmware'u Epomaker/rt82 (wersja 0.0.7).
"""

EFFECTS = (
    "Wyłączone",
    "Jednolity kolor",
    "Jednolity z przesunięciem barwy",
    "Gradient góra-dół",
    "Gradient lewo-prawo",
    "Oddychanie",
    "Pas: nasycenie",
    "Pas: jasność",
    "Wiatrak: nasycenie",
    "Wiatrak: jasność",
    "Spirala: nasycenie",
    "Spirala: jasność",
    "Tęcza: cała klawiatura",
    "Tęcza: lewo-prawo",
    "Tęcza: góra-dół",
    "Tęcza: strzałki",
    "Tęcza: od środka",
    "Tęcza: od dwóch środków",
    "Tęcza: wiatrak",
    "Tęcza: spirala",
    "Podwójny promień",
    "Tęczowy promień",
    "Tęczowe wiatraki",
    "Rozkwitający kwiat",
    "Krople deszczu",
    "Kolorowe żelki",
    "Oddychanie barwą",
    "Wahadło barw",
    "Fala barw",
    "Przepływ pikseli",
    "Cyfrowy deszcz",
    "Reakcja: klawisz",
    "Reakcja: szeroka",
    "Reakcja: wiele szerokich",
    "Reakcja: krzyż",
    "Reakcja: wiele krzyży",
    "Reakcja: linie",
    "Reakcja: wiele linii",
    "Rozbryzg",
    "Wiele rozbryzgów",
    "Rozbryzg jednokolorowy",
    "Wiele rozbryzgów jednokolorowych",
    "Gwiazdy",
    "Gwiazdy: dwa nasycenia",
    "Gwiazdy: dwa odcienie",
    "Rzeka",
)


# Efekt 2 (w QMK "litery i modyfikatory osobno") maluje modyfikatory kolorem odcien + predkosc.
# Firmware RT82 oznacza jako modyfikator KAZDY klawisz, wiec cala klawiatura ma przesuniety kolor.
HUE_SHIFT_EFFECT = 2


def shown_hue(effect, hue, speed):
    """Odcien, ktory naprawde widac na klawiaturze."""
    return (hue + speed) % 256 if effect == HUE_SHIFT_EFFECT else hue


def label(number):
    name = EFFECTS[number] if number < len(EFFECTS) else "nieznany"
    return f"{number}. {name}"
