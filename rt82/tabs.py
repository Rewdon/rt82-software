"""Zakladki: klawisze, makra, ekran, GIF-y, KLIPY i sciaga skrotow. Kazda ma refresh() i clear()."""

import io
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageOps, ImageTk

from . import gifs, keycodes, klipy
from .clock import sync_clock
from .keyboard import KeyboardError
from .keymap import LAYER_NAMES, Keymap, decode_macro, encode_macro, key_from_snapshot
from .layout import KEYS
from .shortcuts import SECTIONS
from .widgets import rounded

# Krotsze napisy na rysunku klawiatury
SHORT = {
    "Backspace": "Bksp", "Caps Lock": "Caps", "Page Up": "PgUp", "Page Down": "PgDn", "Delete": "Del",
    "Spacja": "Spacja", "Lewy Ctrl": "Ctrl", "Lewy Shift": "Shift", "Lewy Alt": "Alt", "Lewy Win": "Win",
    "Prawy Ctrl": "Ctrl P", "Prawy Shift": "Shift P", "Prawy Alt": "Alt P", "Prawy Win": "Win P",
    "Fn (Windows)": "Fn", "Fn (Mac)": "Fn", "Print Screen": "PrtSc", "Scroll Lock": "ScrLk",
    "Nic": "", "Jak warstwę niżej": "·",
}


class Tab:
    title = ""

    def __init__(self, app, notebook):
        self.app = app
        self.palette = app.palette
        self.scale = app.scale
        self.frame = ttk.Frame(notebook, padding=20)
        notebook.add(self.frame, text=self.title)
        self.build()

    def build(self):
        pass

    def refresh(self):
        """Po polaczeniu: odczytaj dane z klawiatury."""

    def clear(self):
        """Po rozlaczeniu."""


