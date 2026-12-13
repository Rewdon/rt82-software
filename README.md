# RT82 Software

An unofficial, open-source Windows app for the **Epomaker RT82** keyboard: RGB lighting, key remapping, text
macros, the screen clock, a local GIF library and GIF search. No browser tool needed.

*Polska wersja: [README.pl.md](README.pl.md)*

> **The app interface is currently in Polish. An English version is planned.** Until then, this README gives the
> Polish labels next to the English names.

![Lighting tab](docs/screenshots/light.png)

## Contents
- [Before you start](#before-you-start)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Using the app](#using-the-app)
- [Where your data lives](#where-your-data-lives)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [How it works](#how-it-works)
- [Development](#development)
- [Disclaimer, license and credits](#disclaimer-license-and-credits)

## Before you start
- **Tested on a single unit:** one RT82 (USB ID `36B0:30A3`) on Windows 11. A different keyboard revision or
  firmware may use other effect numbers or another key layout.
- **Key and macro changes are written to the keyboard immediately and permanently.** The app saves a copy of your
  original layout before the first change and can restore it. You still use it at your own risk.
- **Never put passwords in macros.** Any program on your computer can read them back from the keyboard.
- The app does **not** flash or modify firmware.

## Features
| Area | What you can do |
|---|---|
| Lighting (*Światło*) | Pick a color, one of 46 effects, brightness and speed; turn RGB on and off; save to the keyboard or go back to your original settings |
| Keys (*Klawisze*) | Remap keys on 4 layers: Windows, Mac, Fn (Windows), Fn (Mac) |
| Macros (*Makra*) | Edit 16 text macros |
| Screen (*Ekran*) | Set the date and time on the detachable screen from your PC |
| GIFs (*GIF-y*) | Keep a GIF library on your PC, preview images at screen proportions, save sets |
| KLIPY | Search and preview GIFs from [KLIPY](https://klipy.com/) with your own API key |
| Shortcuts (*Skróty*) | A cheat sheet of the keyboard's built-in shortcuts |

The window follows the Windows light or dark theme.

**Not available yet:** sending images to the keyboard screen. The app neither uploads nor erases them.

## Requirements
- Windows 11 (other versions are untested)
- [Python](https://www.python.org/downloads/) 3.14 (the version it was tested with)
- [Git](https://git-scm.com/)
- An Epomaker RT82 **connected by cable**, with the switch on the underside in the **middle** position.
  Bluetooth and the 2.4 GHz dongle are not supported.

## Installation
In PowerShell:

```powershell
git clone https://github.com/Rewdon/rt82-software.git
cd rt82-software
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

No keyboard at hand? Try the app with a simulated one:

```powershell
.venv\Scripts\python main.py --demo
```

### Building an `.exe`
```powershell
powershell -File build.ps1
```
The script installs PyInstaller into `.venv`, runs the tests and creates `dist\RT82 Software.exe`. If Windows
blocks the script, run `powershell -ExecutionPolicy Bypass -File build.ps1` after reading what it does.

## Using the app

### Lighting
Changes show on the keyboard right away but are lost when you unplug it, until you click **Zapisz w klawiaturze**
(Save to keyboard). **Przywróć pierwotne** (Restore original) brings back the settings from before your first change.

Two things that may surprise you:
- **`Fn` + `Backspace`** is a factory light switch that the app cannot see. The **Napraw** (Fix) button assigns the
  standard RGB toggle to that shortcut on both `Fn` layers, so the app always shows the real state.
- In **effect 2** every key gets `hue + speed`, so the speed slider shifts the color. Set it to `0` to get the
  color you picked.

Rainbow effects ignore the chosen color.

### Keys
![Keys tab](docs/screenshots/keys.png)

Choose a layer, click a key, pick a category and a function, then click **Przypisz** (Assign). Categories: regular
keys (with optional Ctrl, Shift, Alt, Win), media and system, modifiers, macros, lighting, layers and modes,
Epomaker functions and others.

You can restore a single key or the whole layout together with the macros. Be careful with `Fn` keys: if you
reassign one, the shortcuts behind it stop working. The app asks before doing that.

### Macros
A macro types a piece of text when you press its key. Select a macro, type the text, click **Zapisz makro**
(Save macro), then assign it to a key in the Keys tab. All 16 macros share 338 bytes. Plain ASCII, `Enter` and
`Tab` only, so no accented characters.

### Screen clock
Click **Ustaw zegar z komputera** (Set clock from PC). The screen must be attached; after re-attaching it press
`Fn` + `C`.

### GIF library
![GIF tab](docs/screenshots/gifs.png)

Add GIF, PNG or JPG files with **Dodaj pliki** (Add files). The app copies them into its own folder and leaves your
originals alone. Preview each one as **Cały obraz** (whole image, with black bars) or **Wypełnij ekran** (fill the
screen, cropped), and group up to three into a named set.

Sets stay on your PC for now. Uploading to the screen is not implemented; when it is, one upload will replace
**all** images on the keyboard, and they cannot be read back. Keep your own copies of anything you care about.

### KLIPY search
1. Create an account at [partner.klipy.com](https://partner.klipy.com/) and generate an API key.
2. In the **KLIPY** tab paste it into **Klucz API** and click **Zapisz klucz** (Save key).
3. Type a query in the *Search KLIPY* field.

A test key is limited to 100 requests per hour. No key ships with this project: everyone uses their own.
Your search terms and a random identifier are sent to KLIPY. KLIPY images are shown from memory and are **not saved
to disk**, following KLIPY's [integration requirements](https://docs.klipy.com/integration-requirements). Make sure
your use complies with KLIPY's terms.

*Powered by KLIPY.*

## Where your data lives
Everything is in `%APPDATA%\RT82Software`:

| File | Content |
|---|---|
| `kopia-pierwotna.json` | Lighting from before the first change |
| `uklad-pierwotny.json` | Keys and macros from before the first change |
| `gify\` | GIF library and `zestawy.json` (sets). The app never deletes from it |
| `klipy.json` | Your KLIPY API key, stored as plain text, and the random identifier |

The two copies are created once and never overwritten. If you connect a different RT82, move them elsewhere first.

## Troubleshooting
| Problem | What to try |
|---|---|
| *Nie widzę RT82* (keyboard not found) | Use a data cable, set the switch to the middle position, click **Połącz** (Connect) |
| *Klawiatura nie odpowiada* (no response) | Close other tools that talk to the keyboard, such as VIA in a browser |
| *Ekran się nie zgłosił* (screen not found) | Re-attach the screen and press `Fn` + `C` |
| Lights stay off | Press `Fn` + `Backspace`, then use the **Napraw** button |
| Color differs from the picked one | Effect 2: set the hue shift to `0`. Rainbow effects ignore color |
| KLIPY error 404 | The API key is wrong |
| KLIPY limit reached | Wait an hour or request production access from KLIPY |
| Keyboard behaves strangely | Restore the layout in the app, or hold `Fn` + `Space` for 3 s to reset the keyboard |

## Roadmap
- [ ] Upload images from the library to the keyboard screen
- [ ] Put a KLIPY GIF on the screen (only with KLIPY's written approval)
- [ ] English version of the app interface

## How it works
- **Lighting, keys and macros** use the [VIA](https://www.caniusevia.com/) protocol over raw HID: 32-byte messages
  to the keyboard's vendor interface.
- **The screen** shows up as a second USB device only after an activation command; the clock is sent to it.

Notes from reverse engineering, in Polish: [docs/rozpoznanie.md](docs/rozpoznanie.md).

| File | Responsibility |
|---|---|
| `main.py` | Entry point |
| `rt82/keyboard.py` | VIA messages, lighting, lighting backup |
| `rt82/keymap.py` | Key layout and macros |
| `rt82/clock.py` | Screen clock |
| `rt82/app.py`, `rt82/tabs.py` | Window and tabs (tkinter) |
| `rt82/theme.py`, `rt82/widgets.py` | Look: `sv-ttk` theme, custom sliders and swatches |
| `rt82/gifs.py`, `rt82/klipy.py` | GIF library and KLIPY client |
| `rt82/keycodes.py`, `layout.py`, `shortcuts.py`, `effects.py` | Keyboard data |
| `rt82/demo.py` | Simulated keyboard for tests and demo mode |

## Development
```powershell
.venv\Scripts\python -m unittest discover -s tests -t .
```
The tests run against the simulated keyboard, so no hardware is needed. They open hidden tkinter windows and need a
desktop session.

Bug reports are welcome, especially from other RT82 units: include your Windows version, the USB ID of the keyboard
and the message shown by the app. Never post your API key.

## Disclaimer, license and credits
This project is not affiliated with or endorsed by Epomaker or KLIPY. Names and trademarks belong to their owners.
The software comes without any warranty.

Released under the [MIT License](LICENSE). Credits and third-party notices: [THIRD_PARTY.md](THIRD_PARTY.md).
