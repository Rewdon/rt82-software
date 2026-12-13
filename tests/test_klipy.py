import io
import json
import shutil
import tempfile
import tkinter as tk
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from PIL import Image

from rt82 import klipy
from rt82.app import App
from rt82.demo import FakeDevice
from rt82.keyboard import Keyboard

SETTINGS = {"key": "testowy-klucz", "customer_id": "abc"}


def gif_bytes():
    buffer = io.BytesIO()
    frames = [Image.new("RGB", (64, 36), color) for color in ("red", "blue")]
    frames[0].save(buffer, "GIF", save_all=True, append_images=frames[1:], duration=80, loop=0)
    return buffer.getvalue()


def answer(count=2, has_next=True):
    """Odpowiedz w ksztalcie z kodu oficjalnej aplikacji demo KLIPY."""
    def item(n):
        variants = {size: {"gif": {"url": f"https://static.klipy.com/{n}-{size}.gif", "width": 64,
                                   "height": 36, "size": 1}} for size in ("hd", "md", "sm", "xs")}
        return {"slug": f"s{n}", "title": f"kot {n}", "type": "gif", "file": variants}

    items = [item(n) for n in range(count)] + [{"type": "ad", "content": "<p>", "width": 1, "height": 1}]
    return json.dumps({"result": True, "data": {"data": items, "has_next": has_next}}).encode()


class FakeWeb:
    def __init__(self):
        self.asked = []

    def __call__(self, url):
        self.asked.append(url)
        return answer() if "/search?" in url else gif_bytes()


class SearchTest(unittest.TestCase):
    def test_request_and_parsing(self):
        web = FakeWeb()
        results, has_next = klipy.search(SETTINGS, "kot i pies", 2, web)
        self.assertTrue(web.asked[0].startswith("https://api.klipy.com/api/v1/testowy-klucz/gifs/search?"))
        self.assertIn("q=kot+i+pies&page=2&per_page=8&customer_id=abc", web.asked[0])
        self.assertEqual([r.title for r in results], ["kot 0", "kot 1"])  # kolejnosc zachowana, reklama pominieta
        self.assertEqual(results[0].thumbnail, "https://static.klipy.com/0-xs.gif")
        self.assertEqual(results[0].preview, "https://static.klipy.com/0-md.gif")
        self.assertTrue(has_next)

    def test_no_key_and_strange_answer(self):
        with self.assertRaises(klipy.KlipyError):
            klipy.search({}, "kot", get=FakeWeb())
        for raw in (b"<html>", b"{}", b'{"result": true}'):
            with self.assertRaises(klipy.KlipyError):
                klipy.search(SETTINGS, "kot", get=lambda url, raw=raw: raw)

    def test_only_klipy_addresses(self):
        for url in ("http://static.klipy.com/a.gif", "https://zly-klipy.com/a.gif",
                    "https://klipy.com.example.org/a.gif", "file:///C:/a.gif"):
            with mock.patch.object(klipy.OPENER, "open") as network, self.assertRaises(klipy.KlipyError):
                klipy.http_get(url)
            network.assert_not_called()

    def test_redirect_outside_klipy_is_refused(self):
        handler = klipy.OnlyKlipyRedirects()
        request = urllib.request.Request("https://static.klipy.com/a.gif")
        for target in ("https://example.org/a.gif", "http://static.klipy.com/a.gif", "http://127.0.0.1/"):
            with self.assertRaises(klipy.KlipyError):
                handler.redirect_request(request, None, 302, "Found", {}, target)
        allowed = handler.redirect_request(request, None, 302, "Found", {}, "https://static1.klipy.com/a.gif")
        self.assertEqual(allowed.full_url, "https://static1.klipy.com/a.gif")
        self.assertTrue(any(isinstance(h, klipy.OnlyKlipyRedirects) for h in klipy.OPENER.handlers))

    def test_error_message_does_not_contain_key(self):
        url = "https://api.klipy.com/api/v1/tajny-klucz/gifs/search?q=a"
        for code in (401, 429):
            error = urllib.error.HTTPError(url, code, "x", {}, None)
            with mock.patch.object(klipy.OPENER, "open", side_effect=error):
                with self.assertRaises(klipy.KlipyError) as caught:
                    klipy.http_get(url)
            self.assertNotIn("tajny", str(caught.exception))


class KlipyTabTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        app = App(self.root, open_keyboard=lambda: Keyboard(FakeDevice()), backup_file=None, gif_dir=self.folder)
        self.tab = app.klipy_tab
        self.web = FakeWeb()
        self.tab.get = self.web
        self.tab.background = self.now

    @staticmethod
    def now(work, done):
        try:
            done(work(), None)
        except Exception as error:
            done(None, error)

    def search(self, text):
        self.tab.hide_placeholder()
        self.tab.entry.insert(0, text)
        self.tab.new_search()

    def test_placeholder_is_not_searched(self):
        self.assertEqual(self.tab.entry.get(), "Search KLIPY")
        self.tab.new_search()
        self.assertEqual(self.web.asked, [])

    def test_search_and_preview_save_no_media(self):
        self.tab.key.insert(0, "testowy-klucz")
        self.tab.save_key()
        self.search("kot")
        self.assertEqual(len(self.tab.thumbnails), 2)
        self.tab.pick(1)
        self.assertEqual(len(self.tab.player.pictures), 2)
        self.assertEqual(self.tab.picked.get(), "kot 1")
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["klipy.json"])
        self.assertEqual(self.tab.key.get(), "")

    def test_without_key_shows_hint(self):
        self.search("kot")
        self.assertIn("klucz", self.tab.note.get())


if __name__ == "__main__":
    unittest.main()