class KeysTab(Tab):
    title = "Klawisze"

    def build(self):
        self.keys = {}  # {(warstwa, wiersz, kolumna): kod} odczytane z klawiatury
        self.selected = None  # (wiersz, kolumna)
        self.layer = tk.IntVar(value=0)

        layers = ttk.Frame(self.frame)
        layers.pack(anchor="w")
        for index, name in enumerate(LAYER_NAMES):
            ttk.Radiobutton(layers, text=name, value=index, variable=self.layer, style="Toggle.TButton",
                            command=self.draw).pack(side="left", padx=(0, 6))

        self.hover = None
        self.unit = int(42 * self.scale)
        width = max(x + w for _r, _c, x, _y, w in KEYS)
        height = max(y + 1 for _r, _c, _x, y, _w in KEYS)
        self.canvas = tk.Canvas(self.frame, width=int(width * self.unit) + 2,
                                height=int(height * self.unit) + 4, highlightthickness=0,
                                bg=self.palette["bg"])
        self.canvas.pack(pady=16)

        self.info = tk.StringVar(value="Kliknij klawisz na rysunku.")
        ttk.Label(self.frame, textvariable=self.info, style="Heading.TLabel").pack(anchor="w")

        choose = ttk.Frame(self.frame)
        choose.pack(anchor="w", pady=6)
        self.category = ttk.Combobox(choose, state="readonly", width=22,
                                     values=[title for title, _ in keycodes.CATEGORIES])
        self.category.current(0)
        self.category.pack(side="left")
        self.category.bind("<<ComboboxSelected>>", lambda _event: self.fill_choices())
        self.choice = ttk.Combobox(choose, state="readonly", width=28, height=20)
        self.choice.pack(side="left", padx=8)
        self.modifiers = []
        for title, bit in keycodes.MODIFIERS:
            var = tk.BooleanVar()
            box = ttk.Checkbutton(choose, text=title, variable=var)
            box.pack(side="left", padx=(0, 6))
            self.modifiers.append((bit, var, box))
        self.fill_choices()

        buttons = ttk.Frame(self.frame)
        buttons.pack(fill="x", pady=4)
        ttk.Button(buttons, text="Przypisz", style="Accent.TButton", command=self.assign).pack(side="left")
        ttk.Button(buttons, text="Przywróć ten klawisz", command=self.restore_key).pack(side="left", padx=8)
        ttk.Button(buttons, text="Przywróć cały układ i makra",
                   command=self.restore_all).pack(side="right")
        ttk.Label(self.frame, style="Muted.TLabel",
                  text="Zmiany zapisują się w klawiaturze od razu i na stałe. "
                       "Układ sprzed zmian jest w kopii.").pack(anchor="w")

    def fill_choices(self):
        choices = keycodes.CATEGORIES[self.category.current()][1]
        self.choice.config(values=[name for _code, name in choices])
        self.choice.current(0)
        state = "normal" if self.category.current() == 0 else "disabled"
        for _bit, var, box in self.modifiers:
            var.set(False)
            box.config(state=state)

    def chosen_code(self):
        code = keycodes.CATEGORIES[self.category.current()][1][self.choice.current()][0]
        return code | sum(bit for bit, var, _box in self.modifiers if var.get())

    def refresh(self):
        self.keys = Keymap(self.app.keyboard).read_keys()
        self.draw()

    def clear(self):
        self.keys = {}
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        layer, unit = self.layer.get(), self.unit
        palette, radius = self.palette, 8 * self.scale
        for row, col, x, y, width in KEYS:
            box = (x * unit + 2, y * unit + 2, (x + width) * unit - 2, (y + 1) * unit - 2)
            chosen = (row, col) == self.selected
            tag = f"k{row}_{col}"
            # Ciemniejsza "podstawa" pod nasadka daje wrazenie klawisza.
            rounded(self.canvas, box[0], box[1] + 2, box[2], box[3] + 2, radius,
                    fill=palette["key_edge"], outline="", tags=tag)
            fill = palette["accent_soft" if chosen else "key_hover" if (row, col) == self.hover else "key"]
            rounded(self.canvas, *box, radius, fill=fill,
                    outline=palette["accent" if chosen else "border"], tags=tag)
            if self.keys:
                name = keycodes.name(self.keys[(layer, row, col)])
                self.canvas.create_text((box[0] + box[2]) / 2, (box[1] + box[3]) / 2,
                                        text=SHORT.get(name, name), width=box[2] - box[0] - 2,
                                        font=("Segoe UI", 8 if len(name) < 6 else 7), justify="center",
                                        fill=palette["text"], tags=tag)
            self.canvas.tag_bind(tag, "<Button-1>", lambda _event, r=row, c=col: self.select(r, c))
            self.canvas.tag_bind(tag, "<Enter>", lambda _event, k=(row, col): self.highlight(k))
        self.describe()

    def highlight(self, key):
        if key != self.hover:
            self.hover = key
            self.draw()

    def select(self, row, col):
        self.selected = (row, col)
        self.draw()

    def position(self):
        return (self.layer.get(), *self.selected)

    def describe(self):
        if not self.selected or not self.keys:
            self.info.set("Kliknij klawisz na rysunku.")
            return
        physical = keycodes.name(key_from_snapshot(self.app.keymap_backup, (0, *self.selected)))
        now = keycodes.name(self.keys[self.position()])
        self.info.set(f"Klawisz {physical} ({LAYER_NAMES[self.layer.get()]}) — teraz: {now}")

    def write(self, action, done):
        """Wspolna obsluga zapisu: wykonaj, odczytaj na nowo, pokaz wynik."""
        try:
            action(Keymap(self.app.keyboard))
            self.app.refresh_tabs()
        except KeyboardError as error:
            self.app.fail(error)
            return
        self.app.status.set(done)

    def confirm_layer_change(self, code):
        """Zmiana przelacznika warstw odcina skroty Fn, wiec pytamy."""
        old = self.keys[self.position()]
        return old == code or old not in keycodes.LAYER_CODES or messagebox.askyesno(
            "Uwaga", f"Ten klawisz to teraz „{keycodes.name(old)}”. Po zmianie część skrótów "
                     "przestanie działać. Zmienić?")

    def assign(self):
        if not self.app.keyboard or not self.selected:
            return
        position, code = self.position(), self.chosen_code()
        if self.confirm_layer_change(code):
            self.write(lambda keymap: keymap.set_key(position, code),
                       f"Zapisano: {keycodes.name(code)}.")

    def restore_key(self):
        if not self.app.keyboard or not self.selected:
            return
        position = self.position()
        code = key_from_snapshot(self.app.keymap_backup, position)
        self.write(lambda keymap: keymap.set_key(position, code), "Klawisz przywrócony.")

    def restore_all(self):
        if not self.app.keyboard or not messagebox.askyesno(
                "Przywracanie", "Przywrócić cały układ klawiszy i makra z kopii?"):
            return
        self.write(lambda keymap: keymap.restore(self.app.keymap_backup), "Układ i makra przywrócone.")


