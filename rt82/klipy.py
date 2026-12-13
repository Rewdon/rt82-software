"""Wyszukiwarka GIF-ow KLIPY (https://klipy.com/developers).

Obrazkow z KLIPY nie zapisujemy na dysku: zyja tylko w pamieci programu.
Wymagaja tego zasady KLIPY: https://docs.klipy.com/integration-requirements
Zapytania i obrazki ida prosto z aplikacji do KLIPY, pod adresami z odpowiedzi.
"""

import http.client
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections import namedtuple

API = "https://api.klipy.com/api/v1/"
PER_PAGE = 8  # najmniej, na ile pozwala API, i tyle miesci sie w oknie
MAX_BYTES = 15 * 1024 * 1024
KEY_PATTERN = re.compile(r"[A-Za-z0-9_-]+")  # klucz trafia do adresu, wiec nic innego nie wpuszczamy

# thumbnail: maly GIF do siatki wynikow, preview: wiekszy do podgladu
Result = namedtuple("Result", "title thumbnail preview")


class KlipyError(Exception):
    """Blad z komunikatem dla uzytkownika. Nie zawiera adresu, bo w adresie jest klucz."""


def load_settings(file):
    """{"key": klucz API, "customer_id": losowy identyfikator} albo {}."""
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_key(file, key):
    key = key.strip()
    if not KEY_PATTERN.fullmatch(key):
        raise KlipyError("To nie wygląda na klucz API (dozwolone litery, cyfry, - i _).")
    settings = load_settings(file)
    settings["key"] = key
    # KLIPY chce stalego identyfikatora uzytkownika. Losowy, nie mowi nic o Tobie.
    settings.setdefault("customer_id", uuid.uuid4().hex)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(settings), encoding="utf-8")
    return settings


def check_address(url):
    """Przepuszcza tylko https://*.klipy.com."""
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    if parts.scheme != "https" or not (host == "klipy.com" or host.endswith(".klipy.com")):
        raise KlipyError("Odpowiedź wskazuje adres spoza KLIPY, pomijam.")


class OnlyKlipyRedirects(urllib.request.HTTPRedirectHandler):
    """Przekierowanie tez musi prowadzic do KLIPY, inaczej urllib poszedlby za nim wszedzie."""

    def redirect_request(self, request, fp, code, message, headers, new_url):
        check_address(new_url)
        return super().redirect_request(request, fp, code, message, headers, new_url)


OPENER = urllib.request.build_opener(OnlyKlipyRedirects)


def http_get(url):
    """Pobiera z https://*.klipy.com. Inne adresy, takze po przekierowaniu, odrzuca."""
    check_address(url)
    request = urllib.request.Request(url, headers={"User-Agent": "RT82Software/1.0"})
    try:
        with OPENER.open(request, timeout=10) as response:
            data = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as error:
        if error.code == 429:
            raise KlipyError("Limit zapytań KLIPY wyczerpany (klucz testowy: 100 na godzinę).") from None
        raise KlipyError(f"KLIPY odrzuciło zapytanie (błąd {error.code}). Sprawdź klucz.") from None
    except (OSError, ValueError, http.client.HTTPException):
        raise KlipyError("Nie mogę połączyć się z KLIPY. Sprawdź internet.") from None
    if len(data) > MAX_BYTES:
        raise KlipyError("Ten plik jest za duży na podgląd.")
    return data


def _gif_url(files, *sizes):
    for size in sizes:
        url = ((files.get(size) or {}).get("gif") or {}).get("url")
        if url:
            return url
    return None


def search(settings, query, page=1, get=http_get):
    """Zwraca (wyniki w kolejnosci z KLIPY, czy jest nastepna strona)."""
    key = settings.get("key", "")
    if not KEY_PATTERN.fullmatch(key):
        raise KlipyError("Najpierw wpisz klucz API i kliknij „Zapisz klucz”.")
    params = urllib.parse.urlencode({
        "q": query, "page": page, "per_page": PER_PAGE, "customer_id": settings.get("customer_id", ""),
        "locale": "pl", "content_filter": "medium", "format_filter": "gif",
    })
    raw = get(f"{API}{key}/gifs/search?{params}")
    try:
        body = json.loads(raw)
        if not body.get("result"):
            raise KlipyError("KLIPY odrzuciło zapytanie. Sprawdź klucz.")
        results = []
        for item in body["data"]["data"]:
            if item.get("type") == "ad":  # reklam nie zamawiamy (brak parametrow ad-*)
                continue
            thumbnail = _gif_url(item["file"], "xs", "sm", "md", "hd")
            preview = _gif_url(item["file"], "md", "sm", "hd", "xs")
            if thumbnail and preview:
                results.append(Result(item.get("title") or "", thumbnail, preview))
        return results, bool(body["data"].get("has_next"))
    except (ValueError, KeyError, TypeError, AttributeError):
        raise KlipyError("KLIPY przysłało odpowiedź, której nie rozumiem.") from None
