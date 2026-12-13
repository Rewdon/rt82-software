"""Testy okna na udawanej klawiaturze (okno jest ukryte)."""

import tkinter as tk
import unittest
from types import SimpleNamespace

from rt82.app import App
from rt82.demo import FakeDevice
from rt82.effects import label, shown_hue
from rt82.keyboard import BRIGHTNESS, COLOR, EFFECT, SPEED, Keyboard


class AppCase(unittest.TestCase):
    def start(self, effect=36):
        self.device = FakeDevice()
        self.device.values[EFFECT] = [effect]
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        return App(self.root, open_keyboard=lambda: Keyboard(self.device), backup_file=None)


class PowerTest(AppCase):
    def test_slider_titles_are_visible(self):
        app = self.start()
        texts = []
        def walk(widget):
            if widget.winfo_class() == "TLabel":
                texts.append(widget.getvar(str(widget["textvariable"])) if str(widget["textvariable"])
                             else str(widget["text"]))
            for child in widget.winfo_children():
                walk(child)
        walk(app.root)
        for title in ("Odcień", "Nasycenie", "Jasność", "Prędkość"):
            self.assertIn(title, texts)

    def test_button_turns_off_and_back_to_same_effect(self):
        app = self.start()
        app.toggle()
        self.assertEqual(self.device.values[EFFECT], [0])
        self.assertEqual(app.power.get(), "RGB: wyłączone")
        app.toggle()
        self.assertEqual(self.device.values[EFFECT], [36])
        self.assertEqual(app.power.get(), "RGB: włączone")

    def test_started_while_off_turns_on_solid_color(self):
        app = self.start(effect=0)
        self.assertEqual(app.power.get(), "RGB: wyłączone")
        app.toggle()
        self.assertEqual(self.device.values[EFFECT], [1])

    def test_poll_sees_change_made_outside_app(self):
        app = self.start()
        self.device.values[EFFECT] = [0]
        app.poll()
        self.assertEqual(app.power.get(), "RGB: wyłączone")
        app.toggle()
        self.assertEqual(self.device.values[EFFECT], [36])

    def test_unplug_shows_unknown(self):
        app = self.start()

        def broken(*_args):
            raise OSError

        self.device.write = broken
        app.poll()
        self.assertEqual(app.power.get(), "RGB: ?")

    def test_switch_click_turns_rgb_off_and_on(self):
        app = self.start()
        app.power_button.invoke()
        self.assertEqual(self.device.values[EFFECT], [0])
        app.power_button.invoke()
        self.assertEqual(self.device.values[EFFECT], [36])

    def test_dragging_slider_sends_value(self):
        app = self.start()
        app.sliders["brightness"]._drag(SimpleNamespace(x=0))  # na sam poczatek toru
        app.apply()
        self.assertEqual(self.device.values[BRIGHTNESS], [0])
        self.assertEqual(app.values["brightness"].get(), "0%")

    def test_swatch_click_sends_color(self):
        app = self.start()
        app.set_color(170, 255)
        app.apply()
        self.assertEqual(self.device.values[COLOR], [170, 255])
        self.assertEqual(app.swatches.selected, 5)


class HueShiftTest(AppCase):
    """Efekt 2 dodaje predkosc do odcienia na calej klawiaturze."""

    def choose(self, app, effect):
        app.effect.set(label(effect))
        app.effect_selected()
        app.apply()

    def test_shown_hue_matches_reported_case(self):
        self.assertEqual(shown_hue(2, 208, 134), 86)  # wybrany fiolet/roz, na klawiaturze zielony
        self.assertEqual(shown_hue(1, 208, 134), 208)

    def test_choosing_effect_removes_shift_and_leaving_restores_speed(self):
        app = self.start()
        self.choose(app, 2)
        self.assertEqual(self.device.values[SPEED], [0])
        self.choose(app, 36)
        self.assertEqual(self.device.values[SPEED], [127])

    def test_started_in_effect_2_shows_real_color(self):
        app = self.start(effect=2)
        self.assertEqual(app.speed_title.get(), "Przesunięcie barwy (0 = bez)")
        app.set_color(195, 255)
        app.apply()
        self.assertEqual(self.device.values[SPEED], [0])
        self.assertEqual(app.swatches.selected, 6)  # fiolet

if __name__ == "__main__":
    unittest.main()
