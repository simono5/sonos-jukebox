"""
The fun extras: what's been played (for the party recap), live reactions, and votes to skip.
Nothing in here talks to Sonos or Spotify, so it can be tested on its own.
"""
import json
import os
import threading
import time
from collections import Counter, deque

REACTIONS = ["❤️", "🔥", "🎉", "😂", "🕺", "👏"]
NEW_PARTY_AFTER = 4 * 3600  # this long without music means the next song starts a new party
KEEP_PARTIES = 10


class History:
    """Every song that got a proper play, grouped into parties. Kept on disk."""

    def __init__(self, path):
        self.path, self.lock = path, threading.RLock()
        try:
            with open(path) as f:
                self.parties = [p for p in json.load(f) if p.get("songs")]
        except (OSError, ValueError, AttributeError, TypeError):
            self.parties = []

    def _save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.parties, f)
        os.replace(tmp, self.path)

    def add(self, song, now=None):
        now = now or time.time()
        with self.lock:
            if not self.parties or now - self.parties[-1]["songs"][-1]["t"] > NEW_PARTY_AFTER:
                self.parties.append({"songs": []})
                del self.parties[:-KEEP_PARTIES]
            self.parties[-1]["songs"].append(dict(song, t=int(now)))
            self._save()

    def update(self, uri, **details):
        """Add to what we know about the song that's playing."""
        with self.lock:
            if self.parties and self.parties[-1]["songs"][-1]["uri"] == uri:
                self.parties[-1]["songs"][-1].update(details)
                self._save()

    def current(self, now=None):
        """Songs from the party that's on now (or finished in the last few hours)."""
        with self.lock:
            if self.parties and (now or time.time()) - self.parties[-1]["songs"][-1]["t"] <= NEW_PARTY_AFTER:
                return list(self.parties[-1]["songs"])
            return []

    def forget(self):
        """Start with a clean slate. The old parties are kept in one spare file, in case that was a mistake."""
        with self.lock:
            if self.parties:
                self._save()
                os.replace(self.path, self.path + ".old")
            self.parties.clear()
            self._save()

    def loved(self, most=12):
        """The favourites from every party there's been, topped up with the latest songs played."""
        with self.lock:
            songs = [dict(s) for p in self.parties for s in p["songs"]]
        best = favourites(songs, most)
        have = {s["uri"] for s in best}
        for s in reversed(songs):
            if len(best) >= most:
                break
            if s["uri"] not in have:
                have.add(s["uri"])
                best.append(dict(s, reactions=s.get("reactions", 0), votes=s.get("votes", 0)))
        return best

    def recap(self, back=0):
        """Songs and highlights of a party. back=0 is the latest, 1 the one before..."""
        with self.lock:
            if not 0 <= back < len(self.parties):
                return None
            songs = [dict(s) for s in self.parties[-1 - back]["songs"]]
        requested = [s for s in songs if s.get("gid")]
        names = {s["gid"]: s["by"] for s in requested if s.get("by")}
        per_guest = Counter(s["gid"] for s in requested)
        dj = per_guest.most_common(1)
        artists = Counter((s.get("artists") or "").split(",")[0].strip() for s in songs)
        artist = next(((a, n) for a, n in artists.most_common(1) if a and n > 1), None)
        return {
            "songs": songs, "count": len(songs), "started": songs[0]["t"], "guests": len(per_guest),
            "minutes": round(sum(s.get("duration") or 0 for s in songs) / 60),
            "dj": (names.get(dj[0][0]) or "A mystery guest", dj[0][1]) if dj else None,
            "favourites": favourites(songs), "artist": artist, "reactions": sum(s.get("reactions", 0) for s in songs),
        }


def favourites(songs, most=5):
    """The songs the room liked best, by emoji and votes. A song played twice is counted once, with everything it got."""
    seen = {}
    for s in songs:
        f = seen.setdefault(s["uri"], dict(s, reactions=0, votes=0, emoji=Counter()))
        f["reactions"] += s.get("reactions", 0)
        f["votes"] += s.get("votes", 0)
        f["emoji"].update(s.get("emoji") or {})
    liked = [f for f in seen.values() if f["reactions"] or f["votes"]]
    liked.sort(key=lambda f: (-(f["reactions"] + 2 * f["votes"]), f["t"]))  # a vote takes more thought than an emoji
    for f in liked:
        f["emoji"] = f["emoji"].most_common(3)
    return liked[:most]


class Reactions:
    """Emoji sent from phones, waiting to float up the TV screen."""

    def __init__(self):
        self.lock, self.last_id = threading.Lock(), 0
        self.items, self.sent = deque(maxlen=80), {}

    def add(self, who, emoji, now=None):
        """False if they're sending too many (12 in 10 seconds)."""
        now = now or time.time()
        with self.lock:
            recent = [t for t in self.sent.get(who, []) if now - t < 10]
            if len(recent) >= 12:
                return False
            if len(self.sent) > 500:
                self.sent.clear()
            self.sent[who] = recent + [now]
            self.last_id += 1
            self.items.append({"id": self.last_id, "e": emoji, "t": now})
            return True

    def since(self, after, now=None):
        now = now or time.time()
        with self.lock:
            return self.last_id, [i["e"] for i in self.items if i["id"] > after and now - i["t"] < 15]


class Limiter:
    """Counts wrong PINs so nobody can sit and guess them."""

    def __init__(self, tries, seconds):
        self.tries, self.seconds, self.lock, self.fails = tries, seconds, threading.Lock(), {}

    def blocked(self, who):
        with self.lock:
            self.fails = {k: r for k, v in self.fails.items() if (r := [t for t in v if time.time() - t < self.seconds])}
            return len(self.fails.get(who, [])) >= self.tries

    def fail(self, who):
        with self.lock:
            self.fails.setdefault(who, []).append(time.time())

    def ok(self, who):
        with self.lock:
            self.fails.pop(who, None)
