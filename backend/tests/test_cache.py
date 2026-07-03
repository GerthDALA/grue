"""M0 — cache disque httpx : aller-retour, cache-only hors ligne, échec bruyant."""

from __future__ import annotations

import httpx
import pytest

from grue.cache import cached_get, get_cache_entry, put_cache_entry
from grue.errors import CacheMissOffline


def make_client(counter: dict) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        counter["calls"] += 1
        return httpx.Response(200, json={"ok": True, "q": dict(request.url.params)})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_round_trip_hits_network_once():
    counter = {"calls": 0}
    client = make_client(counter)
    url = "https://exemple.test/api"
    r1 = cached_get(url, {"a": "1"}, client=client)
    assert r1.status == 200 and not r1.from_cache
    r2 = cached_get(url, {"a": "1"}, client=client)
    assert r2.from_cache and r2.json() == r1.json()
    assert counter["calls"] == 1
    # Paramètres différents → nouvel appel réseau.
    cached_get(url, {"a": "2"}, client=client)
    assert counter["calls"] == 2


def test_key_normalization_is_order_insensitive():
    counter = {"calls": 0}
    client = make_client(counter)
    url = "https://exemple.test/api"
    cached_get(url, {"b": "2", "a": "1"}, client=client)
    r = cached_get(url, {"a": "1", "b": "2"}, client=client)
    assert r.from_cache
    assert counter["calls"] == 1


def test_offline_serves_cache_only(offline):
    url = "https://exemple.test/api"
    put_cache_entry(url, {"a": "1"}, 200, "application/json", b'{"ok": true}')
    r = cached_get(url, {"a": "1"})
    assert r.from_cache and r.json() == {"ok": True}


def test_offline_miss_fails_loudly(offline):
    with pytest.raises(CacheMissOffline) as exc:
        cached_get("https://exemple.test/api", {"jamais": "vu"}, describe="donnée de test")
    assert "hors ligne" in exc.value.error_fr
    assert "make preload" in exc.value.action_fr


def test_synthetic_flag_round_trips():
    url = "https://exemple.test/api"
    put_cache_entry(url, None, 200, "application/json", b"{}", synthetic=True)
    entry = get_cache_entry(url, None)
    assert entry is not None and entry.synthetic
