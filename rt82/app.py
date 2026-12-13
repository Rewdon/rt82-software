"""Okno aplikacji (tkinter). Cala komunikacja z klawiatura idzie przez rt82.keyboard."""

import ctypes
import os
import tempfile
import tkinter as tk
from dataclasses import replace
from pathlib import Path
from tkinter import messagebox, ttk

from . import theme as theme_module
from .clock import Lcd
from .effects import EFFECTS, HUE_SHIFT_EFFECT, label, shown_hue
from .keyboard import Keyboard, KeyboardError, load_or_create_backup
from .keycodes import EPOMAKER_RGB_TOGGLE, RGB_TOGGLE
from .keymap import Keymap, load_or_create_snapshot
from .layout import FN_BACKSPACE
from .tabs import GifTab, HelpTab, KeysTab, KlipyTab, MacroTab, ScreenTab
from .widgets import GradientSlider, Swatches, rounded, to_hex

BACKUP_FILE = Path(os.environ.get("APPDATA", Path.home())) / "RT82Software" / "kopia-pierwotna.json"
APPLY_DELAY_MS = 60  # przy przeciaganiu suwaka nie zalewamy klawiatury wiadomosciami
POLL_MS = 1000  # co tyle pytamy klawiature, czy ktos zmienil efekt albo wylaczyl RGB

# Gotowe kolory: nazwa, odcien, nasycenie
PRESETS = (
    ("Czerwony", 0, 255), ("Pomarańcz", 15, 255), ("Żółty", 40, 255),
    ("Zielony", 85, 255), ("Turkus", 128, 255), ("Niebieski", 170, 255),
    ("Fiolet", 195, 255), ("Róż", 230, 200), ("Biały", 0, 0),
)


