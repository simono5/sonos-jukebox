"""Stand-ins for Sonos, Spotify and Claude, so the whole app can be tested without any of them."""
import json
import os
import sys
import tempfile
import time

import pytest

os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import threading  # noqa: E402

_start = threading.Thread.start
threading.Thread.start = lambda self: None if self.name in ("watchdog", "pending_worker", "autodj_worker") else _start(self)
import app as jukebox  # noqa: E402
import sonos_ctl as sonos  # noqa: E402


class Reply:
    def __init__(self, status=200, data=None, headers=None):
        self.status_code, self._data, self.headers = status, data if data is not None else {}, headers or {}
        self.text = json.dumps(self._data)

    def json(self):
        return self._data


class UPnPError(Exception):
    pass


class Item:
    def __init__(self, uri, title, artist):
        self.title, self.creator, self.album_art_uri = title, artist, ""
        self.resources = [type("R", (), {"uri": "x-sonos-spotify:" + uri.replace(":", "%3a")})]
        self.uri = uri


class Speaker:
    """Behaves like a Sonos room, including the awkward bits: TV sound refuses play modes, pause and skip."""
    ip_address, player_name, uid, is_visible = "10.0.0.5", "Lounge", "RINCON_X", True

    def __init__(self):
        self.source, self.items, self.mode, self.pos, self.state = "x-rincon-queue:X#0", [], "NORMAL", 0, "STOPPED"
        self.volume, self.elapsed, self.dead = 40, 0, False
        self.group = self.coordinator = self.avTransport = self
        self.members = [self]

    tv = property(lambda s: s.source.startswith("x-sonos-htastream"))
    queue_size = property(lambda s: len(s.items))

    def _alive(self):
        if self.dead:
            raise UPnPError("timed out")

    def _not_tv(self):
        if self.tv:
            raise UPnPError("UPnP Error 701")

    @property
    def play_mode(self):
        return self.mode

    @play_mode.setter
    def play_mode(self, v):
        if self.tv:
            raise UPnPError("UPnP Error 712")
        self.mode = v

    def GetMediaInfo(self, _):
        self._alive()
        return {"CurrentURI": self.source}

    def GetCurrentTransportActions(self, _):
        return {"Actions": "Play"}

    def SetAVTransportURI(self, args):
        self.source, self.state, self.pos = dict(args)["CurrentURI"], "STOPPED", 0

    def ReorderTracksInQueue(self, args):
        a = dict(args)
        item = self.items.pop(a["StartingIndex"] - 1)
        at = a["InsertBefore"] - 1
        self.items.insert(at if at < a["StartingIndex"] else at - 1, item)

    def clear_queue(self):
        self.items = []

    def get_queue(self, start=0, max_items=100):
        return self.items[start:start + max_items]

    def remove_from_queue(self, i):
        self.items.pop(i)

    def play_from_queue(self, i):
        if not self.items:
            raise UPnPError("UPnP Error 701")
        self.source, self.pos, self.state = "x-rincon-queue:X#0", i, "PLAYING"

    def play(self):
        self.state = "PLAYING"

    def pause(self):
        self._not_tv()
        self.state = "PAUSED_PLAYBACK"

    def next(self):
        self._not_tv()
        self.pos = (self.pos + 1) % len(self.items)

    def previous(self):
        self._not_tv()
        self.pos = max(0, self.pos - 1)

    def seek(self, _):
        self._not_tv()

    def get_current_track_info(self):
        self._alive()
        if self.tv or not self.items:
            return {"playlist_position": "0", "uri": self.source}
        it = self.items[self.pos]
        return {"title": it.title, "artist": it.creator, "playlist_position": str(self.pos + 1),
                "position": "0:00:30", "duration": "0:03:00", "uri": it.resources[0].uri}

    def get_current_transport_info(self):
        return {"current_transport_state": self.state}


SONGS = {f"spotify:track:t{i}": s for i, s in enumerate([
    ("Dancing Queen", "ABBA"), ("Africa", "TOTO"), ("Take On Me", "a-ha"), ("Titanium (feat. Sia)", "David Guetta, Sia"),
    ('Happy - From "Despicable Me 2"', "Pharrell Williams"), ("Valerie", "Mark Ronson, Amy Winehouse"),
    ("Livin' On A Prayer", "Bon Jovi"), ("Wonderwall - Remastered", "Oasis")])}
SONGS["spotify:track:cover"] = ("Happy", "Pharrell Williams, Some Wind Band")


def track(uri):
    name, artists = SONGS.get(uri, (uri, "Someone"))
    return {"uri": uri, "name": name, "artists": [{"id": a, "name": a} for a in artists.split(", ")],
            "album": {"name": "Hits", "images": [{"url": "https://i.scdn.co/image/x"}]}, "explicit": False}


