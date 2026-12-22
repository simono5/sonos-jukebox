"""
Talks to the Sonos speakers on the local network (needs the container to run
with host networking so speaker discovery works).
"""
import re
import socket
import threading
import time
import urllib.parse

import soco
from soco.plugins.sharelink import ShareLinkPlugin

from jukebox_log import log

soco.config.REQUEST_TIMEOUT = 6  # one sleeping speaker mustn't hold everyone up (SoCo waits 20 seconds)

_lock = threading.RLock()
busy_lock = threading.RLock()  # for jobs that read the queue and then change it
_cache = {}
TRACK_RE = re.compile(r"spotify:track:([A-Za-z0-9]+)")


def _cached(key, ttl, fn):
    now = time.time()
    hit = _cache.get(key)
    if hit and now - hit[0] < (ttl if not isinstance(hit[1], Exception) else 5):
        if isinstance(hit[1], Exception):
            raise hit[1]
        return hit[1]
    if len(_cache) > 60:
        _cache.clear()
    try:
        val = fn()
    except Exception as e:  # remember for a few seconds, so phones don't queue up behind a dead speaker
        _cache[key] = (time.time(), e)
        raise
    _cache[key] = (now, val)
    return val


def invalidate():
    _cache.clear()


def track_id_from_uri(uri):
    m = TRACK_RE.search(urllib.parse.unquote(uri or ""))
    return m.group(1) if m else None


def discover():
    zones = soco.discover(timeout=3) or []
    rooms = []
    for z in zones:
        try:
            rooms.append({"name": z.player_name, "ip": z.ip_address})
        except Exception as e:
            log.warning("skipped a speaker that didn't answer (%s): %s", z.ip_address, e)
    return sorted(rooms, key=lambda r: r["name"])


def server_ip(near_ip):
    """The address of this server as seen from the speaker's network."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect((near_ip, 1400))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return None


def _coord(ip):
    return soco.SoCo(ip).group.coordinator


def _secs(hms):
    try:
        h, m, s = (int(x) for x in (hms or "0:0:0").split(":"))
        return h * 3600 + m * 60 + s
    except ValueError:
        return 0


def _art(c, uri):
    if not uri:
        return ""
    return uri if uri.startswith("http") else f"http://{c.ip_address}:1400{uri}"


def now_playing(ip):
    def fetch():
        c = _coord(ip)
        info = c.get_current_track_info()
        state = c.get_current_transport_info().get("current_transport_state")
        return {
            "title": info.get("title") or "",
            "artist": info.get("artist") or "",
            "album": info.get("album") or "",
            "art": _art(c, info.get("album_art")),
            "position": _secs(info.get("position")),
            "duration": _secs(info.get("duration")),
            "queue_pos": int(info.get("playlist_position") or 0),  # 1-based
            "track_id": track_id_from_uri(info.get("uri")),
            "state": state,
            "playing": state == "PLAYING",
            "volume": c.group.volume,
            "room": c.player_name,
            "t": time.time(),
        }
    with _lock:
        return _cached(("now", ip), 2, fetch)


def queue(ip, around=None, ahead=150):
    """Queue items from the current song onwards (plus a few before)."""
    def fetch():
        c = _coord(ip)
        size = c.queue_size
        start = max(0, (around or 1) - 1 - 5)
        items = c.get_queue(start=start, max_items=min(ahead + 5, max(0, size - start))) if size else []
        out = []
        for i, it in enumerate(items):
            res = it.resources[0] if getattr(it, "resources", None) else None
            out.append({
                "index": start + i,  # 0-based
                "title": it.title,
                "artist": getattr(it, "creator", "") or "",
                "art": _art(c, getattr(it, "album_art_uri", "")),
                "track_id": track_id_from_uri(res.uri if res else ""),
                "duration": _secs(getattr(res, "duration", None)),
            })
        return {"size": size, "items": out}
    with _lock:
        return _cached(("queue", ip, around), 3, fetch)


def add(ip, track_uri):
    with _lock:
        pos = ShareLinkPlugin(_coord(ip)).add_share_link_to_queue(track_uri)
        invalidate()
        return pos  # 1-based position


def _find(c, track_id, after_index=0):
    size = c.queue_size
    start = 0
    while start < size:
        items = c.get_queue(start=start, max_items=100)
        for i, it in enumerate(items):
            idx = start + i
            res = it.resources[0].uri if getattr(it, "resources", None) else ""
            if idx >= after_index and track_id_from_uri(res) == track_id:
                return idx
        start += 100
    return None


def remove(ip, track_id, after_index=0):
    with _lock:
        c = _coord(ip)
        idx = _find(c, track_id, after_index)
        if idx is not None:
            c.remove_from_queue(idx)
        invalidate()
        return idx


def move(ip, from_index, before_index):
    """Move one queue item (0-based) so it sits before before_index (0-based)."""
    with _lock:
        c = _coord(ip)
        c.avTransport.ReorderTracksInQueue([
            ("InstanceID", 0), ("StartingIndex", from_index + 1), ("NumberOfTracks", 1),
            ("InsertBefore", before_index + 1), ("UpdateID", 0)])
        invalidate()


def start_party(ip, playlist_id, volume=None, empty=False, extra=()):
    """Clear the queue and play the playlist, then any `extra` songs that aren't saved to it yet.
    With nothing to play, the room just gets ready: the first song added starts the music."""
    with _lock:
        c = _coord(ip)
        if volume:
            c.group.volume = max(1, min(100, int(volume)))  # set before the music starts
        c.clear_queue()
        links = ShareLinkPlugin(c)
        if not empty:
            links.add_share_link_to_queue(f"spotify:playlist:{playlist_id}")
        for uri in extra:
            links.add_share_link_to_queue(uri)
        if empty and not extra:
            c.avTransport.SetAVTransportURI([
                ("InstanceID", 0), ("CurrentURI", f"x-rincon-queue:{c.uid}#0"), ("CurrentURIMetaData", "")])
            invalidate()
            return
        # Switch to the queue first: a speaker on TV sound refuses a play mode (UPnP error 712)
        c.play_from_queue(0)
        try:
            c.play_mode = "REPEAT_ALL"  # never go silent: start the queue again when it runs out
        except Exception as e:  # the music is playing; the watchdog sets this again within a few seconds
            log.warning("couldn't set repeat: %s", e)
        invalidate()


def clear(ip):
    """Empty the queue. The music stops, and the first song added starts it again. The TV's sound is left alone."""
    with _lock:
        c = _coord(ip)
        on_queue = c.avTransport.GetMediaInfo([("InstanceID", 0)])["CurrentURI"].startswith("x-rincon-queue:")
        c.clear_queue()
        if on_queue:
            c.avTransport.SetAVTransportURI([
                ("InstanceID", 0), ("CurrentURI", f"x-rincon-queue:{c.uid}#0"), ("CurrentURIMetaData", "")])
        invalidate()


