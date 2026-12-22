"""
Logging for the jukebox.

Everything goes to two places: the container log (docker logs) and a file in
the data folder, /data/logs/jukebox.log, which survives updates and restarts.
The file is kept small: 1 MB, plus three older ones. PINs, keys and Spotify
tokens are blanked out before anything is written.
"""
import logging
import os
import re
import sys
import threading
import time
from logging.handlers import RotatingFileHandler

FORMAT = "%(asctime)s %(levelname)-7s %(message)s"
REPEAT_AFTER = 300  # the same problem is written at most once every 5 minutes
LINE_RE = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d (DEBUG|INFO|WARNING|ERROR|CRITICAL)\s")
SECRET_RE = re.compile(r"(?i)\b(access_token|refresh_token|client_secret|code|pin|pin2|authorization)"
                       r"(\"?'?\s*[=:]\s*\"?'?)(?:(?:Bearer|Basic)\s+)?[^\s&\"',}]+")
log = logging.getLogger("jukebox")
_path = None


class Formatter(logging.Formatter):
    """Normal log lines, with secrets blanked out (tracebacks included)."""

    def __init__(self, secrets):
        super().__init__(FORMAT, "%Y-%m-%d %H:%M:%S")
        self.secrets = secrets

    def format(self, record):
        text = super().format(record)
        for s in self.secrets():
            if s and len(str(s)) >= 8:
                text = text.replace(str(s), "[hidden]")
        return SECRET_RE.sub(r"\1\2[hidden]", text)


class Throttle(logging.Filter):
    """Stop one repeating problem (a speaker that's switched off, say) filling the log."""

    def __init__(self):
        super().__init__()
        self.seen = {}
        self.lock = threading.Lock()

    def filter(self, record):
        if record.levelno < logging.WARNING or getattr(record, "every", False):
            return True
        key, now = record.getMessage(), time.time()
        with self.lock:
            if len(self.seen) > 500:
                self.seen.clear()
            first, skipped = self.seen.get(key, (0, 0))
            if now - first < REPEAT_AFTER:
                self.seen[key] = (first, skipped + 1)
                return False
            self.seen[key] = (now, 0)
        if skipped:
            record.msg, record.args = f"{key} (and {skipped} more times since last logged)", ()
        return True


def clean(value, limit=300):
    """Text from a browser: one line, no control characters, not too long."""
    return re.sub(r"[\x00-\x1f\x7f\u2028\u2029]+", " ", str(value or "")).strip()[:limit]


def setup(app, data_dir, secrets):
    global _path
    fmt = Formatter(secrets)
    log.setLevel(logging.INFO)
    log.propagate = False
    log.addFilter(Throttle())
    handlers = [logging.StreamHandler(sys.stderr)]
    try:
        folder = os.path.join(data_dir, "logs")
        os.makedirs(folder, exist_ok=True)
        _path = os.path.join(folder, "jukebox.log")
        handlers.append(RotatingFileHandler(_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8"))
    except OSError as e:
        _path = None
        print(f"Can't write a log file in {data_dir}: {e}", file=sys.stderr)
    log.handlers = handlers
    for h in handlers:
        h.setFormatter(fmt)
    app.logger.handlers = handlers  # Flask's own messages go to the same places
    app.logger.propagate = False

    def thread_crash(args):
        log.error("background task crashed: %s", args.exc_value,
                  exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
    threading.excepthook = thread_crash


def entries(problems_only=False, limit=300):
    """Newest first: [{"level", "text"}]. A traceback stays with the line it belongs to."""
    lines = []
    for p in (f"{_path}.1", _path) if _path else ():
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                lines += f.read().splitlines()
        except OSError:
            pass
    out = []
    for line in lines:
        m = LINE_RE.match(line)
        if m:
            out.append({"level": m.group(1), "text": line})
        elif out:
            out[-1]["text"] += "\n" + line
    if problems_only:
        out = [e for e in out if e["level"] not in ("DEBUG", "INFO")]
    return out[-limit:][::-1]


def full_text():
    text = ""
    for p in [f"{_path}.{i}" for i in (3, 2, 1)] + [_path] if _path else ():
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                text += f.read()
        except OSError:
            pass
    return text