class Spotify:
    def __init__(self):
        self.playlist, self.calls, self.blocked, self.fail, self.made = [], [], set(), None, []

    def request(self, method, url, headers=None, timeout=0, params=None, json=None):
        path = url.split("/v1")[1]
        self.calls.append((method, path))
        if self.fail:
            raise jukebox.requests.ConnectionError("down")
        if jukebox.area_of(path) in self.blocked:
            return Reply(429, {"error": {"message": "Too many requests"}}, {"Retry-After": "4000"})
        if path == "/search":
            q = params["q"].lower()
            words = q.replace('track:"', "").replace('artist:"', "").replace('"', "").split()
            hits = [u for u, (n, a) in SONGS.items() if all(w in f"{n} {a}".lower() for w in words)]
            who = next((a for _, a in SONGS.values() if "," not in a and a.lower() == " ".join(words).replace("artist:", "")), None)
            albums = [{"id": f"al{k}", "name": f"{who} {k}", "album_type": k, "artists": [{"id": who, "name": who}]}
                      for k in ("album", "single", "compilation")] if who else []
            return Reply(200, {"tracks": {"items": [track(u) for u in hits]}, "albums": {"items": albums},
                               "artists": {"items": [{"id": who, "name": who}] if who else []}})
        if path.startswith("/albums/") and path.endswith("/tracks"):
            return Reply(200, {"items": [track("spotify:track:b")], "next": None})
        if path.startswith("/albums/"):
            return Reply(200, {"id": "x", "name": "LP", "artists": [], "tracks": {"items": [track("spotify:track:a")], "next": "more"}})
        if path == "/me/playlists" and method == "POST":
            self.made.append([json["name"]])
            return Reply(201, {"id": "new", "name": json["name"]})
        if path == "/playlists/new/items":
            self.made[-1] += json["uris"]
            return Reply(201)
        if path.endswith("/items"):
            if method == "GET":
                return Reply(200, {"items": [{"track": track(u)} for u in self.playlist], "next": None})
            if method == "POST":
                self.playlist += json["uris"]
                return Reply(201)
            if method == "DELETE":
                self.playlist = [u for u in self.playlist if u != json["items"][0]["uri"]]
            if method == "PUT":
                self.playlist = []
            return Reply(200)
        return Reply(200, {"items": []})


class Claude:
    def __init__(self):
        self.asked, self.status, self.songs = [], 200, [("Dancing Queen", "ABBA"), ("Happy", "Pharrell Williams"), ("Not Real", "Nobody")]

    def post(self, url, json=None, headers=None, timeout=0):
        self.asked.append(json["messages"][0]["content"])
        if self.status != 200:
            return Reply(self.status, {"error": {"message": "no"}})
        text = {"songs": [{"title": t, "artist": a} for t, a in self.songs]}
        return Reply(200, {"stop_reason": "end_turn", "usage": {}, "content": [{"type": "text", "text": __import__("json").dumps(text)}]})


class World:
    pass


@pytest.fixture
def w(monkeypatch):
    j, x = jukebox, World()
    x.app, x.speaker, x.spotify, x.claude = j, Speaker(), Spotify(), Claude()
    j.CFG.clear()
    j.CFG.update(j.DEFAULTS, secret_key="k" * 32, refresh_token="r", access_token="a", expires_at=time.time() + 9e6,
                 playlist_id="p1", playlist_name="Jukebox", room_ip="10.0.0.5", room_name="Lounge",
                 rooms=[{"name": "Lounge", "ip": "10.0.0.5"}], theme="", admin_pin_hash=j.generate_password_hash("4321"))
    for d in (j.META, j.recent_adds, j.search_cache, j.get_cache, j.ask_cache, j.ask_times, j.PENDING, sonos._cache,
              j.admin_tries.fails, j.guest_tries.fails, j.HISTORY.parties, j.REACTIONS.sent):
        d.clear()
    j.BUSY.update({k: 0 for k in j.BUSY})
    j.PLAYLIST.update(id=None, t=0, tracks=None)
    j.ask_day.update(day="", count=0)
    j.LOCK.update(pos=1, size=0, elapsed=(0, 0), members=None, last_fix=0, event=None)
    j.SONG.update(uri=None, since=0, noted=False, votes=0, reactions=0, emoji={})
    j.SKIP.update(uri=None, gids=set())
    j.TRIAL.update(t=0)
    j.AUTODJ.update(mood=None, ideas=[], round=0, wait=0)

    class Links:
        def __init__(self, c):
            self.c = c

        def add_share_link_to_queue(self, link):
            uris = x.spotify.playlist if ":playlist:" in link else [link]
            if not uris:
                raise UPnPError("UPnP Error 800")
            for u in uris:
                self.c.items.append(Item(u, *SONGS.get(u, (u, "Someone"))))
            return len(self.c.items)

    monkeypatch.setattr(sonos, "_coord", lambda ip: x.speaker)
    monkeypatch.setattr(sonos, "ShareLinkPlugin", Links)
    monkeypatch.setattr(j.requests, "request", x.spotify.request)
    monkeypatch.setattr(j.ask_claude.requests, "post", x.claude.post)
    monkeypatch.setattr(j, "log_speaker", lambda ip: None)
    x.phone = lambda: j.app.test_client()
    x.host = j.app.test_client()
    with x.host.session_transaction() as s:
        s["admin"] = 1

    def add(client, uri):
        sonos.invalidate()
        n, a = SONGS.get(uri, (uri, "Someone"))
        return client.post("/api/add", json={"uri": uri, "name": n, "artists": a})
    x.add = add
    x.start = lambda *uris: (x.spotify.playlist.extend(uris), x.host.post("/admin/party/start"), sonos.invalidate())[1]
    x.fresh = sonos.invalidate
    x.titles = lambda: [i.title for i in x.speaker.items]
    return x