class MacroTab(Tab):
    title = "Makra"

    def build(self):
        self.macros = []
        self.capacity = 0
        top = ttk.Frame(self.frame)
        top.pack(anchor="w")
        ttk.Label(top, text="Makro").pack(side="left")
        self.number = ttk.Combobox(top, state="readonly", width=5, values=list(range(16)))
        self.number.current(0)
        self.number.pack(side="left", padx=8)
        self.number.bind("<<ComboboxSelected>>", lambda _event: self.show())
        self.note = tk.StringVar()
        ttk.Label(top, textvariable=self.note, style="Warn.TLabel").pack(side="left")

        self.text = tk.Text(self.frame, width=60, height=12, font=("Cascadia Mono", 10), undo=True,
                            bg=self.palette["field"], fg=self.palette["text"], relief="flat",
                            insertbackground=self.palette["text"], padx=12, pady=10,
                            highlightthickness=1, highlightbackground=self.palette["border"],
                            highlightcolor=self.palette["accent"])
        self.text.pack(fill="x", pady=12)

        bottom = ttk.Frame(self.frame)
        bottom.pack(fill="x")
        self.usage = tk.StringVar()
        ttk.Label(bottom, textvariable=self.usage).pack(side="left")
        ttk.Button(bottom, text="Zapisz makro", style="Accent.TButton", command=self.save).pack(side="right")
        ttk.Label(
            self.frame, style="Muted.TLabel", wraplength=int(600 * self.scale), justify="left",
            text="Makro wpisuje tekst po naciśnięciu klawisza. Przypisz je w zakładce Klawisze → Makra.\n"
                 "Enter w polu = Enter. Bez polskich liter. Nie wpisuj tu haseł: każdy program "
                 "może je odczytać z klawiatury.",
        ).pack(anchor="w", pady=(10, 0))

    def refresh(self):
        keymap = Keymap(self.app.keyboard)
        self.macros = keymap.read_macros()
        self.capacity = len(keymap.read_macro_buffer())
        self.show()

    def clear(self):
        self.macros = []
        self.text.delete("1.0", "end")
        self.usage.set("")
        self.note.set("")

    def show(self):
        if not self.macros:
            return
        text = decode_macro(self.macros[self.number.current()])
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text or "")
        self.note.set("To makro ma sekwencje z innego programu; zapis je nadpisze." if text is None else "")
        used = sum(len(macro) + 1 for macro in self.macros)
        self.usage.set(f"Zajęte {used} z {self.capacity} bajtów (wszystkie makra razem).")

    def save(self):
        if not self.app.keyboard or not self.macros:
            return
        number = self.number.current()
        macros = list(self.macros)
        try:
            macros[number] = encode_macro(self.text.get("1.0", "end-1c"))
            if sum(len(macro) + 1 for macro in macros) > self.capacity:
                raise KeyboardError("Makra nie mieszczą się w pamięci klawiatury.")
        except KeyboardError as error:  # zly tekst, klawiatura jest w porzadku
            messagebox.showerror("Makro", str(error))
            return
        if decode_macro(self.macros[number]) is None and not messagebox.askyesno(
                "Makro", "Nadpisać makro utworzone w innym programie?"):
            return
        try:
            Keymap(self.app.keyboard).write_macros(macros)
            self.refresh()
        except KeyboardError as error:
            self.app.fail(error)
            return
        self.app.status.set(f"Makro {number} zapisane w klawiaturze.")


