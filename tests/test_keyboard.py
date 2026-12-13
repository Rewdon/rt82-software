"""Testy rdzenia na udawanej klawiaturze (nic nie wysylaja do prawdziwej)."""

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from rt82.demo import FakeDevice
from rt82.effects import EFFECTS
from rt82.keyboard import Keyboard, KeyboardError, Lighting, load_or_create_backup

START = Lighting(brightness=255, effect=36, speed=127, hue=32, sat=239)


class KeyboardTest(unittest.TestCase):
    def setUp(self):
        self.device = FakeDevice()
        self.keyboard = Keyboard(self.device)

    def writes(self):
        return [message[:5] for message in self.device.log if message[0] != 0x08]

    def test_read(self):
        self.assertEqual(self.keyboard.read(), START)

    def test_every_message_is_32_bytes(self):
        self.keyboard.read()
        self.assertEqual({len(message) for message in self.device.log}, {32})

    def test_color_change_sends_only_color(self):
        self.keyboard.apply(replace(START, hue=170, sat=255), START)
        self.assertEqual(self.writes(), [[0x07, 3, 4, 170, 255]])

    def test_no_change_sends_nothing(self):
        self.keyboard.apply(START, START)
        self.assertEqual(self.device.log, [])

    def test_turning_on_sends_effect_first_then_everything(self):
        off = replace(START, effect=0)
        self.keyboard.apply(off, START)
        new = replace(START, effect=1, hue=10)
        self.keyboard.apply(new, off)
        self.assertEqual(self.keyboard.read(), new)

    def test_turning_off_sends_only_effect(self):
        self.keyboard.apply(replace(START, effect=0, hue=1), START)
        self.assertEqual([m[:4] for m in self.writes()], [[0x07, 3, 2, 0]])

    def test_apply_never_saves(self):
        self.keyboard.apply(replace(START, brightness=10), START)
        self.assertNotIn(0x09, [message[0] for message in self.device.log])

    def test_save(self):
        self.keyboard.save()
        self.assertEqual(self.device.log[-1][:2], [0x09, 3])

    def test_stale_reply_is_ignored(self):
        self.device.replies.append([0x08, 3, 1, 9] + [0] * 28)
        self.assertEqual(self.keyboard.read(), START)

    def test_silent_keyboard_raises(self):
        self.device.write = lambda report: len(report)
        with self.assertRaises(KeyboardError):
            self.keyboard.read()

    def test_unplugged_keyboard_raises(self):
        def broken(*_args):
            raise OSError

        self.device.write = broken
        with self.assertRaises(KeyboardError):
            self.keyboard.read()


class BackupTest(unittest.TestCase):
    def test_first_state_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sub" / "kopia.json"
            self.assertEqual(load_or_create_backup(path, START), START)
            self.assertEqual(load_or_create_backup(path, replace(START, hue=1)), START)

    def test_broken_file_raises(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "kopia.json"
            path.write_text("{zepsute", encoding="utf-8")
            with self.assertRaises(KeyboardError):
                load_or_create_backup(path, START)


class EffectsTest(unittest.TestCase):
    def test_count_matches_firmware(self):
        self.assertEqual(len(EFFECTS), 46)  # 45 efektow + "wylaczone"


if __name__ == "__main__":
    unittest.main()
