"""
Sonos Jukebox - a LAN-only party jukebox.

Guests search Spotify and add songs. Songs go onto one Spotify playlist and,
when a party is running, straight into the Sonos room's queue so they play.
Guests can vote songs up, remove their own, and see what's playing.

Only the owner logs in to Spotify (once, from the admin page). Settings and
the Spotify login are stored in /data/config.json.
"""
import base64
import datetime
import gzip
import hashlib
import hmac
import io
import json
import logging
import os
import platform
import re
import secrets
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
import socket

# ---------- quick, forgiving address lookups ----------
# Every Spotify call needs an internet address lookup. If the DNS server is
# slow or drops a reply, each one can stall for seconds. Remember answers for
# 5 minutes, refresh them in the background, and keep using the last good
# answer if a lookup fails.
_real_getaddrinfo = socket.getaddrinfo
_dns = {}
_dns_lock = threading.Lock()
DNS_TTL = 300


def _lookup(key):
    res = _real_getaddrinfo(*key)
    with _dns_lock:
        _dns[key] = (time.time(), res)
    return res


def _cached_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    key = (host, port, family, type, proto, flags)
    hit = _dns.get(key)
    if hit:
        if time.time() - hit[0] > DNS_TTL:
            with _dns_lock:  # mark as refreshing so only one thread does it
                _dns[key] = (time.time() - DNS_TTL + 30, hit[1])
            threading.Thread(target=lambda: _safe_lookup(key), daemon=True).start()
        return hit[1]
    return _lookup(key)


def _safe_lookup(key):
    try:
        _lookup(key)
    except OSError:
        pass  # keep the last good answer


socket.getaddrinfo = _cached_getaddrinfo

import qrcode
import qrcode.image.svg
import requests
from flask import (Flask, Response, g, jsonify, redirect, render_template, request,
                   session, url_for)
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

import ask_claude
import jukebox_log
import party
import sonos_ctl as sonos
from jukebox_log import clean, log

VERSION = "1.10.2"

DATA_DIR = os.environ.get("DATA_DIR", "/data")
PORT = int(os.environ.get("PORT", 8185))
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
ADDS_PATH = os.path.join(DATA_DIR, "adds.json")
ENV_ADMIN_PIN = os.environ.get("ADMIN_PIN", "")
REDIRECT_URI = os.environ.get("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")
SCOPES = "playlist-read-private playlist-modify-private playlist-modify-public"
API = "https://api.spotify.com/v1"
MARKET = os.environ.get("MARKET", "GB")
ID_RE = re.compile(r"^[A-Za-z0-9]{10,40}$")

app = Flask(__name__)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # nothing the pages send is anywhere near this big
app.permanent_session_lifetime = 60 * 60 * 24 * 90  # remember a guest's phone for 90 days
token_lock = threading.Lock()
meta_lock = threading.Lock()
pool = ThreadPoolExecutor(max_workers=8)

DEFAULTS = {
    "secret_key": None,
    "refresh_token": None,
    "access_token": None,
    "expires_at": 0,
    "spotify_user": None,
    "playlist_id": None,
    "playlist_name": None,
    "guest_pin": "",
    "max_per_hour": 10,
    "block_duplicates": True,
    "block_explicit": False,
    "oauth_state": None,
    "admin_pin_hash": None,
    "client_id": os.environ.get("SPOTIFY_CLIENT_ID", ""),
    "client_secret": os.environ.get("SPOTIFY_CLIENT_SECRET", ""),
    "rooms": [],
    "room_ip": None,
    "room_name": None,
    "party_on": False,
    "party_id": 0,  # changes with each brand new party, so open pages know to forget the last one
    "guest_url": "",
    "lock_on": True,
    "max_volume": 0,
    "start_volume": 20,
    "claude_key": "",
    "claude_per_day": 200,
    "theme": "auto",
    "theme_motion": True,
    "theme_message": "",
    "admin_ver": 1,  # goes up when the admin PIN changes, which logs other devices out
    "dedications": True,
    "comment_secs": 20,  # how long a comment bounces round the TV before it settles in the corner
    "skip_votes": 0,
    "autodj": False,
    "autodj_mood": "",
}


# ---------- storage ----------
save_lock = threading.Lock()


def save_json(path, data, private=False):
    """Write a file in one go, so a power cut can't leave half of it. Private files are for the owner's eyes only."""
    text = json.dumps(data, indent=1)
    with save_lock:
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        if private:
            os.chmod(tmp, 0o600)
        os.replace(tmp, path)


def load_config():
    os.makedirs(DATA_DIR, exist_ok=True)
    cfg = dict(DEFAULTS)
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH) as f:
                cfg.update(json.load(f))
        except ValueError as e:  # damaged: keep it for a look, and start from scratch rather than not at all
            os.replace(CONFIG_PATH, CONFIG_PATH + ".damaged")
            print(f"config.json was damaged ({e}). It's been kept as config.json.damaged.", flush=True)
    if not cfg["secret_key"]:
        cfg["secret_key"] = secrets.token_hex(32)
        save_json(CONFIG_PATH, cfg, private=True)
    return cfg


CFG = load_config()
app.secret_key = CFG["secret_key"]
jukebox_log.setup(app, DATA_DIR, lambda: [CFG.get(k) for k in (
    "secret_key", "refresh_token", "access_token", "client_id", "client_secret", "admin_pin_hash", "oauth_state",
    "claude_key")])


def save_config():
    save_json(CONFIG_PATH, dict(CFG), private=True)


def load_meta():
    try:
        with open(ADDS_PATH) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


# track uri -> {"gid", "by" (name), "t", "votes": [gids], "title", "artists", "image"}
META = load_meta()


def save_meta():  # call with meta_lock held
    if len(META) > 3000:  # years of parties: forget the oldest
        for uri in sorted(META, key=lambda u: META[u].get("t", 0))[:500]:
            del META[uri]
    save_json(ADDS_PATH, META)


HISTORY = party.History(os.path.join(DATA_DIR, "history.json"))
REACTIONS = party.Reactions()


recent_adds = {}  # phone_id -> [timestamps], for the hourly limit
add_lock = threading.Lock()
search_cache = {}  # query -> (time, result)


# ---------- guests ----------
def is_admin():
    return bool(session.get("admin")) and session["admin"] == CFG["admin_ver"]


def payload():
    """The JSON a page sent, or {} if it's missing or isn't what we expect."""
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def who():
    """Who a request came from, for the log."""
    name = clean(session.get("name"), 24)
    label = "admin" if is_admin() else "guest"
    return f"{label} {name} ({request.remote_addr})" if name else f"{label} ({request.remote_addr})"


@app.before_request
def note_start():
    g.t0 = time.time()


# ---------- quick to load ----------
ASSETS, SQUEEZED = {}, {}
SQUEEZE = ("text/", "application/json", "application/javascript", "application/manifest+json", "image/svg+xml")


@app.template_global()
def asset(name):
    """The address of a file in static/, with a mark that changes whenever the file does. Phones can then keep it for good."""
    path = os.path.join(app.static_folder, name)
    stamp = os.stat(path).st_mtime_ns
    if ASSETS.get(name, (0,))[0] != stamp:
        with open(path, "rb") as f:
            ASSETS[name] = (stamp, hashlib.sha256(f.read()).hexdigest()[:10])
    return f"/static/{name}?v={ASSETS[name][1]}"


def path_is_asset():
    return request.path.startswith("/static/") and "v" in request.args


def squeeze(resp):
    """Compress anything that's text. It's about a quarter of the size over the Wi-Fi."""
    if (resp.status_code != 200 or resp.headers.get("Content-Encoding") or not (resp.mimetype or "").startswith(SQUEEZE)
            or "gzip" not in request.headers.get("Accept-Encoding", "")):
        return
    resp.direct_passthrough = False
    data = resp.get_data()
    if len(data) < 700:
        return
    key = (request.path, request.args["v"]) if path_is_asset() else None
    small = SQUEEZED.get(key) if key else None
    if small is None:
        small = gzip.compress(data, 9 if key else 5)
        if key:
            if len(SQUEEZED) > 40:
                SQUEEZED.clear()
            SQUEEZED[key] = small
    etag = resp.get_etag()[0]
    resp.set_data(small)
    if etag:
        resp.set_etag(etag, weak=True)
    resp.headers["Content-Encoding"] = "gzip"
    resp.vary.add("Accept-Encoding")


@app.after_request
def log_response(resp):
    """Write down every error the app shows someone, and anything that was slow."""
    try:
        path, code = request.path, resp.status_code
        problem = g.get("problem")
        if not problem and code >= 400 and resp.is_json:
            problem = (resp.get_json(silent=True) or {}).get("error")
        # an open admin page asks "what's playing?" by itself: that isn't someone pressing a button
        body = request.get_json(silent=True) if path == "/admin/api/control" else None
        auto = isinstance(body, dict) and body.get("action") == "status"
        if auto and code == 403:
            pass  # a logged-out admin page left open somewhere
        elif problem or (code >= 400 and code != 404):
            # 4xx to a guest is the app saying no (limit reached, already queued); the rest are problems
            level = logging.INFO if 400 <= code < 500 and not path.startswith("/admin") else logging.WARNING
            log.log(level, "%s %s -> %s, told %s: %s", request.method, path, code, who(), problem or resp.status,
                    extra={"every": request.method == "POST" and not auto})  # button presses are all kept; page refreshes repeat
        took = time.time() - g.get("t0", time.time())
        if took > 5:
            log.info("slow: %s %s took %.1f seconds", request.method, path, took)
    except Exception:
        log.exception("couldn't log a response")
    if path_is_asset():
        resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif resp.mimetype == "text/html":
        resp.headers.setdefault("Cache-Control", "no-cache")
    squeeze(resp)
    resp.headers["X-Jukebox"] = VERSION  # open pages reload themselves when this changes (report.js)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    return resp


@app.errorhandler(Exception)
def crashed(e):
    if isinstance(e, HTTPException):
        return e
    if isinstance(e, SpotifyBusy):
        if "/api/" in request.path:
            return jsonify(error=busy_message(e.area)), 503
        return Response(busy_message(e.area), status=503, mimetype="text/plain")
    log.exception("%s %s crashed for %s: %s", request.method, request.path, who(), e)
    msg = "Something went wrong. The details are in the jukebox log."
    if isinstance(e, requests.RequestException):
        msg = "Couldn't reach Spotify. Try again in a moment."
    if "/api/" in request.path:
        return jsonify(error=msg), 500
    return Response(msg, status=500, mimetype="text/plain")


def oops(msg):
    """Back to the admin page with an error message, and a line in the log."""
    g.problem = msg
    return redirect(url_for("admin", msg=msg))