class ScreenTab(Tab):
    title = "Ekran"

    def build(self):
        ttk.Label(self.frame, text="Zegar", style="Heading.TLabel").pack(anchor="w")
        self.result = tk.StringVar(value="Ustawia datę i godzinę na ekranie. Obrazków (GIF) nie rusza.")
        ttk.Label(self.frame, textvariable=self.result, style="Muted.TLabel",
                  wraplength=int(600 * self.scale)).pack(anchor="w", pady=(6, 12))
        self.button = ttk.Button(self.frame, text="Ustaw zegar z komputera", style="Accent.TButton",
                                 command=self.sync, state="disabled")
        self.button.pack(anchor="w")

        ttk.Separator(self.frame).pack(fill="x", pady=22)
        ttk.Label(self.frame, text="Skróty ekranu", style="Heading.TLabel").pack(anchor="w")
        grid = ttk.Frame(self.frame)
        grid.pack(anchor="w", pady=(10, 0))
        rows = next(rows for title, rows in SECTIONS if title == "Ekran")
        for index, (key, what) in enumerate(rows):
            ttk.Label(grid, text=key, style="Heading.TLabel").grid(row=index, column=0, sticky="w",
                                                                   padx=(0, 24), pady=4)
            ttk.Label(grid, text=what).grid(row=index, column=1, sticky="w", pady=4)

    def refresh(self):
        self.button.config(state="normal")

    def clear(self):
        self.button.config(state="disabled")

    def sync(self):
        if not self.app.keyboard:
            return
        self.result.set("Ustawiam zegar…")
        self.frame.update_idletasks()
        try:
            moment = sync_clock(self.app.keyboard, self.app.open_lcd)
        except KeyboardError as error:  # np. ekran zdjety; polaczenie z klawiatura moze byc dobre
            self.result.set(str(error))
            return
        self.result.set(f"Wysłano {moment:%d.%m.%Y %H:%M:%S}. Sprawdź godzinę na ekranie.")


class Player:
    """Odtwarza klatki [(obrazek PIL, ms)] na plotnie w rozmiarze ekranu klawiatury."""

    def __init__(self, parent, palette, scale):
        self.size = (int(gifs.SCREEN[0] * scale), int(gifs.SCREEN[1] * scale))
        self.canvas = tk.Canvas(parent, width=self.size[0], height=self.size[1], bg="black",
                                highlightthickness=1, highlightbackground=palette["border"])
        self.canvas.bind("<Destroy>", lambda _event: self.stop(), add="+")
        self.pictures, self.index, self.timer = [], 0, None

    def stop(self):
        if self.timer:
            self.canvas.after_cancel(self.timer)
            self.timer = None

    def clear(self):
        self.stop()
        self.canvas.delete("all")
        self.pictures, self.index = [], 0

    def play(self, frames):
        self.clear()
        for image, duration in frames:
            picture = ImageTk.PhotoImage(image.resize(self.size, Image.Resampling.LANCZOS), master=self.canvas)
            self.pictures.append((picture, max(duration, 20)))
        if self.pictures:
            self.step()

    def step(self):
        picture, duration = self.pictures[self.index % len(self.pictures)]
        self.canvas.delete("all")
        self.canvas.create_image(1, 1, image=picture, anchor="nw")
        self.index += 1
        if len(self.pictures) > 1:
            self.timer = self.canvas.after(duration, self.step)


