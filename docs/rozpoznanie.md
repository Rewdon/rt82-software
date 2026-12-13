# Rozpoznanie RT82 (12.12.2026)

## Urządzenie (sprawdzone na tym komputerze)
- Klawiatura po kablu: VID:PID `36B0:30A3`, nazwa „Epomaker RT82”. Dongle 2.4G: `36B0:3002`.
- Interfejs VIA: usage page `FF60`, usage `61`, raporty 32 B (przed raportem bajt report ID `0`).
- Wersja protokołu VIA: 12.

## RGB przed jakąkolwiek zmianą (kopia)
| Ustawienie | id | Wartość |
|---|---|---|
| jasność | 1 | 255 |
| efekt | 2 | 36 |
| prędkość | 3 | 127 |
| kolor (hue, sat) | 4 | 32, 239 |

- Odczyt: `08 03 <id>` (sprawdzone).
- Zapis: `07 03 <id> <wartość>`, zapis na stałe: `09 03` (standard VIA, jeszcze niesprawdzone na tej klawiaturze).
- Numery efektów (0–45) wyliczone z kodu firmware'u 0.0.7 (`rt82/effects.py`); nazwy niesprawdzone wzrokowo.
- `Fn` + `Backspace` = własny keycode `RGB_RTOG`; w nagłówku firmware'u jest osobna flaga `Led_On_Off`,
  obsługa w zamkniętej bibliotece. Sprawdzone 13.12: VIA **nie** pokazuje tego stanu. Obejście: standardowy `0x7820`.
- Układ: 4 warstwy (Windows, Mac, Fn Win, Fn Mac), macierz 6×16; 16 makr w 338 bajtach (były puste).
  Aplikacja robi kopię przed pierwszą zmianą (`%APPDATA%\RT82Software`). Komendy pokrętła (`0x14`) klawiatura nie obsługuje.
- Ekran: 13.12 synchronizacja zegara (`0x10`, `0x17`, `0x11`) przyjęta; interfejs ekranu ma usage page `00ff`.
- Zapis przez VIA działa na klawiaturze (po zmianie w aplikacji odczyt: efekt 1, hue 170, sat 255).
- Efekt 2: firmware daje wszystkim LED flagę `MODIFIER`, więc cała klawiatura ma odcień + prędkość (mod 256).
- Kolor per klawisz: brak w standardzie VIA; nie potwierdzone, czy ten firmware to potrafi.

## Ekran (z cudzych projektów, u nas niesprawdzone)
- Osobne urządzenie HID `1919:1919`, pojawia się dopiero po komendach aktywacji (`AA E2`, 5× `AA E0`) na interfejsie VIA.
- 240×135, format QGIF (bloki 4×4, RGB565). Obrazy zapisywane do flasha.
- Wgranie zastępuje cały zestaw obrazów; brak odczytu zawartości, więc nie da się zrobić kopii.
- Nieznana jest komenda do wyświetlania „na żywo” (bez zapisu do flasha).
- Można synchronizować czas.

## Źródła
- https://github.com/rickzor/open-keyboard-lcd (MIT, Python, testowane na RT82; tylko macOS/Linux: używa `fcntl`)
- https://github.com/guysoft/rt82display (Python; protokół miejscami opisany inaczej niż wyżej)
- https://github.com/Epomaker/rt82 (firmware QMK; `lib/rdr_lib` ma tylko nagłówek, więc pełnego firmware'u z tego raczej nie zbudujemy: nie flashować)

## Instrukcja producenta (V1, przejrzana 13.12.2026; nie dołączona do repo)
- Ekran sam pokazuje datę, godzinę, baterię, tryb Win/Mac, typ połączenia, blokadę Win i Caps Lock.
- Skróty ekranu: `Fn+X` wł./wył., `Fn+C` przywrócenie po zdjęciu magnetycznego ekranu, `Fn+Enter` widok, `Fn+PrawyShift` animacja.
- `Fn+Backspace` wszystkie światła; `Fn+Spacja` (3 s) reset klawiatury; `Fn+A`/`Fn+S` tryb Win/Mac; `Fn+Win` blokada Win.
- Tryb kablowy wymaga przełącznika w środkowej pozycji.
- VIA: zmiana klawiszy i makra, zapisywane w klawiaturze od razu (przed taką funkcją potrzebna kopia układu).
- Narzędzie ekranu producenta: 3 sloty GIF, synchronizacja czasu. Protokołu manual nie opisuje.
