# RT82 Software

*English version: [README.md](README.md)*

Nieoficjalna aplikacja na Windows do klawiatury Epomaker RT82, po kablu. Projekt nie jest związany z firmą
Epomaker ani KLIPY; nazwy należą do ich właścicieli.

## Zanim zaczniesz
- **Sprawdzone na jednym egzemplarzu** RT82 (USB `36B0:30A3`) i Windows 11. Przy innej wersji klawiatury lub
  firmware'u numery efektów i układ klawiszy mogą się nie zgadzać.
- **Zmiany klawiszy i makr zapisują się w klawiaturze od razu i na stałe.** Aplikacja przed pierwszą zmianą robi
  kopię i potrafi ją przywrócić, ale korzystasz na własne ryzyko (bez gwarancji, patrz `LICENSE`).
- Nie wpisuj haseł w makrach: każdy program na komputerze może je odczytać z klawiatury.
- Aplikacja nie zmienia firmware'u.

## Co potrafi
- **Światło:** kolor, efekt, jasność, prędkość, włącznik RGB; zapis na stałe i powrót do ustawień sprzed zmian.
- **Klawisze i makra:** przypisywanie klawiszy na 4 warstwach, 16 makr tekstowych (bez polskich liter).
- **Ekran:** ustawienie daty i godziny z komputera.
- **GIF-y:** biblioteka na komputerze, podgląd w proporcjach ekranu, zestawy na 3 miejsca.
- **KLIPY:** wyszukiwanie i podgląd GIF-ów (potrzebny własny klucz API).
- **Skróty:** ściąga skrótów klawiatury.

**Czego jeszcze nie ma:** wysyłania obrazków na ekran klawiatury. Aplikacja ich nie wysyła ani nie kasuje.
Interfejs jest po polsku; angielska wersja jest w planach.

## Instalacja
Potrzebny Python (sprawdzone na 3.14) i Git. W PowerShellu:

```powershell
git clone https://github.com/Rewdon/rt82-software.git
cd rt82-software
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

`.venv\Scripts\python main.py --demo` uruchamia aplikację z udawaną klawiaturą.

Plik `.exe` zbudujesz poleceniem `powershell -File build.ps1` (puszcza testy, wynik: `dist\RT82 Software.exe`).

Klawiatura: przełącznik pod spodem w **środkowej** pozycji i podłączony kabel.

## KLIPY
1. Załóż konto na [partner.klipy.com](https://partner.klipy.com/) i utwórz klucz API.
2. Wklej go w zakładce „KLIPY” i kliknij „Zapisz klucz”.

Klucz leży w `%APPDATA%\RT82Software\klipy.json` (zwykły tekst) razem z losowym identyfikatorem; w repozytorium
ani w `.exe` go nie ma. Wpisywane hasła trafiają do KLIPY. Obrazki z KLIPY nie są zapisywane na dysku
([wymagania KLIPY](https://docs.klipy.com/integration-requirements)).

## Gdzie leżą Twoje dane
Wszystko w `%APPDATA%\RT82Software`:

| Plik | Zawartość |
|---|---|
| `kopia-pierwotna.json` | podświetlenie sprzed pierwszej zmiany |
| `uklad-pierwotny.json` | klawisze i makra sprzed pierwszej zmiany |
| `gify\` | biblioteka GIF-ów i `zestawy.json` (aplikacja niczego stąd nie kasuje) |
| `klipy.json` | klucz API KLIPY |

## Dobrze wiedzieć
- `Fn` + `Backspace` to fabrycznie osobny włącznik świateł, którego aplikacja nie widzi. Przycisk „Napraw”
  przypisuje tam standardowy włącznik RGB (na obu warstwach `Fn`).
- W efekcie 2 suwak „Prędkość” przesuwa barwę całej klawiatury; `0` oznacza kolor bez przesunięcia.
- Zmiany światła są tymczasowe, dopóki nie klikniesz „Zapisz w klawiaturze”.
- `Fn` + `Spacja` przez 3 s resetuje klawiaturę.

## Kod
| Plik | Co robi |
|---|---|
| `rt82/keyboard.py` | rdzeń: 32-bajtowe wiadomości VIA, odczyt, zmiana, zapis, kopia ustawień |
| `rt82/keymap.py` | układ klawiszy i makra |
| `rt82/clock.py` | zegar na ekranie |
| `rt82/app.py`, `tabs.py` | okno i zakładki |
| `rt82/theme.py`, `widgets.py` | wygląd (motyw `sv-ttk`, rysowane suwaki i próbki) |
| `rt82/gifs.py`, `klipy.py` | biblioteka GIF-ów, wyszukiwarka KLIPY |
| `rt82/keycodes.py`, `layout.py`, `shortcuts.py`, `effects.py` | dane o klawiaturze |
| `rt82/demo.py` | udawana klawiatura do testów i trybu demo |

Testy: `.venv\Scripts\python -m unittest discover -s tests -t .`
Opis protokołu: [`docs/rozpoznanie.md`](docs/rozpoznanie.md).

## Licencja
MIT (`LICENSE`). Noty dotyczące cudzego kodu i źródeł: [`THIRD_PARTY.md`](THIRD_PARTY.md).