def fit_choice(parent, variable, command):
    """Przelacznik: caly obraz z pasami albo wypelnienie ekranu."""
    row = ttk.Frame(parent)
    for text, value in (("Cały obraz", False), ("Wypełnij ekran", True)):
        ttk.Radiobutton(row, text=text, value=value, variable=variable,
                        command=command).pack(side="left", padx=(0, 10))
    return row


class GifTab(Tab):
    """Biblioteka GIF-ow i zestawy na ekran. Dziala bez klawiatury i nic do niej nie wysyla."""

    title = "GIF-y"

    def build(self):
        self.library = gifs.Library(self.app.gif_dir)
        self.slots = [None] * gifs.SLOTS  # {"file": nazwa, "fill": bool} albo None
        self.fill = tk.BooleanVar()

        top = ttk.Frame(self.frame)
        top.pack(fill="x")
        left = ttk.Frame(top)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Twoje GIF-y", style="Heading.TLabel").pack(anchor="w")
        self.table = ttk.Treeview(left, show="tree", height=5, selectmode="browse")
        self.table.column("#0", width=int(340 * self.scale))
        self.table.pack(pady=8)
        self.table.bind("<<TreeviewSelect>>", lambda _event: self.preview())
        buttons = ttk.Frame(left)
        buttons.pack(anchor="w")
        ttk.Button(buttons, text="Dodaj pliki…", style="Accent.TButton", command=self.choose).pack(side="left")
        ttk.Button(buttons, text="Otwórz folder", command=self.open_folder).pack(side="left", padx=8)

        right = ttk.Frame(top)
        right.pack(side="right", anchor="n")
        self.player = Player(right, self.palette, self.scale)
        self.player.canvas.pack()
        fit_choice(right, self.fill, self.preview).pack(anchor="w", pady=(6, 0))
        self.info = tk.StringVar()
        ttk.Label(right, textvariable=self.info, style="Muted.TLabel").pack(anchor="w")

        ttk.Separator(self.frame).pack(fill="x", pady=10)
        ttk.Label(self.frame, text="Zestaw na ekran", style="Heading.TLabel").pack(anchor="w")
        grid = ttk.Frame(self.frame)
        grid.pack(fill="x", pady=(4, 0))
        grid.columnconfigure(1, weight=1)
        self.slot_names = []
        for index in range(gifs.SLOTS):
            ttk.Label(grid, text=f"Miejsce {index + 1}").grid(row=index, column=0, sticky="w", padx=(0, 16))
            name = tk.StringVar()
            self.slot_names.append(name)
            ttk.Label(grid, textvariable=name).grid(row=index, column=1, sticky="w")
            ttk.Button(grid, text="Wstaw zaznaczony",
                       command=lambda i=index: self.put(i)).grid(row=index, column=2, padx=8, pady=2)
            ttk.Button(grid, text="Opróżnij",
                       command=lambda i=index: self.empty(i)).grid(row=index, column=3, pady=2)

        saved = ttk.Frame(self.frame)
        saved.pack(fill="x", pady=(8, 0))
        ttk.Label(saved, text="Nazwa zestawu").pack(side="left")
        self.set_name = ttk.Combobox(saved, width=28)
        self.set_name.pack(side="left", padx=8)
        self.set_name.bind("<<ComboboxSelected>>", lambda _event: self.load_set())
        ttk.Button(saved, text="Zapisz zestaw", command=self.save_set).pack(side="left")

        self.note = tk.StringVar(value="Apka nie wysyła obrazków na ekran i nie rusza tych w klawiaturze.")
        ttk.Label(self.frame, textvariable=self.note, style="Muted.TLabel",
                  wraplength=int(660 * self.scale)).pack(anchor="w", pady=(8, 0))

        self.reload()
        self.show_slots()

    # ---------- biblioteka ----------

    def reload(self, select=None):
        names = self.library.names()
        self.table.delete(*self.table.get_children())
        for name in names:
            self.table.insert("", "end", iid=name, text=name)
        try:
            self.set_name.config(values=sorted(self.library.sets(), key=str.lower))
        except gifs.GifError as error:
            self.note.set(str(error))
        if names:
            chosen = select if select in names else names[0]
            self.table.selection_set(chosen)
            self.table.see(chosen)
        self.preview()

    def selected(self):
        selection = self.table.selection()
        return selection[0] if selection else None

    def choose(self):
        types = [("Obrazki", " ".join(f"*{ext}" for ext in gifs.EXTENSIONS))]
        self.add(filedialog.askopenfilenames(title="Dodaj do biblioteki", filetypes=types))

    def add(self, paths):
        added, problems = None, []
        for path in paths:
            try:
                added = self.library.add(path)
            except (gifs.GifError, OSError) as error:
                problems.append(str(error))
        if added:
            self.reload(added)
        if problems:
            messagebox.showerror("Dodawanie", "\n".join(problems))

    def open_folder(self):
        self.library.folder.mkdir(parents=True, exist_ok=True)
        os.startfile(self.library.folder)

    # ---------- podglad ----------

    def preview(self):
        self.player.clear()
        name = self.selected()
        if not name:
            self.info.set("Dodaj pierwszy plik.")
            return
        try:
            self.player.play(gifs.frames(self.library.path(name), self.fill.get()))
            self.info.set(self.library.describe(name))
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
            self.info.set("Nie da się otworzyć tego pliku.")

    # ---------- zestawy ----------

    def show_slots(self):
        for name, slot in zip(self.slot_names, self.slots):
            if not slot:
                name.set("— puste —")
                continue
            missing = "" if self.library.path(slot["file"]).exists() else " (brak pliku!)"
            name.set(slot["file"] + (" · wypełnia" if slot["fill"] else "") + missing)

    def put(self, index):
        if self.selected():
            self.slots[index] = {"file": self.selected(), "fill": self.fill.get()}
            self.show_slots()

    def empty(self, index):
        self.slots[index] = None
        self.show_slots()

    def save_set(self):
        title = self.set_name.get().strip()
        if not title or not any(self.slots):
            self.note.set("Wpisz nazwę i wstaw przynajmniej jeden obrazek.")
            return
        try:
            old = self.library.sets().get(title)
            if old and old != self.slots and not messagebox.askyesno("Zestaw", f"Nadpisać zestaw „{title}”?"):
                return
            self.library.save_set(title, self.slots)
        except (gifs.GifError, OSError) as error:
            self.note.set(str(error))
            return
        self.reload(self.selected())
        self.note.set(f"Zestaw „{title}” zapisany na komputerze.")

    def load_set(self):
        title = self.set_name.get()
        try:
            slots = self.library.sets()[title]
        except (gifs.GifError, KeyError) as error:
            self.note.set(str(error))
            return
        self.slots = (list(slots) + [None] * gifs.SLOTS)[:gifs.SLOTS]
        self.show_slots()
        self.note.set(f"Wczytany zestaw „{title}”.")


