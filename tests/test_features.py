"""Testy ukladu klawiszy, makr, zegara i zakladek na udawanej klawiaturze."""

import datetime
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

from rt82 import keycodes
from rt82.app import App
from rt82.clock import sync_clock, time_bytes
from rt82.demo import FakeDevice, FakeLcd
from rt82.keyboard import Keyboard, KeyboardError
from rt82.keymap import (Keymap, decode_macro, encode_macro, key_from_snapshot,
                         load_or_create_snapshot)
from rt82.layout import FN_BACKSPACE, KEYS


class KeymapTest(unittest.TestCase):
    def setUp(self):
        self.device = FakeDevice()
        self.keymap = Keymap(Keyboard(self.device))

    def test_read_keys(self):
        keys = self.keymap.read_keys()
        self.assertEqual(len(keys), 4 * 6 * 16)
        self.assertEqual(keys[(0, 3, 1)], 0x04)
        self.assertEqual(keys[(2, 1, 13)], keycodes.EPOMAKER_RGB_TOGGLE)

    def test_set_key(self):
        self.keymap.set_key((0, 3, 1), 0x0106)
        self.assertEqual(self.keymap.read_keys()[(0, 3, 1)], 0x0106)

    def test_set_key_detects_refusal(self):
        real = self.device.write

        def ignore_writes(report):
            if report[1] == 0x05:  # odpowiada echem, ale nie zapisuje
                self.device.replies.append(list(report[1:]))
                return len(report)
            return real(report)

        self.device.write = ignore_writes
        with self.assertRaises(KeyboardError):
            self.keymap.set_key((0, 3, 1), 0x05)

    def test_macros_round_trip_keeps_others(self):
        macros = self.keymap.read_macros()
        self.assertEqual(macros, [b""] * 16)
        macros[0], macros[15] = encode_macro("a" * 60 + "\n"), encode_macro("koniec")
        self.keymap.write_macros(macros)
        self.assertEqual(self.keymap.read_macros(), macros)
        self.assertEqual(self.device.macros[-1], 0)

    def test_too_long_macros_are_not_written(self):
        with self.assertRaises(KeyboardError):
            self.keymap.write_macros([b"a" * 400] + [b""] * 15)
        self.assertNotIn(0x0F, [message[0] for message in self.device.log])

    def test_macro_text(self):
        with self.assertRaises(KeyboardError):
            encode_macro("zażółć")
        self.assertIsNone(decode_macro(b"\x01\x02\xe0"))

    def test_restore(self):
        before = self.keymap.snapshot()
        self.keymap.set_key((0, 3, 1), 0x05)
        self.keymap.write_macros([b"x"] + [b""] * 15)
        self.keymap.restore(before)
        self.assertEqual(self.keymap.snapshot(), before)

    def test_backup_file_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "uklad.json"
            first = load_or_create_snapshot(path, self.keymap)
            self.keymap.set_key((0, 3, 1), 0x05)
            self.assertEqual(load_or_create_snapshot(path, self.keymap), first)


class NamesAndLayoutTest(unittest.TestCase):
    def test_names(self):
        self.assertEqual(keycodes.name(0x0106), "Ctrl+C")
        self.assertEqual(keycodes.name(0x0808), "Win+E")
        self.assertEqual(keycodes.name(0x7E0A), "Światła wł./wył. (Epomaker)")
        self.assertEqual(keycodes.name(0x9999), "0x9999")

    def test_layout_has_80_distinct_keys(self):
        self.assertEqual(len(KEYS), 80)
        self.assertEqual(len({(row, col) for row, col, *_ in KEYS}), 80)


class ClockTest(unittest.TestCase):
    def test_time_bytes(self):
        sunday = datetime.datetime(2026, 12, 13, 14, 5, 9)
        self.assertEqual(list(time_bytes(sunday)), [2, 0, 2, 6, 1, 2, 0, 1, 3, 1, 4, 0, 5, 0, 9])

    def test_sync_sends_only_time_commands(self):
        device, lcd = FakeDevice(), FakeLcd()
        sync_clock(Keyboard(device), lambda: lcd)
        self.assertEqual([m[:2] for m in device.log], [[0xAA, 0xE2]] + [[0xAA, 0xE0]] * 5)
        self.assertEqual([command for command, *_ in lcd.commands], [0x10, 0x17, 0x11])


class TabsTest(unittest.TestCase):
    def setUp(self):
        self.device = FakeDevice()
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.lcd = FakeLcd()
        self.app = App(self.root, open_keyboard=lambda: Keyboard(self.device), backup_file=None,
                       open_lcd=lambda: self.lcd)

    def keys(self):
        return Keymap(self.app.keyboard).read_keys()

    def test_connecting_writes_nothing(self):
        written = {0x05, 0x07, 0x09, 0x0F, 0x13}
        self.assertFalse(written & {message[0] for message in self.device.log})

    def test_assign_and_restore_key(self):
        tab = self.app.keys_tab
        tab.select(3, 1)
        tab.modifiers[0][1].set(True)  # Ctrl
        tab.choice.current(2)  # C
        tab.assign()
        self.assertEqual(self.keys()[(0, 3, 1)], 0x0106)
        tab.restore_key()
        self.assertEqual(self.keys()[(0, 3, 1)], 0x04)

    def test_fix_fn_backspace_and_restore_all(self):
        with mock.patch("tkinter.messagebox.askyesno", return_value=True):
            self.app.fix_fn_backspace()
            self.assertEqual([self.keys()[p] for p in FN_BACKSPACE], [keycodes.RGB_TOGGLE] * 2)
            self.assertFalse(self.app.fix_frame.grid_info())
            self.app.keys_tab.restore_all()
        self.assertEqual([self.keys()[p] for p in FN_BACKSPACE], [keycodes.EPOMAKER_RGB_TOGGLE] * 2)
        self.assertTrue(self.app.fix_frame.grid_info())
        self.assertEqual(key_from_snapshot(self.app.keymap_backup, FN_BACKSPACE[0]), 0x7E0A)

    def test_fix_leaves_user_changed_key_alone(self):
        self.app.keys_tab.layer.set(2)
        Keymap(self.app.keyboard).set_key(FN_BACKSPACE[0], 0x04)
        self.app.refresh_tabs()
        with mock.patch("tkinter.messagebox.askyesno", return_value=True):
            self.app.fix_fn_backspace()
        self.assertEqual([self.keys()[p] for p in FN_BACKSPACE], [0x04, keycodes.RGB_TOGGLE])

    def test_declined_question_writes_nothing(self):
        with mock.patch("tkinter.messagebox.askyesno", return_value=False):
            self.app.fix_fn_backspace()
        self.assertNotIn(0x05, [message[0] for message in self.device.log])

    def test_save_macro(self):
        self.app.macro_tab.text.insert("1.0", "hej")
        self.app.macro_tab.save()
        self.assertEqual(Keymap(self.app.keyboard).read_macros()[0], b"hej")

    def test_clock_button(self):
        self.app.screen_tab.sync()
        self.assertEqual(len(self.lcd.commands), 3)
        self.assertIn("Wysłano", self.app.screen_tab.result.get())

    def test_unplug_clears_tabs(self):
        self.app.fail(KeyboardError("odłączona"))
        self.assertEqual(self.app.keys_tab.keys, {})
        self.assertEqual(str(self.app.screen_tab.button["state"]), "disabled")


if __name__ == "__main__":
    unittest.main()