def log_speaker(ip):
    """Note what the speaker was doing when something failed (in the background, as it may not answer)."""
    def look():
        try:
            log.warning("speaker state after that error: %s", sonos.describe(ip))
        except Exception as e:
            log.warning("speaker %s didn't answer: %s", ip, e)
    threading.Thread(target=look, daemon=True).start()


def guest_id():
    """A random id kept in each guest's browser cookie, so we know whose songs are whose."""
    if "gid" not in session:
        session["gid"] = secrets.token_hex(8)
    session.permanent = True
    return session["gid"]


def phone_id():
    """Whose turn a limit counts against. Usually the phone's address on the Wi-Fi. Through a Cloudflare tunnel
    everybody shares one address, so there it's the phone's own cookie. PIN guesses always go by address."""
    ip = request.remote_addr
    return f"{ip} {guest_id()}" if "Cf-Ray" in request.headers else ip


def guest_name():
    return session.get("name") or ""


def pin_ok(given, expected):
    return hmac.compare_digest(str(given or "").encode(), str(expected or "").encode())


admin_tries = party.Limiter(8, 600)
guest_tries = party.Limiter(20, 600)


def _pin_mark():
    """Stands for the current guest PIN in a cookie, so changing the PIN shuts out old phones."""
    return hashlib.sha256(f"{CFG['secret_key']}:{CFG['guest_pin']}".encode()).hexdigest()[:20]


def guest_allowed():
    return not CFG["guest_pin"] or session.get("guest_ok") == _pin_mark() or is_admin()