class App:
    def __init__(self, root, open_keyboard=Keyboard.open, backup_file=BACKUP_FILE, open_lcd=Lcd.open, theme=None, gif_dir=None):
        self.root = root
        self.open_keyboard = open_keyboard
        self.backup_file = backup_file
        self.open_lcd = open_lcd
        self.keymap_file = Path(backup_file).with_name("uklad-pierwotny.json") if backup_file else None
        # Biblioteka GIF-ow lezy obok kopii; bez kopii (demo, testy) w folderze tymczasowym.
        self.gif_dir = Path(gif_dir or (Path(backup_file).with_name("gify") if backup_file
                                        else tempfile.mkdtemp(prefix="rt82-gify-")))
        self.config_dir = Path(backup_file).parent if backup_file else self.gif_dir
        self.keymap_backup = None  # uklad klawiszy i makra sprzed pierwszej zmiany
        self.keyboard = None
        self.state = None  # to, co wedlug nas jest teraz ustawione w klawiaturze
        self.backup = None  # stan sprzed pierwszej zmiany
        self.pending = None  # zaplanowane wyslanie zmian
        self.speed_before = 0  # predkosc sprzed wejscia w efekt z przesunieciem barwy
        self.last_effect = 0  # ostatni wlaczony efekt: do niego wraca przycisk "Wlacz RGB"
        self._build(theme)
        self.connect()
        self.root.after(POLL_MS, self.poll)

    # ---------- budowa okna ----------

    def _build(self, theme):
        self.root.title("RT82 Software")
        self.root.resizable(False, False)
        self.palette = theme_module.apply(self.root, theme)
        self.scale = self.root.winfo_fpixels("1i") / 96  # skalowanie ekranu w Windows
        outer = ttk.Frame(self.root, padding=(20, 16, 20, 20))
        outer.grid(sticky="nsew")
        outer.columnconfigure(0, weight=1)

        header = ttk.Frame(outer)
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="RT82", style="Title.TLabel").pack(side="left")
        self.dot = tk.Canvas(header, width=12, height=12, bg=self.palette["bg"], highlightthickness=0)
        self.dot.pack(side="left", padx=(16, 6))
        self.status = tk.StringVar()
        ttk.Label(header, textvariable=self.status, style="Muted.TLabel").pack(side="left")
        ttk.Button(header, text="Połącz", command=self.connect).pack(side="right")

        notebook = ttk.Notebook(outer)
        notebook.grid(row=1, column=0, sticky="nsew", pady=(14, 0))
        light = ttk.Frame(notebook, padding=20)
        notebook.add(light, text="Światło")
        self.notebook = notebook

        self.keys_tab = KeysTab(self, notebook)
        self.macro_tab = MacroTab(self, notebook)
        self.screen_tab = ScreenTab(self, notebook)
        self.gif_tab = GifTab(self, notebook)
        self.klipy_tab = KlipyTab(self, notebook)
        self.tabs = (self.keys_tab, self.macro_tab, self.screen_tab, self.gif_tab, self.klipy_tab,
                     HelpTab(self, notebook))
        self._build_light(light)

    def _build_light(self, light):
        light.columnconfigure(0, weight=1)
        light.columnconfigure(1, weight=1)
        color = ttk.Frame(light)
        color.grid(row=0, column=0, sticky="nw", padx=(0, 16))
        effects = ttk.Frame(light)
        effects.grid(row=0, column=1, sticky="nw", padx=(16, 0))

        ttk.Label(color, text="Kolor", style="Heading.TLabel").pack(anchor="w")
        self.preview = tk.Canvas(color, width=int(310 * self.scale), height=int(56 * self.scale),
                                 bg=self.palette["bg"], highlightthickness=0)
        self.preview.pack(anchor="w", pady=(10, 10))
        self.swatches = Swatches(color, self.palette, PRESETS, self.set_color, self.scale)
        self.swatches.pack(anchor="w", pady=(0, 6))

        self.sliders, self.values = {}, {}
        accent, border = self.palette["accent"], self.palette["border"]
        tracks = {
            "hue": lambda t: to_hex(t * 255, 255),
            "sat": lambda t: to_hex(self.sliders["hue"].get(), t * 255),
            "brightness": lambda t: to_hex(self.sliders["hue"].get(), self.sliders["sat"].get(), 40 + t * 215),
            "speed": lambda t: (
                to_hex(shown_hue(HUE_SHIFT_EFFECT, self.sliders["hue"].get(), t * 255), self.sliders["sat"].get())
                if self.chosen_effect() == HUE_SHIFT_EFFECT
                else accent if t <= self.sliders["speed"].get() / 255 else border),
        }
        rows = (("hue", "Odcień", color), ("sat", "Nasycenie", color))
        ttk.Label(effects, text="Podświetlenie", style="Heading.TLabel").pack(anchor="w")
        self.power_on = tk.BooleanVar()
        self.power = tk.StringVar(value="RGB: ?")
        self.power_button = ttk.Checkbutton(effects, textvariable=self.power, variable=self.power_on,
                                            style="Switch.TCheckbutton", command=self.toggle,
                                            state="disabled")
        self.power_button.pack(anchor="w", pady=(10, 4))
        rows += (("brightness", "Jasność", effects), ("speed", "Prędkość", effects))
        for field, title, parent in rows:
            label_row = ttk.Frame(parent, width=int(310 * self.scale))
            label_row.pack(fill="x", pady=(10, 2))
            if field == "speed":
                # Napis zmienny (w efekcie 2 ten suwak przesuwa barwe). Zmienna musi byc trzymana w self,
                # inaczej Python ja usunie i napis zniknie.
                self.speed_title = tk.StringVar(value=title)
                ttk.Label(label_row, textvariable=self.speed_title).pack(side="left")
            else:
                ttk.Label(label_row, text=title).pack(side="left")
            self.values[field] = tk.StringVar(value="0%")
            ttk.Label(label_row, textvariable=self.values[field], style="Muted.TLabel").pack(side="right")
            slider = GradientSlider(parent, self.palette, tracks[field], self.slider_moved,
                                    length=310, scale=self.scale)
            self.sliders[field] = slider
            slider.pack(anchor="w")
        ttk.Label(effects, text="Efekt").pack(anchor="w", pady=(14, 4))
        self.effect = ttk.Combobox(effects, state="readonly", height=16,
                                   values=[label(n) for n in range(len(EFFECTS))])
        self.effect.pack(fill="x")
        self.effect.bind("<<ComboboxSelected>>", lambda _event: self.effect_selected())
        for slider in self.sliders.values():
            slider.draw()  # tory zaleza od innych kontrolek, wiec rysujemy po utworzeniu wszystkich

        ttk.Separator(light).grid(row=1, column=0, columnspan=2, sticky="ew", pady=(22, 14))
        bottom = ttk.Frame(light)
        bottom.grid(row=2, column=0, columnspan=2, sticky="ew")
        ttk.Button(bottom, text="Zapisz w klawiaturze", style="Accent.TButton",
                   command=self.save).pack(side="right")
        ttk.Button(bottom, text="Przywróć pierwotne", command=self.restore).pack(side="right", padx=8)
        ttk.Label(bottom, style="Muted.TLabel", justify="left", wraplength=int(320 * self.scale),
                  text="Zmiany widać od razu; bez zapisu znikną po odłączeniu. "
                       "Efekty tęczowe ignorują kolor.").pack(side="left")

        # Widoczne tylko, gdy Fn+Backspace jest jeszcze fabrycznym przyciskiem Epomakera.
        self.fix_frame = ttk.Frame(light)
        self.fix_frame.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        ttk.Label(self.fix_frame, style="Warn.TLabel",
                  text="Fn+Backspace to osobny włącznik, którego aplikacja nie widzi.").pack(side="left")
        ttk.Button(self.fix_frame, text="Napraw", command=self.fix_fn_backspace).pack(side="right")
        self.fix_frame.grid_remove()

    # ---------- rysowanie stanu koloru ----------

    def chosen_effect(self):
        return int(self.effect.get().split(".")[0]) if self.effect.get() else 0

    def effect_selected(self):
        """Wejscie w efekt 2 zeruje przesuniecie (kolor sie zgadza), wyjscie oddaje predkosc."""
        new, old = self.chosen_effect(), self.state.effect if self.state else 0
        speed = self.sliders["speed"]
        if new == HUE_SHIFT_EFFECT and old != new:
            self.speed_before = speed.get()
            speed.set(0)
        elif old == HUE_SHIFT_EFFECT and new not in (0, old) and speed.get() == 0:
            speed.set(self.speed_before or (self.backup.speed if self.backup else 127))
        self.paint_color()
        self.schedule_apply()

    def slider_moved(self):
        self.paint_color()
        self.schedule_apply()

    def paint_color(self):
        """Odswieza tory suwakow, podglad, zaznaczona probke i procenty."""
        hue, sat = self.sliders["hue"].get(), self.sliders["sat"].get()
        for field, slider in self.sliders.items():
            slider.draw()
            self.values[field].set(f"{round(slider.get() / 255 * 100)}%")
        effect = self.chosen_effect()
        self.speed_title.set("Przesunięcie barwy (0 = bez)" if effect == HUE_SHIFT_EFFECT else "Prędkość")
        hue = shown_hue(effect, hue, self.sliders["speed"].get())  # od tu: to, co widac na klawiaturze
        self.swatches.mark(hue, sat)
        width, height = int(self.preview["width"]), int(self.preview["height"])
        off = bool(self.state) and self.state.effect == 0
        self.preview.delete("all")
        rounded(self.preview, 1, 1, width - 1, height - 1, 14 * self.scale,
                fill=self.palette["field"] if off else to_hex(hue, sat), outline=self.palette["border"])
        if off:
            self.preview.create_text(width / 2, height / 2, text="RGB wyłączone",
                                     fill=self.palette["muted"], font=("Segoe UI", 10))

    def paint_status(self, connected):
        self.dot.delete("all")
        color = self.palette["good" if connected else "bad"]
        self.dot.create_oval(1, 1, 11, 11, fill=color, outline=color)

    # ---------- polaczenie i pokazywanie stanu ----------

    def connect(self):
        self.disconnect()
        try:
            self.keyboard = self.open_keyboard()
            current = self.keyboard.read()
            # Kopia powstaje zanim cokolwiek zmienimy.
            self.backup = load_or_create_backup(self.backup_file, current) if self.backup_file else current
        except KeyboardError as error:
            self.fail(error)
            return
        self.show(current)
        self.paint_status(True)
        self.status.set("Połączono z RT82.")
        try:
            # Kopia ukladu przed jakakolwiek zmiana klawiszy lub makr.
            keymap = Keymap(self.keyboard)
            if not self.keymap_backup:
                self.keymap_backup = load_or_create_snapshot(self.keymap_file, keymap)
            self.refresh_tabs()
        except KeyboardError as error:
            self.fail(error)

    def refresh_tabs(self):
        for tab in self.tabs:
            tab.refresh()
        self.check_fn_backspace()

    def disconnect(self):
        if self.pending:
            self.root.after_cancel(self.pending)
            self.pending = None
        if self.keyboard:
            self.keyboard.close()
            self.keyboard = None
        self.show_power()
        self.paint_status(False)
        self.paint_color()
        self.fix_frame.grid_remove()
        for tab in self.tabs:
            tab.clear()

    # ---------- Fn+Backspace ----------

    def check_fn_backspace(self):
        keys = self.keys_tab.keys
        if keys and any(keys[place] == EPOMAKER_RGB_TOGGLE for place in FN_BACKSPACE):
            self.fix_frame.grid()
        else:
            self.fix_frame.grid_remove()

    def fix_fn_backspace(self):
        """Podmienia skrot na standardowy wlacznik RGB, ktorego stan widac przez VIA."""
        if not self.keyboard or not messagebox.askyesno(
                "Fn+Backspace",
                "Najpierw sprawdź, że klawiatura świeci (jeśli nie: naciśnij Fn+Backspace).\n\n"
                "Po zmianie Fn+Backspace będzie włączać i wyłączać RGB tak, że aplikacja to zobaczy. "
                "Zmiana zapisze się w klawiaturze na stałe. Cofniesz ją w zakładce Klawisze.\n\n"
                "Zmienić?"):
            return
        try:
            keymap = Keymap(self.keyboard)
            for place in FN_BACKSPACE:
                if self.keys_tab.keys[place] == EPOMAKER_RGB_TOGGLE:  # nie ruszamy cudzych zmian
                    keymap.set_key(place, RGB_TOGGLE)
            self.refresh_tabs()
        except KeyboardError as error:
            self.fail(error)
            return
        self.status.set("Fn+Backspace przełącza teraz RGB widoczne w aplikacji.")

    def fail(self, error):
        self.disconnect()
        self.status.set(str(error))

    def show(self, state):
        """Ustawia suwaki i liste efektow wedlug `state`."""
        self.state = state
        for field, slider in self.sliders.items():
            slider.set(getattr(state, field))
        self.effect.set(label(state.effect))
        self.paint_color()
        self.show_power()

    def show_power(self):
        """Napis i przycisk wlaczania wedlug biezacego stanu (efekt 0 = wylaczone)."""
        if not self.keyboard or not self.state:
            self.power.set("RGB: ?")
            self.power_on.set(False)
            self.power_button.config(state="disabled")
            return
        on = self.state.effect != 0
        if on:
            self.last_effect = self.state.effect
        self.power.set("RGB: włączone" if on else "RGB: wyłączone")
        self.power_on.set(on)
        self.power_button.config(state="normal")

    # ---------- akcje ----------

    def wanted(self):
        """Stan odczytany z kontrolek okna."""
        values = {field: int(slider.get()) for field, slider in self.sliders.items()}
        return replace(self.state, effect=int(self.effect.get().split(".")[0]), **values)

    def schedule_apply(self):
        if self.keyboard and not self.pending:
            self.pending = self.root.after(APPLY_DELAY_MS, self.apply)

    def apply(self):
        self.pending = None
        new = self.wanted()
        if new == self.state:
            return
        try:
            self.keyboard.apply(new, self.state)
        except KeyboardError as error:
            self.fail(error)
            return
        self.state = new
        self.paint_color()
        self.show_power()
        if new.effect:
            self.status.set("Zmienione (niezapisane).")
        else:
            self.status.set("Zmiany zobaczysz po włączeniu RGB.")

    def toggle(self):
        if not self.keyboard:
            return
        # Gdy nie znamy poprzedniego efektu, bierzemy ten z kopii, a w ostatecznosci jednolity kolor.
        effect = 0 if self.state.effect else (self.last_effect or self.backup.effect or 1)
        self.effect.set(label(effect))
        if self.pending:
            self.root.after_cancel(self.pending)
        self.apply()

    def poll(self):
        """Zauwaza zmiany zrobione poza aplikacja (skroty Fn, VIA) i odlaczenie kabla."""
        if self.keyboard and not self.pending:
            try:
                if self.keyboard.read_effect() != self.state.effect:
                    self.show(self.keyboard.read())
            except KeyboardError as error:
                self.fail(error)
        self.root.after(POLL_MS, self.poll)

    def set_color(self, hue, sat):
        self.sliders["hue"].set(hue)
        self.sliders["sat"].set(sat)
        if self.chosen_effect() == HUE_SHIFT_EFFECT:
            self.sliders["speed"].set(0)  # probka ma dac dokladnie ten kolor
        self.paint_color()
        self.schedule_apply()

    def restore(self):
        if not self.keyboard:
            return
        self.show(self.backup)  # najpierw kontrolki...
        try:
            # ...a do klawiatury wysylamy wszystko, porownujac z tym, co ma naprawde.
            self.keyboard.apply(self.backup, self.keyboard.read())
        except KeyboardError as error:
            self.fail(error)
            return
        self.status.set("Przywrócono pierwotne (niezapisane).")

    def save(self):
        if not self.keyboard:
            return
        if not messagebox.askyesno("Zapis", "Zapisać obecne podświetlenie na stałe w klawiaturze?"):
            return
        if self.pending:  # ostatni ruch suwaka mogl jeszcze nie dojsc
            self.root.after_cancel(self.pending)
            self.apply()
            if not self.keyboard:
                return
        try:
            self.keyboard.save()
        except KeyboardError as error:
            self.fail(error)
            return
        self.status.set("Zapisano w klawiaturze.")


def run(**options):
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # ostry tekst przy skalowaniu Windows
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    App(root, **options)
    root.mainloop()