def control(ip, action, value=None):
    with _lock:
        c = _coord(ip)
        if action == "play":
            c.play()
        elif action == "pause":
            c.pause()
        elif action == "next":
            c.next()
        elif action == "previous":
            c.previous()
        elif action == "volume":
            c.group.volume = max(0, min(100, int(value)))
        elif action == "seek":  # jump forwards/backwards by `value` seconds
            info = c.get_current_track_info()
            dur = _secs(info.get("duration")) or 10 ** 6
            pos = max(0, min(dur - 2, _secs(info.get("position")) + int(value)))
            c.seek(f"{pos // 3600}:{pos % 3600 // 60:02d}:{pos % 60:02d}")
        invalidate()


# ---------- party lock ----------
def media_uri(ip):
    """What the room is playing from. The party queue looks like x-rincon-queue:..."""
    def fetch():
        return _coord(ip).avTransport.GetMediaInfo([("InstanceID", 0)]).get("CurrentURI", "") or ""
    with _lock:
        return _cached(("uri", ip), 2, fetch)


def members(ip):
    return {m.ip_address for m in _coord(ip).group.members if m.is_visible}


def keep_repeating(ip):
    """Make sure the queue loops rather than stopping. Returns True if it had to change it."""
    with _lock:
        c = _coord(ip)
        if c.play_mode != "REPEAT_ALL":
            c.play_mode = "REPEAT_ALL"
            return True
    return False


def reclaim(ip, index, seconds=0):
    """Take the room back to the party queue at the given song (0-based),
    picking up `seconds` into it rather than from the start."""
    with _lock:
        c = _coord(ip)
        c.play_from_queue(max(0, index))
        if seconds > 3:
            try:
                c.seek(f"{seconds // 3600}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}")
            except Exception as e:
                log.warning("couldn't pick the song up where it left off: %s", e)
        invalidate()


def rejoin(ip, member_ip):
    with _lock:
        soco.SoCo(member_ip).join(_coord(ip))
        invalidate()


def lower_volume(ip, level):
    """Bring the room down to `level` if it's louder (never turns it up)."""
    with _lock:
        g = _coord(ip).group
        if g.volume > level:
            g.volume = level
            invalidate()


def cap_volume(ip, limit):
    with _lock:
        g = _coord(ip).group
        if g.volume > limit:
            g.volume = limit
            invalidate()
            return True
    return False


def describe(ip):
    """One line on what a speaker is doing right now, for the log."""
    c = _coord(ip)
    av, me = c.avTransport, [("InstanceID", 0)]
    uri = av.GetMediaInfo(me).get("CurrentURI", "") or ""
    source = ("TV" if uri.startswith("x-sonos-htastream:") else
              "party queue" if uri.startswith("x-rincon-queue:") else uri.split(":")[0] or "nothing")
    return (f"{c.player_name} ({c.ip_address}), source {source}, "
            f"{c.get_current_transport_info().get('current_transport_state')}, play mode {c.play_mode}, "
            f"{c.queue_size} queued, allows: {av.GetCurrentTransportActions(me).get('Actions', '')}")