def guest_api(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not guest_allowed():
            return jsonify(error="PIN required"), 403
        try:
            return f(*a, **kw)
        except NotConnected as e:
            return jsonify(error=str(e)), 503
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not is_admin():
            if request.path.startswith("/admin/api"):
                return jsonify(error="Log in again"), 403
            return redirect(url_for("admin_login"))
        return f(*a, **kw)
    return wrapper


# ---------- spotify ----------
class NotConnected(Exception):
    pass


class LoginExpired(NotConnected):
    """Spotify says the saved login is no good any more, so there's no point keeping it."""


def _basic_auth():
    raw = f"{CFG['client_id']}:{CFG['client_secret']}".encode()
    return "Basic " + base64.b64encode(raw).decode()


def _token_request(data):
    r = requests.post("https://accounts.spotify.com/api/token", data=data,
                      headers={"Authorization": _basic_auth()}, timeout=15)
    if r.status_code != 200:
        log.warning("Spotify login (%s) failed: %s %s", data.get("grant_type"), r.status_code, clean(r.text, 200))
        gone = r.status_code == 400 and "invalid_grant" in r.text
        raise (LoginExpired if gone else NotConnected)(f"Spotify login failed ({r.status_code}). The log has the details.")
    return r.json()


def access_token():
    with token_lock:
        if not CFG["refresh_token"]:
            raise NotConnected("Spotify is not connected yet.")
        if CFG["access_token"] and time.time() < CFG["expires_at"] - 60:
            return CFG["access_token"]
        try:
            tok = _token_request({"grant_type": "refresh_token",
                                  "refresh_token": CFG["refresh_token"]})
        except LoginExpired:
            CFG["refresh_token"] = None
            CFG["access_token"] = None
            save_config()
            raise NotConnected("Spotify login has expired. Reconnect it on the admin page.")
        except NotConnected:  # Spotify is having a moment: keep the login and try again next time
            raise NotConnected("Spotify isn't answering properly just now. Try again in a minute.")
        CFG["access_token"] = tok["access_token"]
        CFG["expires_at"] = time.time() + tok.get("expires_in", 3600)
        if tok.get("refresh_token"):
            CFG["refresh_token"] = tok["refresh_token"]
        save_config()
        return CFG["access_token"]


class SpotifyBusy(Exception):
    """Spotify has told us to stop asking for a while."""

    def __init__(self, area):
        super().__init__(area)
        self.area = area


# Spotify limits each kind of request separately: one can be blocked while the others work
BUSY = {"playlist": 0, "search": 0, "albums": 0, "artists": 0}


def area_of(path):
    kind = path.split("/")[1]
    return {"search": "search", "tracks": "search", "albums": "albums", "artists": "artists"}.get(kind, "playlist")


def spotify_busy(area):
    return time.time() < BUSY[area]


def busy_message(area):
    return "Spotify has asked the jukebox to slow down. " + \
        {"search": "Searching", "albums": "Opening albums", "artists": "Artist pages"}.get(area, "The playlist") + \
        " should work again after " + time.strftime("%H:%M", time.localtime(BUSY[area] + 60)) + "."


def _busy_response():
    r = requests.Response()
    r.status_code = 429
    return r


def _spotify(method, path, **kw):
    headers = {"Authorization": f"Bearer {access_token()}"}
    t0 = time.time()
    try:
        r = requests.request(method, API + path, headers=headers, timeout=15, **kw)
    except requests.RequestException as e:
        log.warning("Spotify %s %s: no answer after %.1f seconds: %s", method, path, time.time() - t0, type(e).__name__)
        raise
    if time.time() - t0 > 4:
        log.info("slow: Spotify %s %s took %.1f seconds", method, path, time.time() - t0)
    return r


def sp(method, path, **kw):
    if spotify_busy(area_of(path)):
        return _busy_response()  # asking again would be refused, and could make the wait longer
    r = _spotify(method, path, **kw)
    if r.status_code == 401:
        CFG["expires_at"] = 0
        r = _spotify(method, path, **kw)
    if r.status_code >= 400:
        try:
            why = r.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            why = r.text
        wait = r.headers.get("Retry-After")
        if r.status_code == 429:
            area = area_of(path)
            try:
                BUSY[area] = max(BUSY[area], time.time() + max(1, int(wait or 30)))
            except ValueError:
                BUSY[area] = max(BUSY[area], time.time() + 30)
        log.warning("Spotify %s %s: error %s %s%s", method, path, r.status_code, clean(why, 200),
                    f" (asked us to wait {wait} seconds)" if wait else "")
    return r


get_cache = {}  # (path, params) -> (time, answer)


def _get(path, **params):
    """Look something up in Spotify's catalogue. Answers are kept for hours, so popular searches cost nothing."""
    key = (path, tuple(sorted(params.items())))
    hit = get_cache.get(key)
    if hit and time.time() - hit[0] < 6 * 3600:
        return hit[1]
    r = sp("GET", path, params=params)
    if r.status_code == 429:
        raise SpotifyBusy(area_of(path))
    if r.status_code != 200:
        return {}
    data = r.json()
    if len(get_cache) > 2000:
        get_cache.clear()
    get_cache[key] = (time.time(), data)
    return data


def _search(q, types, offset=0):
    return _get("/search", q=q, type=types, limit=10, offset=offset, market=MARKET)


def _img(images):
    images = images or []
    return (images[1] if len(images) > 1 else images[0])["url"] if images else ""


def track_summary(t):
    return {
        "uri": t.get("uri"),
        "name": t.get("name"),
        "artists": ", ".join(a["name"] for a in t.get("artists", [])),
        "album": (t.get("album") or {}).get("name", ""),
        "image": _img((t.get("album") or {}).get("images")),
        "explicit": t.get("explicit", False),
    }


def album_summary(a):
    return {
        "id": a.get("id"), "name": a.get("name"),
        "year": (a.get("release_date") or "")[:4], "type": a.get("album_type", ""),
        "artists": ", ".join(x["name"] for x in a.get("artists", [])),
        "image": _img(a.get("images")),
    }


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def _plain(title):
    """A title without "feat. X", "2011 Remaster" and so on. Live versions and remixes stay different songs."""
    t = re.sub(r"[\(\[][^\)\]]*\b(feat|ft|with|remaster(ed)?)\b[^\)\]]*[\)\]]", "", title or "", flags=re.I)
    t = re.sub(r"[\(\[](from|single version|radio edit|original mix)\b[^\)\]]*[\)\]]", "", t, flags=re.I)
    t = re.sub(r"\s+-\s+[^-]*\bremaster(ed)?\b.*$", "", t, flags=re.I)
    t = re.sub(r"\s+-\s+(from\b|single version|radio edit|original mix).*$", "", t, flags=re.I)
    return re.sub(r"\W", "", t.lower())


def _same_artist(a, b):
    """True if the main artist of either one appears in the other ("Sia" and "Sia, Sean Paul")."""
    names = [[re.sub(r"\W", "", n) for n in re.split(r",|&|\bfeat\b|\bfeaturing\b", (x or "").lower())] for x in (a, b)]
    first = [n[0] for n in names]
    return bool(all(first) and (first[0] in names[1] or first[1] in names[0]))


def same_song(a, b):
    """a and b are (uri, title, artists). The same song can be on Spotify several times."""
    if a[0] and a[0] == b[0]:
        return True
    return bool(_plain(a[1])) and _plain(a[1]) == _plain(b[1]) and _same_artist(a[2], b[2])


def _dedupe(tracks, seen=None):
    seen = set() if seen is None else seen
    out = []
    for t in tracks:
        key = (_norm(t["name"]), _norm(t["artists"]))
        if t["uri"] and key not in seen:
            seen.add(key)
            out.append(t)
    return out


def _tracks_from(data):
    return [track_summary(t) for t in (data.get("tracks") or {}).get("items", []) if t]


# Every open page asks for the playlist every few seconds, so they all share one copy.
PLAYLIST = {"id": None, "t": 0, "tracks": None}
PLAYLIST_KEEP = 60  # seconds; changes made through the jukebox show straight away
playlist_lock = threading.Lock()


def playlist_changed():
    PLAYLIST["t"] = 0


def playlist_tracks():
    with playlist_lock:
        pid = CFG["playlist_id"]
        if PLAYLIST["id"] != pid:
            PLAYLIST.update(id=pid, t=0, tracks=None)
        if time.time() - PLAYLIST["t"] > PLAYLIST_KEEP:
            fresh = _fetch_playlist(pid)
            if fresh is not None:
                PLAYLIST["tracks"] = fresh
            if fresh is not None or not spotify_busy("playlist"):
                PLAYLIST["t"] = time.time()
        if PLAYLIST["tracks"] is None:
            if spotify_busy("playlist"):
                raise SpotifyBusy("playlist")
            return []
        return [dict(t) for t in PLAYLIST["tracks"]]


def _fetch_playlist(pid):
    """The whole playlist, or None if Spotify wouldn't say."""
    out, offset = [], 0
    while pid and offset < 500:
        r = sp("GET", f"/playlists/{pid}/items", params={"limit": 50, "offset": offset})
        if r.status_code != 200:
            return None
        data = r.json()
        for entry in data.get("items", []):
            t = entry.get("item") or entry.get("track")
            if t and t.get("uri"):
                out.append(track_summary(t))
        if not data.get("next"):
            break
        offset += 50
    return out


# ---------- songs still to be saved to the playlist ----------
# When Spotify won't take playlist changes, songs still play. They wait here, on disk, until it will.
PENDING_PATH = os.path.join(DATA_DIR, "pending.json")
pending_lock = threading.Lock()
try:
    with open(PENDING_PATH) as _f:
        PENDING = [p for p in json.load(_f) if p.get("uri") and p.get("playlist")]
except (OSError, ValueError, AttributeError, TypeError):
    PENDING = []  # [{"uri", "playlist"}], oldest first


def save_later(uri):
    with pending_lock:
        item = {"uri": uri, "playlist": CFG["playlist_id"]}
        if item not in PENDING:
            PENDING.append(item)
            save_json(PENDING_PATH, PENDING)


def forget_pending(uri=None):
    """Drop one song (or all of them) for the current playlist. True if there was anything to drop."""
    with pending_lock:
        keep = [p for p in PENDING if p["playlist"] != CFG["playlist_id"] or (uri and p["uri"] != uri)]
        changed = len(keep) != len(PENDING)
        if changed:
            PENDING[:] = keep
            save_json(PENDING_PATH, PENDING)
        return changed


def save_pending():
    """Save the waiting songs, one playlist at a time. Called every 30 seconds."""
    with pending_lock:  # held throughout, so a song can't be removed halfway through being saved
        if not PENDING or spotify_busy("playlist") or not CFG["refresh_token"]:
            return
        pid = PENDING[0]["playlist"]
        batch = [p for p in PENDING if p["playlist"] == pid][:50]
        there = _fetch_playlist(pid)
        if there is None and spotify_busy("playlist"):
            return
        have = {t["uri"] for t in there or []}
        uris = [p["uri"] for p in batch if p["uri"] not in have]
        if uris:
            r = sp("POST", f"/playlists/{pid}/items", json={"uris": uris})
            if r.status_code == 429 or r.status_code >= 500 or r.status_code == 401:
                return  # try again later
            if r.status_code not in (200, 201):
                log.warning("gave up saving %d waiting songs to the playlist (%s)", len(uris), r.status_code)
            else:
                log.info("saved %d waiting songs to the playlist", len(uris))
        PENDING[:] = [p for p in PENDING if p not in batch]
        save_json(PENDING_PATH, PENDING)
        playlist_changed()


def pending_worker():
    while True:
        time.sleep(30)
        try:
            save_pending()
        except Exception as e:
            log.warning("saving waiting songs: %s", e)




def is_explicit(uri, claimed):
    """Check with Spotify when we can; fall back to what the page told us."""
    tid = uri.split(":")[-1]
    try:
        data = _get("/tracks", ids=tid, market=MARKET)
    except SpotifyBusy:
        data = {}
    tracks = data.get("tracks") or []
    if tracks and tracks[0]:
        return bool(tracks[0].get("explicit"))
    return bool(claimed)


# ---------- party (Sonos) helpers ----------
def party_on():
    return bool(CFG["party_on"] and CFG["room_ip"])


def _entry(uri):
    return META.get(uri) or {}


def decorate(item, me):
    """Add who-added-it and vote info to a queue or playlist item."""
    uri = item.get("uri") or (f"spotify:track:{item['track_id']}" if item.get("track_id") else None)
    m = _entry(uri) if uri else {}
    votes = m.get("votes", [])
    item.update(uri=uri, by=m.get("by") or "", mine=bool(m.get("gid")) and m.get("gid") == me,
                votes=len(votes), voted=me in votes, msg=(m.get("msg") or "") if CFG["dedications"] else "",
                msg_by=(m.get("msg_by") or "") if CFG["dedications"] else "")
    return item


TYPICAL_SONG = 215  # seconds, for the odd song that doesn't say how long it is


def party_state(me, upcoming_limit=100):
    ip = CFG["room_ip"]
    np = sonos.now_playing(ip)
    on_queue = sonos.media_uri(ip).startswith("x-rincon-queue:")
    if not on_queue:  # TV or something else is on: show the party as paused where it got to
        np = dict(np, playing=False, state="OTHER", queue_pos=LOCK["pos"], position=LOCK.get("elapsed", (0, 0))[0])
    q = sonos.queue(ip, around=np["queue_pos"])
    cur = np["queue_pos"] - 1
    if np["state"] == "STOPPED":  # the music ran out: everything after the last song played is still to come
        cur = LOCK["pos"] - 1
    if not on_queue:
        song = next((i for i in q["items"] if i["index"] == cur), None)
        if song:
            np.update(title=song["title"], artist=song["artist"], art=song["art"], track_id=song["track_id"])
    upcoming = [decorate(dict(i), me) for i in q["items"] if i["index"] > cur][:upcoming_limit]
    now = decorate(dict(np), me)
    now["emoji"] = dict(SONG["emoji"]) if now.get("uri") and now["uri"] == SONG["uri"] else {}
    wait = max(0, np["duration"] - np["position"]) if np["playing"] else None  # seconds until each song comes on
    now["art"] = now["image"] = art_link(np["art"])
    for i in upcoming:
        i["art"] = i["image"] = art_link(i["art"])
        i["name"] = i["title"]
        i["artists"] = i["artist"]
        i["wait"] = wait
        if wait is not None:
            wait += i.get("duration") or TYPICAL_SONG
    return {"party": True, "now": now, "upcoming": upcoming,
            "upcoming_total": max(0, q["size"] - np["queue_pos"]), "room": np["room"],
            "alert": recent_alert(), "skip": skip_state(now.get("uri"), me)}


# ---------- party lock ----------
LOCK = {"pos": 1, "size": 0, "loop_t": 0, "members": None, "last_fix": 0, "count": 0, "event": None}


def _lock_event(msg):
    LOCK["count"] += 1
    LOCK["last_fix"] = time.time()
    LOCK["event"] = {"t": time.time(), "msg": msg}
    log.warning("party lock: %s", msg)


def watchdog():
    """While a party is on, keep the room on the party queue and the group together."""
    while True:
        time.sleep(3)
        try:
            if not party_on():
                LOCK["members"] = None
                continue
            ip, now = CFG["room_ip"], time.time()
            np = sonos.now_playing(ip)
            uri = sonos.media_uri(ip)
            # remember where the party is up to (Sonos forgets once the queue runs out)
            if uri.startswith("x-rincon-queue:") and np["queue_pos"] and \
                    np["state"] in ("PLAYING", "PAUSED_PLAYBACK", "TRANSITIONING"):
                prev = LOCK["pos"]
                if np["queue_pos"] == 1 and prev > 1 and prev >= LOCK.get("size", 0):
                    LOCK["loop_t"] = now  # ran out and started again from the top
                LOCK["pos"] = np["queue_pos"]
                LOCK["elapsed"] = (np["position"], now)
                LOCK["size"] = sonos.queue(ip, around=np["queue_pos"])["size"]
                sonos.keep_repeating(ip)
                track_song(np)
                if CFG["max_volume"]:
                    sonos.cap_volume(ip, int(CFG["max_volume"]))
            if not CFG["lock_on"]:
                LOCK["members"] = None
                continue
            if uri.startswith("x-sonos-htastream:"):
                continue  # the TV is on: that's the household, not a guest, so leave it alone
            if not uri.startswith("x-rincon-queue:"):
                # only step in when someone is actively playing something else,
                # never start music on a speaker that's paused or stopped
                if now - LOCK["last_fix"] > 5 and sonos.now_playing(ip)["playing"]:
                    secs, _ = LOCK.get("elapsed", (0, 0))
                    sonos.reclaim(ip, LOCK["pos"] - 1, int(secs))
                    _lock_event("Nice try! 😄 The jukebox is in charge tonight.")
                continue
            mem = sonos.members(ip)
            if LOCK["members"] is None:
                LOCK["members"] = set(mem)
            else:
                missing = LOCK["members"] - mem
                if missing and now - LOCK["last_fix"] > 5:
                    for m in missing:
                        sonos.rejoin(ip, m)
                    _lock_event("Nice try! 😄 That speaker is back in the party.")
                LOCK["members"] |= mem  # speakers you add to the group stay in it
        except Exception as e:
            log.warning("party lock: %s", e)




def recent_alert():
    e = LOCK["event"]
    return e if e and time.time() - e["t"] < 20 else None


# ---------- what's been played, reactions and skipping ----------
SONG = {"uri": None, "since": 0, "noted": False, "votes": 0, "reactions": 0, "emoji": {}}
SKIP = {"uri": None, "gids": set()}
PLAYED_AFTER = 20  # seconds: anything skipped sooner doesn't count as played


def note_reactions():
    if SONG["noted"] and SONG["reactions"]:
        HISTORY.update(SONG["uri"], reactions=SONG["reactions"], emoji=dict(SONG["emoji"]))


def track_song(np, now=None):
    """Called every few seconds with what's playing: notes songs for the party recap."""
    now = now or time.time()
    uri = f"spotify:track:{np['track_id']}" if np.get("track_id") else None
    if uri != SONG["uri"]:
        note_reactions()  # the final score for the one that's just finished
        with meta_lock:
            m = META.get(uri) or {}
            votes = len(m.get("votes") or [])
            if votes:  # it's had its turn, so the votes have done their job
                m["votes"] = []
            old = META.get(SONG["uri"]) if SONG["noted"] else None
            if old and old.get("msg"):  # it's been seen, so it doesn't come back if the song's played again
                old["msg"] = old["msg_by"] = ""
            if votes or old:
                save_meta()
        SONG.update(uri=uri, since=now, noted=False, votes=votes, reactions=0, emoji={})
    if uri and np["playing"] and not SONG["noted"] and now - SONG["since"] >= PLAYED_AFTER:
        m = _entry(uri)
        HISTORY.add({"uri": uri, "title": np["title"], "artists": np["artist"],
                     "image": m.get("image") or art_link(np["art"]),
                     "by": m.get("by", ""), "gid": m.get("gid"), "duration": np["duration"],
                     "votes": SONG["votes"], "reactions": SONG["reactions"], "emoji": dict(SONG["emoji"]),
                     "msg": m.get("msg", ""), "msg_by": m.get("msg_by", "")}, now)
        SONG["noted"] = True


def skip_state(uri, me):
    need = int(CFG["skip_votes"] or 0)
    if not need or not uri:
        return None
    gids = SKIP["gids"] if SKIP["uri"] == uri else set()
    return {"need": need, "have": len(gids), "mine": me in gids}


@app.post("/api/skip")
@guest_api
def api_skip():
    """A guest has had enough of this song. When enough of them agree, it's skipped."""
    need = int(CFG["skip_votes"] or 0)
    if not (need and party_on()):
        return jsonify(error="Skipping isn't switched on."), 409
    me, uri = guest_id(), payload().get("uri")
    with sonos.busy_lock:
        try:
            np = sonos.now_playing(CFG["room_ip"])
            current = f"spotify:track:{np['track_id']}" if np.get("track_id") else None
            if not current or current != uri:
                return jsonify(error="That song has already finished."), 409
            if SKIP["uri"] != current:
                SKIP.update(uri=current, gids=set())
            SKIP["gids"] ^= {me}
            if len(SKIP["gids"]) >= need:
                SKIP.update(uri=None, gids=set())
                sonos.control(CFG["room_ip"], "next")
                log.info("skipped %s: %d guests voted to", np["title"], need)
                return jsonify(ok=True, skipped=True)
        except Exception as e:
            log.warning("skip vote: %s", e)
            return jsonify(error="The speaker didn't answer. Try again."), 502
    return jsonify(ok=True, skipped=False, skip=skip_state(current, me))


@app.post("/api/react")
@guest_api
def api_react():
    """An emoji that floats up the TV screen."""
    emoji = payload().get("e")
    if emoji not in party.REACTIONS or not party_on():
        return jsonify(error="The party hasn't started yet."), 409
    if not REACTIONS.add(guest_id(), emoji):
        return jsonify(error="Steady on! 😅"), 429
    if SONG["uri"]:
        SONG["reactions"] += 1
        SONG["emoji"][emoji] = SONG["emoji"].get(emoji, 0) + 1
        if SONG["reactions"] % 5 == 1:  # no need to write to disk for every tap
            note_reactions()
    return jsonify(ok=True)


@app.get("/api/pulse")
def api_pulse():
    """What the TV asks every second or so. Never touches the speaker or Spotify."""
    try:
        after = int(request.args.get("after", -1))
    except ValueError:
        after = -1
    last, items = REACTIONS.since(after)
    trial = TRIAL if time.time() - TRIAL["t"] < 6 else None
    return jsonify(id=last, items=items if after >= 0 and after <= last else [], trial=trial)


TRIAL = {"t": 0, "msg": "", "by": ""}


@app.post("/admin/api/try-message")
@admin_required
def try_message():
    """Show a pretend message on the TV, so the host can see what guests will get."""
    TRIAL.update(t=time.time(), msg="This is what a comment looks like! 🎉", by=guest_name() or "your host")
    return jsonify(ok=True)


@app.post("/api/dedicate")
@guest_api
def api_dedicate():
    """A message to go with a song you added (or any song, for the host). It bounces round the TV when it plays."""
    if not CFG["dedications"]:
        return jsonify(error="Comments are switched off."), 409
    body = payload()
    uri, msg = str(body.get("uri") or ""), clean(body.get("msg"), 80)
    me, host = guest_id(), is_admin()
    if not re.match(r"^spotify:track:[A-Za-z0-9]{1,40}$", uri):
        return jsonify(error="That isn't a song."), 400
    if isinstance(body.get("from"), str):
        set_name(body["from"])
    with meta_lock:
        m = META.get(uri)
        if not host and (not m or m.get("gid") != me):
            return jsonify(error="You can only do that for songs you added."), 403
        if not m:  # the host, on a song that came from the playlist
            m = META[uri] = {"gid": None, "by": "", "t": int(time.time()), "votes": [],
                             "title": clean(body.get("name"), 200), "artists": clean(body.get("artists"), 200), "image": ""}
        m["msg"], m["msg_by"] = msg, guest_name() if msg else ""
        save_meta()
    playing = SONG["uri"] == uri
    if playing and SONG["noted"]:
        HISTORY.update(uri, msg=msg, msg_by=m["msg_by"])
    log.info("%s %s the comment on %s%s", who(), "set" if msg else "removed", m.get("title") or uri, f": {msg}" if msg else "")
    return jsonify(ok=True, msg=msg, name=guest_name(), playing=playing)


@app.get("/recap")
def recap():
    """The recap is a tab on the jukebox. This keeps the short address working."""
    return redirect(url_for("index", view="recap"))


@app.get("/api/recap")
@guest_api
def api_recap():
    try:
        back = max(0, int(request.args.get("back", 0)))
    except ValueError:
        back = 0
    note_reactions()
    data = HISTORY.recap(back)
    if not data:
        return jsonify(empty=True)

    def show(x):
        return {"uri": x["uri"], "name": x["title"], "artists": x["artists"], "image": x.get("image", ""), "by": x.get("by", ""),
                "votes": x.get("votes", 0), "reactions": x.get("reactions", 0), "emoji": x.get("emoji") or [],
                "msg": x.get("msg", ""), "msg_by": x.get("msg_by", ""), "at": time.strftime("%H:%M", time.localtime(x["t"]))}
    day = time.strftime("%A %d %B", time.localtime(data["started"])).replace(" 0", " ")
    return jsonify(dict(data, songs=[show(x) for x in reversed(data["songs"])], favourites=[show(x) for x in data["favourites"]],
                        day="Tonight" if back == 0 and HISTORY.current() else day, back=back, older=back + 1 < len(HISTORY.parties)))


@app.get("/api/loved")
@guest_api
def api_loved():
    """Songs to offer before anyone's searched: what went down best at every party so far, then what else has been played."""
    songs = HISTORY.loved()
    return jsonify(songs=[{"uri": s["uri"], "name": s["title"], "artists": s["artists"], "image": s.get("image", "")} for s in songs],
                   loved=any(s["reactions"] or s["votes"] for s in songs))


@app.post("/admin/api/recap/save")
@admin_required
def recap_save():
    """Turn a party into a Spotify playlist of its own."""
    try:
        data = HISTORY.recap(max(0, int(payload().get("back") or 0)))
    except (ValueError, TypeError):
        data = None
    if not data:
        return jsonify(error="There's nothing to save yet."), 404
    name = time.strftime("Party, %d %B %Y", time.localtime(data["started"])).replace(", 0", ", ")
    uris = list(dict.fromkeys(x["uri"] for x in data["songs"]))
    p = sp("POST", "/me/playlists", json={"name": name, "public": False, "description": "Everything we played, from the Sonos Jukebox"})
    ok = p.status_code in (200, 201)
    for i in range(0, len(uris) if ok else 0, 50):
        ok = ok and sp("POST", f"/playlists/{p.json()['id']}/items", json={"uris": uris[i:i + 50]}).status_code in (200, 201)
    if not ok:
        return jsonify(error=busy_message("playlist") if spotify_busy("playlist") else "Spotify wouldn't save it. The log has the details."), 502
    log.info("party saved as the playlist %s", name)
    return jsonify(ok=True, name=name)


# ---------- auto DJ ----------
AUTODJ = {"mood": None, "ideas": [], "round": 0, "wait": 0}


def autodj():
    """When the last song is on, add one that suits the host's mood, so the party never repeats itself.
    Claude only gets the mood the host typed. What's been played is checked here, not sent."""
    if not (party_on() and CFG["autodj"] and CFG["claude_key"]) or time.time() < AUTODJ["wait"]:
        return
    ip = CFG["room_ip"]
    np = sonos.now_playing(ip)
    if not np["playing"] or not np["queue_pos"] or not sonos.media_uri(ip).startswith("x-rincon-queue:"):
        return
    q = sonos.queue(ip, around=np["queue_pos"])
    if q["size"] - np["queue_pos"] > 0:
        return
    mood = CFG["autodj_mood"] or "Party songs everyone knows and can sing along to"
    if AUTODJ["mood"] != mood:
        AUTODJ.update(mood=mood, ideas=[], round=0)
    played = [(x["uri"], x["title"], x["artists"]) for x in HISTORY.current()] + \
             [(None, i["title"], i["artist"]) for i in q["items"]] + [(None, np["title"], np["artist"])]
    if not AUTODJ["ideas"]:
        if spotify_busy("search") or not count_ask():
            AUTODJ["wait"] = time.time() + 300
            return
        more = f" Suggest different songs from the most obvious ones (this is list {AUTODJ['round'] + 1})." if AUTODJ["round"] else ""
        try:
            ideas, used = ask_claude.suggest(CFG["claude_key"], mood + more, CFG["block_explicit"])
        except ask_claude.AskError as e:
            log.warning("auto DJ: %s", clean(e.detail))
            AUTODJ["wait"] = time.time() + 300
            return
        AUTODJ["round"] += 1
        AUTODJ["ideas"] = [t for t in pool.map(_find_song, ideas) if t and not (CFG["block_explicit"] and t["explicit"])]
        log.info("auto DJ picked %d songs for \"%s\" (%s)", len(AUTODJ["ideas"]), clean(mood, 60), used)
        if not AUTODJ["ideas"]:
            AUTODJ["wait"] = time.time() + 300
    while AUTODJ["ideas"]:
        t = AUTODJ["ideas"].pop(0)
        if any(same_song((t["uri"], t["name"], t["artists"]), x) for x in played):
            continue
        with meta_lock:
            META[t["uri"]] = {"gid": None, "by": "Auto DJ", "t": int(time.time()), "votes": [],
                              "title": t["name"], "artists": t["artists"], "image": t["image"]}
            save_meta()
        sonos.add(ip, t["uri"])
        log.info("auto DJ added %s - %s", t["artists"], t["name"])
        return


def autodj_worker():
    while True:
        time.sleep(10)
        try:
            autodj()
        except Exception as e:
            log.warning("auto DJ: %s", e)
            AUTODJ["wait"] = time.time() + 120


# ---------- seasonal looks (the art is in static/themes.js) ----------
THEMES = [("newyear", "New Year"), ("valentines", "Valentine's Day"), ("pancake", "Pancake Day"),
          ("stpatricks", "St Patrick's Day"), ("easter", "Easter"), ("summer", "Bank holiday"),
          ("halloween", "Halloween"), ("bonfire", "Bonfire Night"), ("christmas", "Christmas"),
          ("birthday", "Birthday")]


def easter(year):
    """Easter Sunday (the anonymous Gregorian algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    return datetime.date(year, (h + k - 7 * m + 114) // 31, (h + k - 7 * m + 114) % 31 + 1)


def season(day):
    """Which look suits a date in the UK, or "" for an ordinary day."""
    md, sunday, days = (day.month, day.day), easter(day.year), datetime.timedelta
    if md >= (12, 30) or md <= (1, 2):
        return "newyear"
    if day.month == 12:
        return "christmas"
    if (2, 10) <= md <= (2, 14):
        return "valentines"
    if 0 <= (sunday - days(47) - day).days <= 1:  # Shrove Tuesday and the day before
        return "pancake"
    if (3, 16) <= md <= (3, 17):
        return "stpatricks"
    if -9 <= (day - sunday).days <= 1:
        return "easter"
    # the weekends of the May and late August bank holidays (the Monday, and the two days before)
    monday = day + days((7 - day.weekday()) % 7)
    if day.weekday() in (5, 6, 0) and (
            (monday.month == 5 and (monday.day <= 7 or monday.day >= 25)) or (monday.month == 8 and monday.day >= 25)):
        return "summer"
    if (10, 24) <= md <= (10, 31):
        return "halloween"
    if (11, 1) <= md <= (11, 7):
        return "bonfire"
    return ""


def theme_now():
    name = CFG["theme"]
    if name == "auto":
        name = season(datetime.date.today())
    return {"name": name, "motion": bool(CFG["theme_motion"]), "message": CFG["theme_message"] if name else ""}


# ---------- guest pages ----------
def start_volume():
    """Volume to start the music at (0 = leave it as it is), never above the cap."""
    v = int(CFG.get("start_volume") or 0)
    cap = int(CFG.get("max_volume") or 0)
    return min(v, cap) if v and cap else v


def guest_link():
    if CFG["guest_url"]:
        return CFG["guest_url"]
    ip = sonos.server_ip(CFG["room_ip"] or "192.168.1.1")
    return f"http://{ip}:{PORT}/" if ip else request.host_url


GUIDE = ("add", "comment", "bump", "react", "recap")  # the pictures in the guide, in static/guide


@app.route("/")
def index():
    guest_id()
    return render_template("guest.html", needs_pin=not guest_allowed(), pin=request.args.get("pin"),
                           reactions=party.REACTIONS, dedications=CFG["dedications"],
                           playlist_name=CFG["playlist_name"], name=guest_name(), skip_votes=int(CFG["skip_votes"] or 0),
                           ready=bool(CFG["refresh_token"] and CFG["playlist_id"]),
                           block_explicit=CFG["block_explicit"], block_duplicates=CFG["block_duplicates"],
                           claude=bool(CFG["claude_key"]), theme=theme_now(), guide_pics={k: asset(f"guide/{k}.webp") for k in GUIDE}, is_admin=bool(is_admin()))


@app.route("/tv")
def tv():  # admin only: open it on the TV once, log in, and it stays logged in
    if not is_admin():
        session["after_login"] = "/tv"
        return redirect(url_for("admin_login"))
    log.info("TV screen opened by %s", who())
    return render_template("tv.html", link=guest_link(), theme=theme_now(), playlist_name=CFG["playlist_name"])


# ---------- album art ----------
# Sonos serves artwork from the speaker itself (port 1400). Devices on another
# network (a TV on an IoT VLAN, say) often can't reach the speakers, so the
# jukebox fetches the picture and passes it on.
ART_CACHE = {}
ART_LOCK = threading.Lock()


def _art_allowed(url):
    try:
        u = urllib.parse.urlparse(url)
    except ValueError:
        return False
    if u.scheme == "https" and (u.hostname or "").endswith(".scdn.co"):
        return True  # Spotify's image servers
    speakers = {r.get("ip") for r in CFG.get("rooms") or []} | {CFG.get("room_ip")}
    try:
        port = u.port
    except ValueError:
        return False
    return u.scheme == "http" and port == 1400 and u.hostname in speakers and u.path == "/getaa"


def art_link(url):
    if url and url.startswith("http://") and _art_allowed(url):
        return "/art?u=" + urllib.parse.quote(url, safe="")
    return url or ""


def _np_view(ip):
    np = dict(sonos.now_playing(ip))
    np["art"] = art_link(np["art"])
    return np


@app.get("/art")
def art():
    url = request.args.get("u", "")
    if not _art_allowed(url):
        return "", 404
    hit = ART_CACHE.get(url)
    if not hit:
        try:
            r = requests.get(url, timeout=5)
        except requests.RequestException:
            return "", 502
        if r.status_code != 200 or not r.headers.get("Content-Type", "").startswith("image/"):
            return "", 404
        hit = (r.content, r.headers["Content-Type"])
        with ART_LOCK:
            if len(ART_CACHE) > 300:
                ART_CACHE.clear()
            ART_CACHE[url] = hit
    return Response(hit[0], mimetype=hit[1], headers={"Cache-Control": "public, max-age=86400"})


@app.get("/qr.svg")
def qr_svg():
    img = qrcode.make(guest_link(), image_factory=qrcode.image.svg.SvgPathImage, border=1, box_size=12)
    buf = io.BytesIO()
    img.save(buf)
    return Response(buf.getvalue(), mimetype="image/svg+xml",
                    headers={"Cache-Control": "no-cache"})


@app.get("/manifest.webmanifest")
def manifest():
    return jsonify(name="Jukebox", short_name="Jukebox", start_url="/", scope="/", display="standalone",
                   background_color="#0d0f14", theme_color="#0d0f14",
                   icons=[{"src": "/static/icon-180.png", "sizes": "180x180", "type": "image/png"},
                          {"src": "/static/icon.svg", "sizes": "any", "type": "image/svg+xml"}])


@app.post("/guest-pin")
def guest_pin():
    ip = request.remote_addr
    if guest_tries.blocked(ip):
        return redirect(url_for("index", pin="wait"))
    if not pin_ok((request.form.get("pin") or "").strip(), CFG["guest_pin"]):
        guest_tries.fail(ip)
        return redirect(url_for("index", pin="wrong"))
    guest_tries.ok(ip)
    session["guest_ok"] = _pin_mark()
    session.permanent = True
    return redirect(url_for("index"))


def set_name(name):
    name, me = clean(name, 24), guest_id()
    if name != guest_name():
        session["name"] = name
        with meta_lock:  # rename the guest's earlier songs and messages too
            for m in META.values():
                if m.get("gid") == me:
                    m["by"] = name
                    if m.get("msg"):
                        m["msg_by"] = name
            save_meta()
    return name


@app.post("/api/name")
@guest_api
def api_name():
    return jsonify(ok=True, name=set_name(payload().get("name")))


@app.get("/api/queue")
def api_queue():  # read-only, so the TV screen works even with a guest PIN
    me = guest_id()
    if party_on():
        try:
            return jsonify(dict(party_state(me), theme=theme_now(), comment_secs=CFG["comment_secs"], party_id=CFG["party_id"]))
        except Exception as e:  # speaker asleep / unreachable: the pages keep showing what they had
            log.warning("sonos: %s", e)
            return jsonify(error=f"Can't reach the {CFG['room_name']} speaker just now.", speaker=True), 503
    try:
        tracks = [decorate(t, me) for t in playlist_tracks()]
    except NotConnected as e:
        return jsonify(error=str(e)), 503
    except SpotifyBusy:
        return jsonify(error=busy_message("playlist")), 503
    return jsonify(party=False, tracks=tracks, playlist_name=CFG["playlist_name"], theme=theme_now(), party_id=CFG["party_id"])


def known_songs(q):
    """Songs from past parties that match, for when Spotify won't let us search."""
    words, out = q.lower().split(), []
    with meta_lock:
        for uri, m in META.items():
            if m.get("title") and all(x in f"{m['title']} {m.get('artists', '')}".lower() for x in words):
                out.append({"uri": uri, "name": m["title"], "artists": m.get("artists", ""), "album": "",
                            "image": m.get("image", ""), "explicit": False})
    return out[:30] if not CFG["block_explicit"] else []  # can't check them just now


@app.get("/api/search")
@guest_api
def api_search():
    q = (request.args.get("q") or "").strip()[:100]
    if not q:
        return jsonify(artist=None, popular=[], albums=[], compilations=[], singles=[], songs=[])
    key = q.lower()
    hit = search_cache.get(key)
    if hit and time.time() - hit[0] < 3600:
        return jsonify(hit[1])

    try:
        first = _search(q, "artist,album,track", 0)
    except SpotifyBusy:
        known = known_songs(q)
        if not known:
            raise
        return jsonify(artist=None, popular=[], albums=[], compilations=[], singles=[], songs=known, next_offset=None,
                       note=busy_message("search") + " Until then, here's what we already know about.")
    if not first:
        return jsonify(error="Search failed. Try again."), 502

    artist, popular, album_items, comp_items, single_items = None, [], [], [], []
    artists = (first.get("artists") or {}).get("items", [])
    top = artists[0] if artists else None
    qn = _norm(q)
    if top and qn and (qn in _norm(top["name"]) or _norm(top["name"]) in qn):
        images = top.get("images") or []
        artist = {"id": top["id"], "name": top["name"], "image": images[-1]["url"] if images else ""}
        # Spotify blocks "top tracks" for personal apps, so search the artist's
        # own songs instead: Spotify ranks the popular ones first.
        # One request brings songs and albums together. (Asking for the artist's albums directly took
        # four more, and Spotify blocks that for hours if it's asked too often.)
        def theirs(items):
            return [x for x in items or [] if x and any(a["id"] == top["id"] for a in x.get("artists", []))]
        pages = []
        for offset in (0, 10):
            try:
                pages.append(_search(f'artist:"{top["name"]}"', "album,track", offset))
            except SpotifyBusy:
                break  # the main results are still worth showing
        popular = _dedupe([track_summary(t) for p in pages for t in theirs((p.get("tracks") or {}).get("items"))])[:20]
        found = theirs((first.get("albums") or {}).get("items")) + \
            [a for p in pages for a in theirs((p.get("albums") or {}).get("items"))]
        kinds = {"compilation": comp_items, "single": single_items}
        for a in found:
            kinds.get(a.get("album_type"), album_items).append(a)
    else:
        album_items = (first.get("albums") or {}).get("items", [])

    def unique(items):
        # "Hot Fuss (Deluxe)" and "Hot Fuss" are the same album: show it once
        out, seen = [], set()
        for a in items:
            b = _norm(re.sub(r"\s*[\(\[].*?[\)\]]", "", a.get("name") or "")) if a else ""
            if a and b not in seen:
                seen.add(b)
                out.append(album_summary(a))
        return out

    songs = _tracks_from(first)
    seen = {(_norm(t["name"]), _norm(t["artists"])) for t in popular}
    result = dict(artist=artist, popular=popular, albums=unique(album_items),
                  compilations=unique(comp_items), singles=unique(single_items),
                  songs=_dedupe(songs, seen), next_offset=10)
    if len(search_cache) > 300:
        search_cache.clear()
    search_cache[key] = (time.time(), result)
    return jsonify(result)


@app.get("/api/more-songs")
@guest_api
def api_more_songs():
    q = (request.args.get("q") or "").strip()[:100]
    try:
        offset = max(0, min(int(request.args.get("offset", 10)), 900))
    except ValueError:
        offset = 10
    pages = [pool.submit(_search, q, "track", offset + i * 10) for i in range(2)]
    songs = [t for p in pages for t in _tracks_from(p.result())]
    return jsonify(songs=songs, next_offset=offset + 20 if songs else None)


ask_cache = {}  # words -> (time, songs)
ask_times = {}  # ip -> [timestamps]
ask_day = {"day": "", "count": 0}
ask_lock = threading.Lock()
ASKS_PER_HOUR = 20  # per phone


def count_ask():
    """Use up one of today's questions to Claude. False if there are none left."""
    today = time.strftime("%Y-%m-%d")
    if ask_day["day"] != today:
        ask_day.update(day=today, count=0)
    if ask_day["count"] >= int(CFG["claude_per_day"] or 0):
        return False
    ask_day["count"] += 1
    return True


def _find_song(want):
    """Look one of Claude's ideas up on Spotify. None if Spotify hasn't got it."""
    title, artist = (re.sub(r'["\n:]', " ", want[k])[:100].strip() for k in ("title", "artist"))
    hits = _tracks_from(_search(f'track:"{title}" artist:"{artist}"', "track")) or \
        _tracks_from(_search(f"{title} {artist}", "track"))
    fits = [t for t in hits if same_song((None, title, artist), (None, t["name"], t["artists"]))]
    if not fits:
        return None

    def cover(t):
        """Cover versions often credit the original artist plus the band that really plays it."""
        names = [n.strip().lower() for n in t["artists"].split(",")]
        extra = [n for n in names[1:] if re.sub(r"\W", "", n) not in re.sub(r"\W", "", t["name"].lower())]
        return (names[0] != artist.lower(), len(extra))
    return min(fits, key=cover)  # Spotify's own order decides between equals


@app.post("/api/ask")
@guest_api
def api_ask():
    """Song ideas from Claude for a description like "80s songs everyone can sing"."""
    if not CFG["claude_key"]:
        return jsonify(error="Claude isn't switched on for this jukebox."), 404
    q = clean(payload().get("q"), 200)
    if len(q) < 2:
        return jsonify(error="Type what you're in the mood for first."), 400
    key, now, ip = (q.lower(), CFG["block_explicit"]), time.time(), phone_id()
    hit = ask_cache.get(key)
    if hit and now - hit[0] < 3600:
        return jsonify(q=q, songs=hit[1])
    if spotify_busy("search"):
        raise SpotifyBusy("search")  # no point paying for ideas we can't look up
    with ask_lock:
        stamps = [t for t in ask_times.get(ip, []) if now - t < 3600]
        if len(stamps) >= ASKS_PER_HOUR:
            return jsonify(error="You've asked Claude a lot this hour. Normal search still works."), 429
        if not count_ask():
            return jsonify(error="Claude has had enough for today. Normal search still works."), 429
        ask_times[ip] = stamps + [now]
    try:
        ideas, used = ask_claude.suggest(CFG["claude_key"], q, CFG["block_explicit"])
    except ask_claude.AskError as e:
        log.warning("Claude: %s", clean(e.detail))
        return jsonify(error=str(e)), 502
    found = _dedupe([t for t in pool.map(_find_song, ideas) if t])
    if CFG["block_explicit"]:
        found = [t for t in found if not t["explicit"]]
    log.info("%s asked Claude for \"%s\": %d ideas, %d on Spotify (%s)", who(), q, len(ideas), len(found), used)
    if len(ask_cache) > 200:
        ask_cache.clear()
    if found:
        ask_cache[key] = (now, found)
    return jsonify(q=q, songs=found)


@app.get("/api/album/<album_id>")
@guest_api
def api_album(album_id):
    if not ID_RE.match(album_id):
        return jsonify(error="Unknown album"), 404
    a = _get(f"/albums/{album_id}", market=MARKET)
    if not a:
        return jsonify(error="Couldn't open that album."), 502
    info = album_summary(a)
    items = list((a.get("tracks") or {}).get("items", []))  # a copy: `a` is shared with everyone's cache
    nxt, offset = (a.get("tracks") or {}).get("next"), len(items)
    while nxt and offset < 200:
        page = _get(f"/albums/{album_id}/tracks", limit=50, offset=offset, market=MARKET)
        items += page.get("items", [])
        nxt, offset = page.get("next"), offset + 50
    tracks = [{"uri": t["uri"], "name": t.get("name"),
               "artists": ", ".join(x["name"] for x in t.get("artists", [])),
               "album": info["name"], "image": info["image"],
               "explicit": t.get("explicit", False), "number": t.get("track_number")}
              for t in items if t and t.get("uri")]
    return jsonify(album=info, tracks=tracks)


def save_to_playlist(uri):
    """Returns (saved, try again later, what to tell people)."""
    try:
        r = sp("POST", f"/playlists/{CFG['playlist_id']}/items", json={"uris": [uri]})
    except requests.RequestException:
        return False, True, "Couldn't reach Spotify. Try again in a moment."
    except NotConnected as e:
        return False, True, str(e)
    playlist_changed()
    if r.status_code in (200, 201):
        return True, False, None
    if r.status_code == 429:
        return False, True, busy_message("playlist")
    return False, r.status_code >= 500, f"Couldn't add it ({r.status_code})."


@app.post("/api/add")
@guest_api
def api_add():
    if not CFG["playlist_id"]:
        return jsonify(error="No playlist has been chosen yet."), 503
    body = payload()
    uri, name, artists = str(body.get("uri") or ""), clean(body.get("name"), 200), clean(body.get("artists"), 200)
    if not re.match(r"^spotify:track:[A-Za-z0-9]{1,40}$", uri):
        return jsonify(error="That isn't a song."), 400

    phone, now = phone_id(), time.time()
    stamps = [t for t in recent_adds.get(phone, []) if now - t < 3600]
    limit = 0 if is_admin() else int(CFG["max_per_hour"] or 0)  # it's the host's party
    if limit and len(stamps) >= limit:
        return jsonify(error=f"You've added {limit} songs this hour. Give someone else a go!"), 429
    if CFG["block_explicit"] and is_explicit(uri, body.get("explicit")):
        return jsonify(error="Explicit songs are switched off for this party."), 403

    me, new = guest_id(), (uri, name, artists)
    with add_lock:  # two people tapping the same song at once shouldn't both get it in
        if party_on():
            try:
                state = party_state(me)
                if CFG["block_duplicates"] and any(
                        same_song(new, (i.get("uri"), i.get("title"), i.get("artist")))
                        for i in [state["now"]] + state["upcoming"]):
                    return jsonify(error="That song is already coming up."), 409
            except Exception as e:
                log.warning("couldn't check for duplicates: %s", e)
        elif CFG["block_duplicates"] and any(same_song(new, (t["uri"], t["name"], t["artists"])) for t in playlist_tracks()):
            return jsonify(error="That song is already on the playlist."), 409

        saved, later, problem = save_to_playlist(uri)
        if not saved and not (later and party_on()):
            return jsonify(error=problem), 502
        # the speaker has its own line to Spotify, so the party carries on either way
        warning = None if saved else "It's in the queue. Spotify is busy, so it'll be saved to the playlist later."
        if party_on():
            try:
                ip = CFG["room_ip"]
                pos = sonos.add(ip, uri)
                np = sonos.now_playing(ip)
                if pos and np["state"] == "STOPPED":
                    # the music had run out: start playing the song that was just added
                    sonos.reclaim(ip, int(pos) - 1)
                    LOCK["pos"] = int(pos)
            except Exception as e:
                log.warning("sonos add: %s", e)
                if not saved:
                    return jsonify(error="Couldn't add it: Spotify is busy and the speaker didn't answer."), 502
                warning = "Added to the playlist, but the speaker didn't answer."
        if not saved:
            save_later(uri)

        recent_adds[phone] = stamps + [now]
        image = str(body.get("image") or "")
        with meta_lock:
            META[uri] = {"gid": me, "by": guest_name(), "t": int(now), "votes": [], "title": name, "artists": artists,
                         "image": image if _art_allowed(image) and len(image) < 300 else ""}
            save_meta()
    log.info("%s added %s - %s", who(), clean(artists, 80), clean(name, 80))
    return jsonify(ok=True, warning=warning)


def remove_everywhere(uri):
    """Take a song off the saved playlist and out of the queue. Returns an error message, or None if it's gone."""
    status, off_queue = 200, False
    if not forget_pending(uri):  # if it was still waiting, it never got as far as the playlist
        try:
            status = sp("DELETE", f"/playlists/{CFG['playlist_id']}/items", json={"items": [{"uri": uri}]}).status_code
        except requests.RequestException:
            status = 503
    playlist_changed()
    if party_on():
        try:
            with sonos.busy_lock:
                np = sonos.now_playing(CFG["room_ip"])
                cur = np["queue_pos"] or LOCK["pos"]
                off_queue = sonos.remove(CFG["room_ip"], uri.split(":")[-1], after_index=cur) is not None
        except Exception as e:
            log.warning("sonos remove: %s", e)
    if status != 200 and not off_queue:
        return busy_message("playlist") if status == 429 else f"Couldn't remove it ({status})."
    with meta_lock:
        META.pop(uri, None)
        save_meta()
    return None


@app.post("/api/remove")
@guest_api
def api_remove():
    uri = str(payload().get("uri") or "")
    owner = _entry(uri).get("gid")
    if not owner or owner != session.get("gid"):
        return jsonify(error="You can only remove songs you added."), 403
    problem = remove_everywhere(uri)
    if problem:
        return jsonify(error=problem), 502
    return jsonify(ok=True)


@app.post("/api/vote")
@guest_api
def api_vote():
    """Thumbs-up a song that's coming up. More votes = moves up the queue."""
    if not party_on():
        return jsonify(error="Voting works once the party has started."), 409
    uri, me = str(payload().get("uri") or ""), guest_id()
    with sonos.busy_lock:  # one vote at a time, so songs don't leapfrog each other
        try:
            sonos.invalidate()
            ups = party_state(me, upcoming_limit=150)["upcoming"]
        except Exception as e:
            log.warning("sonos vote: %s", e)
            return jsonify(error="The speaker didn't answer. Try again."), 502
        mine = next((i for i in ups if i["uri"] == uri), None)
        if not mine:
            return jsonify(error="That song has already had its turn."), 409
        with meta_lock:
            m = META.setdefault(uri, {"gid": None, "by": "", "t": int(time.time()), "votes": [],
                                      "title": mine["title"], "artists": mine["artist"]})
            votes = m.setdefault("votes", [])
            voted = me not in votes
            votes.append(me) if voted else votes.remove(me)
            count = len(votes)
            save_meta()
        place, moved = None, False
        if voted:
            # move it in front of the first song that has fewer votes
            place = ups.index(mine) + 1
            target = next((i for i in ups if i["index"] < mine["index"] and i["votes"] < count), None)
            if target:
                try:
                    sonos.move(CFG["room_ip"], mine["index"], target["index"])
                    place, moved = ups.index(target) + 1, True
                except Exception as e:
                    log.warning("sonos vote move: %s", e)
    return jsonify(ok=True, voted=voted, place=place, moved=moved)


# ---------- admin ----------
def admin_pin_set():
    return bool(ENV_ADMIN_PIN or CFG["admin_pin_hash"])


def admin_pin_matches(pin):
    if ENV_ADMIN_PIN:
        return pin_ok(pin, ENV_ADMIN_PIN)
    return bool(CFG["admin_pin_hash"]) and check_password_hash(CFG["admin_pin_hash"], pin or "")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error, creating = None, not admin_pin_set()
    if request.method == "POST":
        pin = (request.form.get("pin") or "").strip()
        if admin_tries.blocked(request.remote_addr):
            error = "Too many wrong PINs. Try again in 10 minutes."
        elif creating:
            if len(pin) < 4:
                error = "Use at least 4 digits."
            elif pin != (request.form.get("pin2") or "").strip():
                error = "The two PINs don't match."
            else:
                CFG["admin_pin_hash"] = generate_password_hash(pin)
                save_config()
                session["admin"] = CFG["admin_ver"]
                session.permanent = True
                return redirect(url_for("admin"))
        elif admin_pin_matches(pin):
            admin_tries.ok(request.remote_addr)
            session["admin"] = CFG["admin_ver"]
            session.permanent = True
            nxt = session.pop("after_login", "")
            return redirect(nxt if nxt in ("/tv",) else url_for("admin"))
        else:
            admin_tries.fail(request.remote_addr)
            error = "Wrong PIN"
        g.problem = error
    return render_template("login.html", error=error, creating=creating)


@app.get("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("index"))


@app.get("/admin")
@admin_required
def admin():
    playlists, tracks, error = [], [], None
    connected = bool(CFG["refresh_token"])
    if connected:
        try:
            r = sp("GET", "/me/playlists", params={"limit": 50})
            if r.status_code == 429:
                error = busy_message("playlist")
            if r.status_code == 200:
                playlists = [p for p in r.json().get("items", [])
                             if p and (p.get("owner") or {}).get("id") == CFG.get("spotify_user")]
            tracks = [decorate(t, None) for t in playlist_tracks()]
        except NotConnected as e:
            error, connected = str(e), False
        except SpotifyBusy:
            error, tracks = busy_message("playlist"), None  # None: we don't know what's on it
    waiting = [_entry(p["uri"]) for p in list(PENDING) if p["playlist"] == CFG["playlist_id"]]
    return render_template("admin.html", waiting=waiting, cfg=CFG, connected=connected, playlists=playlists,
                           tracks=tracks, error=error, setup_ok=bool(CFG["client_id"] and CFG["client_secret"]),
                           redirect_uri=REDIRECT_URI, msg=request.args.get("msg"),
                           party=party_on(), link=guest_link(), lock=LOCK, themes=THEMES,
                           season=dict(THEMES).get(season(datetime.date.today()), "the normal look"))


@app.post("/admin/keys")
@admin_required
def admin_keys():
    cid = (request.form.get("client_id") or "").strip()
    secret = (request.form.get("client_secret") or "").strip()
    if not cid or not secret:
        return oops("Paste both the Client ID and the Client secret.")
    CFG.update(client_id=cid, client_secret=secret)
    save_config()
    return redirect(url_for("admin", msg="Spotify keys saved. Now log in to Spotify."))


@app.post("/admin/claude")
@admin_required
def admin_claude():
    if request.form.get("remove"):
        CFG["claude_key"] = ""
        save_config()
        log.info("Claude switched off")
        return redirect(url_for("admin", msg="Claude is switched off and the key is deleted from the jukebox."))
    key = (request.form.get("claude_key") or "").strip()
    if key:
        try:
            ask_claude.check(key)
        except ask_claude.AskError as e:
            log.warning("Claude key check failed: %s", clean(e.detail.replace(key, "[hidden]")))
            return oops("That key didn't work, so it wasn't saved. Check it was copied in full and that your Claude Console account has credit. The log has the details.")
        CFG["claude_key"] = key
        log.info("Claude switched on")
    elif not CFG["claude_key"]:
        return oops("Paste a Claude API key first.")
    try:
        CFG["claude_per_day"] = max(0, min(5000, int(request.form.get("claude_per_day") or 0)))
    except ValueError:
        pass
    save_config()
    return redirect(url_for("admin", msg="Claude is on. Guests can now ask it for song ideas."))


@app.get("/admin/connect")
@admin_required
def admin_connect():
    CFG["oauth_state"] = secrets.token_urlsafe(16)
    save_config()
    params = {"client_id": CFG["client_id"], "response_type": "code", "redirect_uri": REDIRECT_URI,
              "scope": SCOPES, "state": CFG["oauth_state"], "show_dialog": "true"}
    return redirect("https://accounts.spotify.com/authorize?" + urllib.parse.urlencode(params))


@app.post("/admin/finish-connect")
@admin_required
def admin_finish_connect():
    qs = urllib.parse.parse_qs(urllib.parse.urlparse((request.form.get("url") or "").strip()).query)
    code, state = (qs.get("code") or [None])[0], (qs.get("state") or [None])[0]
    if not code:
        return oops("That link didn't contain a Spotify code. Try again.")
    if state != CFG.get("oauth_state"):
        return oops("That link is from an old attempt. Click Connect again.")
    try:
        tok = _token_request({"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT_URI})
    except NotConnected as e:
        return oops(str(e))
    CFG.update(access_token=tok["access_token"], refresh_token=tok.get("refresh_token"),
               expires_at=time.time() + tok.get("expires_in", 3600), oauth_state=None)
    save_config()
    me = sp("GET", "/me")
    if me.status_code == 200:
        CFG["spotify_user"] = me.json().get("id")
        save_config()
    return redirect(url_for("admin", msg="Spotify connected."))


@app.post("/admin/playlist")
@admin_required
def admin_playlist():
    new_name = (request.form.get("new_name") or "").strip()
    if new_name:
        r = sp("POST", "/me/playlists", json={"name": new_name, "public": False,
                                              "description": "Songs added from the Sonos Jukebox page"})
        if r.status_code not in (200, 201):
            return oops(f"Couldn't create playlist ({r.status_code}).")
        p = r.json()
    else:
        r = sp("GET", f"/playlists/{request.form.get('playlist_id')}", params={"fields": "id,name"})
        if r.status_code != 200:
            return oops("Couldn't open that playlist.")
        p = r.json()
    CFG["playlist_id"], CFG["playlist_name"] = p["id"], p["name"]
    save_config()
    return redirect(url_for("admin", msg=f"Now using “{p['name']}”."))


@app.post("/admin/theme")
@admin_required
def admin_theme():
    name = request.form.get("theme") or ""
    if name not in ("", "auto") and name not in dict(THEMES):
        return oops("Pick one of the looks.")
    CFG.update(theme=name, theme_motion=bool(request.form.get("theme_motion")),
               theme_message=clean(request.form.get("theme_message"), 60))
    save_config()
    log.info("look set to %s by %s", name or "normal", who())
    return redirect(url_for("admin", msg="New look saved. Phones and the TV change by themselves in a few seconds."))


@app.post("/admin/settings")
@admin_required
def admin_settings():
    CFG["guest_pin"] = (request.form.get("guest_pin") or "").strip()
    try:
        CFG["max_per_hour"] = max(0, int(request.form.get("max_per_hour") or 0))
    except ValueError:
        pass
    CFG["block_duplicates"] = bool(request.form.get("block_duplicates"))
    CFG["block_explicit"] = bool(request.form.get("block_explicit"))
    CFG["lock_on"] = bool(request.form.get("lock_on"))
    CFG["dedications"] = bool(request.form.get("dedications"))
    try:
        CFG["skip_votes"] = max(0, min(50, int(request.form.get("skip_votes") or 0)))
    except ValueError:
        pass
    try:
        if "comment_secs" in request.form:
            CFG["comment_secs"] = max(0, min(300, int(request.form["comment_secs"] or 0)))
    except ValueError:
        pass
    try:
        CFG["max_volume"] = max(0, min(100, int(request.form.get("max_volume") or 0)))
    except ValueError:
        pass
    url = (request.form.get("guest_url") or "").strip()
    try:
        CFG["start_volume"] = max(0, min(100, int(request.form.get("start_volume") or 0)))
    except ValueError:
        pass
    CFG["guest_url"] = url if url.startswith("http") or not url else "http://" + url
    save_config()
    search_cache.clear()
    return redirect(url_for("admin", msg="Settings saved."))


@app.post("/admin/pin")
@admin_required
def admin_change_pin():
    pin = (request.form.get("pin") or "").strip()
    if ENV_ADMIN_PIN:
        return oops("The PIN is fixed by the ADMIN_PIN setting on the container, so change it there.")
    if len(pin) < 4:
        return oops("Use at least 4 digits for the PIN.")
    if pin != (request.form.get("pin2") or "").strip():
        return oops("The two PINs don't match.")
    CFG["admin_pin_hash"] = generate_password_hash(pin)
    CFG["admin_ver"] += 1
    save_config()
    session["admin"] = CFG["admin_ver"]
    log.info("admin PIN changed by %s", who())
    return redirect(url_for("admin", msg="PIN changed. Every other device, including the TV, needs to log in again."))


@app.post("/admin/autodj")
@admin_required
def admin_autodj():
    CFG["autodj"] = bool(request.form.get("autodj"))
    CFG["autodj_mood"] = clean(request.form.get("autodj_mood"), 150)
    save_config()
    AUTODJ.update(mood=None, wait=0)
    log.info("auto DJ %s", "on" if CFG["autodj"] else "off")
    return redirect(url_for("admin", msg="Auto DJ is on. It adds a song whenever the queue runs dry." if CFG["autodj"] else "Auto DJ is off."))


@app.post("/admin/remove")
@admin_required
def admin_remove():
    uri = request.form.get("uri") or ""
    if not uri.startswith("spotify:"):
        return oops("Pick a song to remove.")
    problem = remove_everywhere(uri)
    if problem:
        return oops(problem)
    return redirect(url_for("admin", msg="Removed."))


@app.post("/admin/clear")
@admin_required
def admin_clear():
    """Empty the saved playlist and, during a party, the speaker's queue as well, so "clear" means clear."""
    try:
        status = sp("PUT", f"/playlists/{CFG['playlist_id']}/items", json={"uris": []}).status_code
    except (SpotifyBusy, NotConnected, requests.RequestException):
        status = 503
    saved_gone, queue_gone = status in (200, 201), True
    playlist_changed()
    recent_adds.clear()
    forget_pending()
    if party_on():
        try:
            with sonos.busy_lock:
                sonos.clear(CFG["room_ip"])
            LOCK.update(pos=1, elapsed=(0, 0), size=0)
            SKIP.update(uri=None, gids=set())
        except Exception as e:
            queue_gone = False
            log.warning("clearing the queue in %s failed: %s", CFG["room_name"], e)
    if saved_gone and queue_gone:
        with meta_lock:
            META.clear()
            save_meta()
    log.info("clear all songs by %s: playlist %s, queue %s", who(), "emptied" if saved_gone else f"failed ({status})",
             "untouched, no party on" if not party_on() else "emptied" if queue_gone else "failed")
    if not saved_gone:
        return oops(("Up next is clear, but " if party_on() and queue_gone else "") + f"Spotify wouldn't empty the saved playlist ({status}). Try again in a few minutes.")
    if not queue_gone:
        return oops(f"The saved playlist is empty, but the {CFG['room_name']} speaker didn't clear its queue. Try again.")
    return redirect(url_for("admin", msg="All songs cleared. The music starts again when someone adds a song." if party_on() else "All songs cleared."))


@app.post("/admin/disconnect")
@admin_required
def admin_disconnect():
    CFG.update(refresh_token=None, access_token=None, expires_at=0, spotify_user=None)
    save_config()
    return redirect(url_for("admin", msg="Spotify disconnected."))


@app.post("/admin/rooms")
@admin_required
def admin_rooms():
    try:
        CFG["rooms"] = sonos.discover()
    except Exception as e:
        return oops(f"Couldn't search for speakers: {e}")
    save_config()
    if not CFG["rooms"]:
        return oops("No speakers found.")
    log.info("found speakers: %s", ", ".join(f"{r['name']} ({r['ip']})" for r in CFG["rooms"]))
    return redirect(url_for("admin", msg=f"Found {len(CFG['rooms'])} speakers."))


@app.post("/admin/room")
@admin_required
def admin_room():
    ip = request.form.get("room_ip")
    room = next((r for r in CFG["rooms"] if r["ip"] == ip), None)
    if not room:
        return oops("Pick a speaker.")
    CFG["room_ip"], CFG["room_name"] = room["ip"], room["name"]
    CFG["party_on"] = False
    save_config()
    log.info("party room set to %s (%s), party mode off", room["name"], room["ip"])
    return redirect(url_for("admin", msg=f"Party room: {room['name']}."))


@app.post("/admin/party/start")
@admin_required
def admin_party_start():
    if not (CFG["room_ip"] and CFG["playlist_id"]):
        return oops("Choose a playlist and a speaker first.")
    try:
        empty = not playlist_tracks()
    except (SpotifyBusy, NotConnected, requests.RequestException):
        empty = False  # can't tell from here, but Sonos can fetch the playlist itself
    waiting = [p["uri"] for p in list(PENDING) if p["playlist"] == CFG["playlist_id"]]
    try:
        sonos.start_party(CFG["room_ip"], CFG["playlist_id"], start_volume(), empty=empty, extra=waiting)
    except Exception as e:
        log.exception("starting the party in %s failed: %s", CFG["room_name"], e)
        log_speaker(CFG["room_ip"])
        return oops(f"The speaker didn't start: {e}")
    CFG["party_on"] = True
    save_config()
    LOCK.update(members=None, pos=1, loop_t=0, elapsed=(0, 0), size=0)
    SKIP.update(uri=None, gids=set())
    with meta_lock:  # votes belong to the last party
        for m in META.values():
            m["votes"] = []
        save_meta()
    log.info("party started in %s with playlist %s", CFG["room_name"], CFG["playlist_name"])
    return redirect(url_for("admin", msg=f"Party started in {CFG['room_name']}! 🎉" if not empty or waiting else
                            f"{CFG['room_name']} is ready! 🎉 The music starts with the first song someone adds."))


@app.post("/admin/party/new")
@admin_required
def admin_party_new():
    """A brand new party: nothing carries over from the ones before. The playlist is only emptied if the host asks."""
    if not (CFG["room_ip"] and CFG["playlist_id"]):
        return oops("Choose a playlist and a speaker first.")
    wipe = bool(request.form.get("empty_playlist"))
    try:
        if wipe:
            status = sp("PUT", f"/playlists/{CFG['playlist_id']}/items", json={"uris": []}).status_code
            if status not in (200, 201):
                raise SpotifyBusy("playlist")
        empty = wipe or not playlist_tracks()
    except (SpotifyBusy, NotConnected, requests.RequestException):
        if wipe:  # stop before anything's been changed
            log.warning("new party: Spotify wouldn't empty the playlist")
            return oops("Spotify wouldn't empty the playlist, so nothing has been changed. Try again in a few minutes.")
        empty = False  # can't tell from here, but Sonos can fetch the playlist itself
    playlist_changed()
    forget_pending()
    try:
        with sonos.busy_lock:
            sonos.start_party(CFG["room_ip"], CFG["playlist_id"], start_volume(), empty=empty)
    except Exception as e:
        log.exception("starting a new party in %s failed: %s", CFG["room_name"], e)
        log_speaker(CFG["room_ip"])
        return oops(("The playlist is empty now, but the" if wipe else "The") + f" speaker didn't start: {e}")
    SONG.update(uri=None, since=0, noted=False, votes=0, reactions=0, emoji={})
    HISTORY.forget()
    with meta_lock:  # who added what, votes and comments
        META.clear()
        save_meta()
    recent_adds.clear()
    LOCK.update(members=None, pos=1, loop_t=0, elapsed=(0, 0), size=0, count=0, event=None)
    SKIP.update(uri=None, gids=set())
    CFG.update(party_on=True, party_id=int(time.time() * 1000))
    save_config()
    log.info("brand new party started in %s by %s, playlist %s", CFG["room_name"], who(), "emptied" if wipe else "kept")
    return redirect(url_for("admin", msg=f"Brand new party in {CFG['room_name']}! 🎉 " + (
        "The music starts with the first song someone adds." if empty else "It's playing from the playlist.")))


@app.post("/admin/party/resume")
@admin_required
def admin_party_resume():
    """Turn party mode on without touching what's already in the speaker's queue."""
    if not CFG["room_ip"]:
        return oops("Choose a speaker first.")
    CFG["party_on"] = True
    save_config()
    LOCK.update(members=None, loop_t=0)
    log.info("party mode on in %s, keeping the current queue", CFG["room_name"])
    try:
        sonos.keep_repeating(CFG["room_ip"])
    except Exception as e:
        log.warning("sonos repeat: %s", e)
    return redirect(url_for("admin", msg="Party mode is on. New songs go straight to the speaker."))


@app.post("/admin/party/stop")
@admin_required
def admin_party_stop():
    CFG["party_on"] = False
    save_config()
    log.info("party mode off")
    return redirect(url_for("admin", msg="Party mode off. Songs are only added to the playlist now."))


@app.post("/admin/api/restart")
@admin_required
def admin_restart():
    """Restart the jukebox app. Gunicorn starts a fresh copy within a few seconds."""
    log.info("restart asked for by %s", who())
    threading.Timer(1.0, lambda: os._exit(3)).start()
    return jsonify(ok=True)


@app.post("/admin/api/control")
@admin_required
def admin_control():
    if not CFG["room_ip"]:
        return jsonify(error="No speaker chosen"), 409
    body = payload()
    try:
        ip = CFG["room_ip"]
        action = body.get("action")
        if action in ("play", "pause", "next", "previous", "seek"):
            uri = sonos.media_uri(ip)
            if party_on() and not uri.startswith("x-rincon-queue:"):
                # the TV (or something else) is on: Play or a skip switches the room back to the party
                if action in ("play", "next", "previous"):
                    if start_volume():  # TV volume is usually set much higher than music needs
                        sonos.lower_volume(ip, start_volume())
                    index, secs = LOCK["pos"] - 1, int(LOCK.get("elapsed", (0, 0))[0])
                    if action != "play":
                        size = max(1, sonos.queue(ip)["size"])
                        index, secs = (index + (1 if action == "next" else -1)) % size, 0
                    sonos.reclaim(ip, index, secs)
                return jsonify(ok=True, now=party_state(None)["now"])
            if uri.startswith("x-sonos-htastream:"):
                # no party on: the TV input can't be paused or skipped
                return jsonify(error=f"{CFG['room_name']} is playing the TV. Press Start from the playlist to switch it to music."), 409
        if body.get("action") == "play" and party_on() and sonos.now_playing(ip)["state"] == "STOPPED":
            # the queue ran out: carry on after the last song that played, not from the top
            size = sonos.queue(ip)["size"]
            nxt = LOCK["pos"] if LOCK["pos"] < size else max(0, size - 1)
            sonos.reclaim(ip, nxt)
            LOCK["pos"] = nxt + 1
            return jsonify(ok=True, now=_np_view(ip))
        sonos.control(ip, body.get("action"), body.get("value"))
        return jsonify(ok=True, now=_np_view(CFG["room_ip"]))
    except Exception as e:
        log.warning("%s in %s failed: %s", clean(body.get("action"), 20), CFG["room_name"], e)
        log_speaker(CFG["room_ip"])
        return jsonify(error=str(e)), 502


# ---------- the log ----------
client_reports = {}  # ip -> [timestamps]


@app.post("/api/client-log")
def client_log():
    """Errors that happened in someone's browser (sent by static/report.js)."""
    ip, now = request.remote_addr, time.time()
    stamps = [t for t in client_reports.get(ip, []) if now - t < 600]
    body = payload()
    if body.get("message") and len(stamps) < 20:  # nobody gets to flood the log
        client_reports[ip] = stamps + [now]
        log.warning("browser error for %s on %s at %s: %s [%s]", who(), clean(body.get("page"), 40),
                    clean(body.get("at"), 10), clean(body.get("message")), clean(request.user_agent.string, 120))
    return "", 204


@app.get("/admin/logs")
@admin_required
def admin_logs():
    show_all = bool(request.args.get("all"))
    return render_template("logs.html", entries=jukebox_log.entries(not show_all), show_all=show_all, version=VERSION)


@app.get("/admin/logs/download")
@admin_required
def admin_logs_download():
    return Response(jukebox_log.full_text(), mimetype="text/plain",
                    headers={"Content-Disposition": "attachment; filename=jukebox-log.txt"})


for _worker in (watchdog, pending_worker, autodj_worker):  # last, so everything they use exists
    threading.Thread(target=_worker, daemon=True, name=_worker.__name__).start()

log.info("jukebox %s started: Python %s, SoCo %s, port %s, Spotify %s, room %s (%s), party mode %s, party lock %s",
         VERSION, platform.python_version(), sonos.soco.__version__, PORT,
         "connected" if CFG["refresh_token"] else "not connected", CFG["room_name"], CFG["room_ip"],
         "on" if CFG["party_on"] else "off", "on" if CFG["lock_on"] else "off")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