class KlipyTab(Tab):
    """Wyszukiwarka KLIPY. Obrazki tylko w pamieci programu, nigdy na dysku."""

    title = "KLIPY"
    PLACEHOLDER = "Search KLIPY"  # napis wymagany przez KLIPY
    COLUMNS = 4

    def build(self):
        self.settings_file = self.app.config_dir / "klipy.json"
        self.settings = klipy.load_settings(self.settings_file)
        self.get = klipy.http_get  # testy podstawiaja wlasne
        self.results, self.thumbnails, self.data = [], [], None
        self.query, self.page, self.has_next = "", 1, False
        self.search_number = self.preview_number = 0  # odpowiedzi na starsze pytania pomijamy
        self.thumb_size = (int(154 * self.scale), int(87 * self.scale))
        self.fill = tk.BooleanVar()

        top = ttk.Frame(self.frame)
        top.pack(fill="x")
        self.entry = ttk.Entry(top, width=36)
        self.entry.pack(side="left")
        self.entry.bind("<FocusIn>", lambda _event: self.hide_placeholder())
        self.entry.bind("<FocusOut>", lambda _event: self.show_placeholder())
        self.entry.bind("<Return>", lambda _event: self.new_search())
        self.placeholder = False
        self.show_placeholder()
        ttk.Button(top, text="Szukaj", style="Accent.TButton", command=self.new_search).pack(side="left", padx=8)
        ttk.Label(top, text="Powered by KLIPY", style="Muted.TLabel").pack(side="right")

        grid = ttk.Frame(self.frame)
        grid.pack(anchor="w", pady=(10, 6))
        self.cells = []
        for index in range(klipy.PER_PAGE):
            cell = tk.Canvas(grid, width=self.thumb_size[0], height=self.thumb_size[1], bg=self.palette["field"],
                             highlightthickness=1, highlightbackground=self.palette["border"], cursor="hand2")
            cell.grid(row=index // self.COLUMNS, column=index % self.COLUMNS, padx=(0, 8), pady=(0, 8))
            cell.bind("<Button-1>", lambda _event, i=index: self.pick(i))
            self.cells.append(cell)

        pages = ttk.Frame(self.frame)
        pages.pack(fill="x")
        self.back = ttk.Button(pages, text="‹ Poprzednie", state="disabled", command=lambda: self.turn(-1))
        self.back.pack(side="left")
        self.forward = ttk.Button(pages, text="Następne ›", state="disabled", command=lambda: self.turn(1))
        self.forward.pack(side="left", padx=8)
        self.note = tk.StringVar()
        ttk.Label(pages, textvariable=self.note, style="Muted.TLabel",
                  wraplength=int(420 * self.scale)).pack(side="left", padx=8)

        bottom = ttk.Frame(self.frame)
        bottom.pack(fill="x", pady=(10, 0))
        self.player = Player(bottom, self.palette, self.scale)
        self.player.canvas.pack(side="left")
        side = ttk.Frame(bottom)
        side.pack(side="left", fill="both", expand=True, padx=(16, 0))
        self.picked = tk.StringVar(value="Kliknij wynik, żeby zobaczyć go w proporcjach ekranu.")
        ttk.Label(side, textvariable=self.picked, wraplength=int(400 * self.scale)).pack(anchor="w")
        fit_choice(side, self.fill, self.show_preview).pack(anchor="w", pady=4)
        ttk.Label(side, style="Muted.TLabel", text="GIF-y z KLIPY nie są zapisywane na komputerze.").pack(anchor="w")

        key_row = ttk.Frame(side)
        key_row.pack(anchor="w", side="bottom")
        ttk.Label(key_row, text="Klucz API").pack(side="left")
        self.key = ttk.Entry(key_row, width=22, show="•")
        self.key.pack(side="left", padx=8)
        ttk.Button(key_row, text="Zapisz klucz", command=self.save_key).pack(side="left")
        self.note.set("Klucz zapisany." if self.settings.get("key") else "Wpisz klucz API z partner.klipy.com.")

    # ---------- pole wyszukiwania i klucz ----------

    def show_placeholder(self):
        if not self.entry.get():
            self.entry.insert(0, self.PLACEHOLDER)
            self.entry.configure(foreground=self.palette["muted"])
            self.placeholder = True

    def hide_placeholder(self):
        if self.placeholder:
            self.entry.delete(0, "end")
            self.entry.configure(foreground=self.palette["text"])
            self.placeholder = False

    def save_key(self):
        try:
            self.settings = klipy.save_key(self.settings_file, self.key.get())
        except (klipy.KlipyError, OSError) as error:
            self.note.set(str(error))
            return
        self.key.delete(0, "end")
        self.note.set("Klucz zapisany.")

    # ---------- wyszukiwanie ----------

    def background(self, work, done):
        """Siec w osobnym watku, zeby okno nie zamarzalo; done(wynik, blad) wraca do okna."""
        box = []

        def run():
            try:
                box.append((work(), None))
            except Exception as error:  # watek nie moze zgubic bledu
                box.append((None, error))

        def wait():
            if box:
                done(*box[0])
            else:
                self.frame.after(50, wait)

        threading.Thread(target=run, daemon=True).start()
        wait()

    def explain(self, error):
        return str(error) if isinstance(error, klipy.KlipyError) else "Nie udało się pokazać tego GIF-a."

    def new_search(self):
        query = "" if self.placeholder else self.entry.get().strip()
        if query:
            self.query, self.page = query, 1
            self.load_page()

    def turn(self, step):
        self.page += step
        self.load_page()

    def load_page(self):
        self.search_number += 1
        number, settings, query, page = self.search_number, self.settings, self.query, self.page
        self.note.set("Szukam…")
        self.back.config(state="disabled")
        self.forward.config(state="disabled")

        def work():
            results, has_next = klipy.search(settings, query, page, self.get)
            return results, has_next, [self.thumbnail(result.thumbnail) for result in results]

        self.background(work, lambda value, error: self.show_page(number, value, error))

    def thumbnail(self, url):
        """Pierwsza klatka jako maly obrazek; None, gdy tego jednego nie da sie pobrac."""
        try:
            with Image.open(io.BytesIO(self.get(url)), formats=("GIF",)) as image:
                return ImageOps.pad(image.convert("RGB"), self.thumb_size, color="black")
        except (klipy.KlipyError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
            return None

    def show_page(self, number, value, error):
        if number != self.search_number:
            return
        for cell in self.cells:
            cell.delete("all")
        self.results, self.thumbnails = [], []
        if error:
            self.note.set(self.explain(error))
            return
        self.results, self.has_next, images = value
        for cell, image in zip(self.cells, images):
            if image:
                self.thumbnails.append(ImageTk.PhotoImage(image, master=cell))
                cell.create_image(1, 1, image=self.thumbnails[-1], anchor="nw")
        self.back.config(state="normal" if self.page > 1 else "disabled")
        self.forward.config(state="normal" if self.has_next else "disabled")
        self.note.set(f"Strona {self.page}." if self.results else "Nic nie znaleziono.")

    # ---------- podglad wybranego ----------

    def pick(self, index):
        if index >= len(self.results):
            return
        self.preview_number += 1
        number, result = self.preview_number, self.results[index]
        self.data = None
        self.player.clear()
        self.picked.set("Pobieram…")

        def done(data, error):
            if number != self.preview_number:
                return
            if error:
                self.picked.set(self.explain(error))
                return
            self.data = data
            self.picked.set(result.title or "GIF z KLIPY")
            self.show_preview()

        self.background(lambda: self.get(result.preview), done)

    def show_preview(self):
        if not self.data:
            return
        try:
            self.player.play(gifs.frames(io.BytesIO(self.data), self.fill.get(), formats=("GIF",)))
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
            self.picked.set("Nie udało się pokazać tego GIF-a.")


class HelpTab(Tab):
    title = "Skróty"

    def build(self):
        table = ttk.Treeview(self.frame, columns=("what",), height=16)
        table.heading("#0", text="Skrót")
        table.heading("what", text="Działanie")
        scale = self.frame.winfo_fpixels("1i") / 96
        table.column("#0", width=int(220 * scale))
        table.column("what", width=int(380 * scale))
        for title, rows in SECTIONS:
            section = table.insert("", "end", text=title, open=True)
            for key, what in rows:
                table.insert(section, "end", text=key, values=(what,))
        bar = ttk.Scrollbar(self.frame, orient="vertical", command=table.yview)
        table.config(yscrollcommand=bar.set)
        table.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
