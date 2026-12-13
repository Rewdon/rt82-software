"""Wlasne elementy rysowane na plotnie: zaokraglony prostokat, suwak z gradientem, probki kolorow."""

import colorsys
import tkinter as tk


def to_hex(hue, sat, value=255):
    """Odcien, nasycenie i jasnosc (0-255) na zapis ekranowy, np. #ff0000."""
    rgb = colorsys.hsv_to_rgb(hue / 255, sat / 255, value / 255)
    return "#" + "".join(f"{round(part * 255):02x}" for part in rgb)


def rounded(canvas, x1, y1, x2, y2, radius, **options):
    """Zaokraglony prostokat: wielokat wygladzany, z podwojonymi punktami na prostych krawedziach."""
    r = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    points = (x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r,
              x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2,
              x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1)
    return canvas.create_polygon(points, smooth=True, **options)


class GradientSlider(tk.Canvas):
    """Suwak 0-255. `colors(t)` zwraca kolor toru w miejscu t (0..1).

    get/set dzialaja jak w tk.Scale; `command` wola sie tylko po ruchu uzytkownika.
    """

    def __init__(self, parent, palette, colors, command, length=300, scale=1.0):
        self.height, self.track, self.knob = int(22 * scale), int(10 * scale), int(9 * scale)
        super().__init__(parent, width=int(length * scale), height=self.height, bg=palette["bg"],
                         highlightthickness=0, cursor="hand2", takefocus=1)
        self.length = int(length * scale)
        self.palette, self.colors, self.command = palette, colors, command
        self.value = 0
        self.bind("<Button-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<Left>", lambda _event: self._user(self.value - 5))
        self.bind("<Right>", lambda _event: self._user(self.value + 5))
        # Bez draw() tutaj: tory zaleza od innych suwakow, rysuje je okno po utworzeniu wszystkich.

    def get(self):
        return self.value

    def set(self, value):
        self.value = max(0, min(255, int(value)))
        self.draw()

    def _drag(self, event):
        self.focus_set()
        span = self.length - 2 * self.knob
        self._user(round((event.x - self.knob) / span * 255))

    def _user(self, value):
        before = self.value
        self.set(value)
        if self.value != before:
            self.command()

    def draw(self):
        self.delete("all")
        middle, half = self.height / 2, self.track / 2
        left, right = self.knob, self.length - self.knob
        steps = int(right - left)
        # Zaokraglone konce toru, potem pionowe kreski gradientu.
        for x, t in ((left, 0.0), (right, 1.0)):
            color = self.colors(t)
            self.create_oval(x - half, middle - half, x + half - 1, middle + half - 1, fill=color, outline=color)
        for step in range(steps + 1):
            self.create_line(left + step, middle - half, left + step, middle + half, fill=self.colors(step / steps))
        x = left + self.value / 255 * steps
        r = self.knob - 1
        self.create_oval(x - r, middle - r, x + r, middle + r, fill="#ffffff", outline=self.palette["border"])
        r = r * 0.55
        color = self.colors(self.value / 255)
        self.create_oval(x - r, middle - r, x + r, middle + r, fill=color, outline=color)


class Swatches(tk.Canvas):
    """Rzad okraglych probek kolorow. Zaznaczona ma obwodke."""

    def __init__(self, parent, palette, presets, command, scale=1.0):
        self.size, self.gap = int(26 * scale), int(8 * scale)
        width = len(presets) * (self.size + self.gap)
        super().__init__(parent, width=width, height=self.size + 6, bg=palette["bg"],
                         highlightthickness=0, cursor="hand2")
        self.palette, self.presets = palette, presets
        self.selected = None
        for index, (_name, hue, sat) in enumerate(presets):
            self.tag_bind(f"s{index}", "<Button-1>", lambda _event, h=hue, s=sat: command(h, s))
        self.mark(None, None)

    def mark(self, hue, sat):
        """Zaznacza probke o podanym kolorze (jesli taka jest)."""
        self.selected = next((i for i, (_n, h, s) in enumerate(self.presets) if (h, s) == (hue, sat)), None)
        self.delete("all")
        for index, (_name, h, s) in enumerate(self.presets):
            x = 3 + index * (self.size + self.gap)
            if index == self.selected:
                self.create_oval(x - 2, 1, x + self.size + 2, self.size + 5, outline=self.palette["text"], width=2)
            self.create_oval(x + 1, 4, x + self.size - 1, self.size + 2, fill=to_hex(h, s),
                             outline=self.palette["border"], tags=f"s{index}")
