"""Sonos Jukebox for Windows.

Runs the jukebox web server in the background with an icon in the system
tray. The tray process starts the server as a child process and starts it
again if it stops (the admin page's "Restart the jukebox app" button exits
the server on purpose, and this brings it straight back).

    SonosJukebox.exe            tray icon + server (normal use)
    SonosJukebox.exe --serve    the server only (started by the tray)
"""
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser

APP_NAME = "Sonos Jukebox"
PORT = int(os.environ.get("PORT", 8185))
DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "SonosJukebox")
os.environ["DATA_DIR"] = DATA_DIR
os.environ["PORT"] = str(PORT)
os.makedirs(DATA_DIR, exist_ok=True)
LOG_PATH = os.path.join(DATA_DIR, "jukebox.log")
FROZEN = getattr(sys, "frozen", False)
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def lan_ip():
    """The address other devices on the network use to reach this PC."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.0.1", 9))  # no packet is sent; this just picks the LAN interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def url(path=""):
    return f"http://{lan_ip()}:{PORT}/{path}"


# --------------------------------------------------------------- server only

def serve():
    try:  # the full log is in the logs folder; keep this one from growing for ever
        if os.path.getsize(LOG_PATH) > 1_000_000:
            os.replace(LOG_PATH, LOG_PATH + ".old")
    except OSError:
        pass
    log = open(LOG_PATH, "a", buffering=1, encoding="utf-8")
    sys.stdout = sys.stderr = log
    print(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} starting on port {PORT}, data in {DATA_DIR}")
    if FROZEN:
        sys.path.insert(0, BASE)
    from waitress import serve as waitress_serve
    import app as jukebox
    waitress_serve(jukebox.app, host="0.0.0.0", port=PORT, threads=16,
                   ident=APP_NAME, channel_timeout=60)


# ------------------------------------------------------------- tray + keeper

class Keeper:
    """Keeps the server process running until we quit."""

    def __init__(self):
        self.proc = None
        self.quitting = False
        self.lock = threading.Lock()

    def _cmd(self):
        if FROZEN:
            return [sys.executable, "--serve"]
        return [sys.executable, os.path.abspath(__file__), "--serve"]

    def start(self):
        flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
        with self.lock:
            self.proc = subprocess.Popen(self._cmd(), creationflags=flags,
                                         stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL)

    def run(self):
        quick_fails = 0
        while not self.quitting:
            started = time.time()
            self.start()
            self.proc.wait()
            if self.quitting:
                break
            # restart straight away, but back off if it keeps crashing on start-up
            quick_fails = quick_fails + 1 if time.time() - started < 10 else 0
            time.sleep(1 if quick_fails < 3 else 15)

    def restart(self):
        with self.lock:
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()  # run() starts it again

    def stop(self):
        self.quitting = True
        with self.lock:
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(5)
                except subprocess.TimeoutExpired:
                    self.proc.kill()


def already_running():
    """True if the jukebox is already answering on our port."""
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=1):
            return True
    except OSError:
        return False


def wait_until_up(timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        if already_running():
            return True
        time.sleep(0.5)
    return False


def tray():
    if already_running():
        # second launch (e.g. from the Start menu): just open the admin page
        webbrowser.open(url("admin"))
        return

    keeper = Keeper()
    threading.Thread(target=keeper.run, daemon=True).start()

    first_run = not os.path.exists(os.path.join(DATA_DIR, "config.json"))
    quiet = "--quiet" in sys.argv  # used when starting with Windows

    def opener():
        if wait_until_up() and (first_run or not quiet):
            webbrowser.open(url("admin"))
    threading.Thread(target=opener, daemon=True).start()

    try:
        import pystray
        from PIL import Image
    except Exception:
        # no tray available: keep the server running until the process is closed
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            keeper.stop()
        return

    image = Image.open(os.path.join(BASE, "icon.ico"))

    def open_page(path):
        return lambda icon, item: webbrowser.open(url(path))

    def do_restart(icon, item):
        keeper.restart()

    def show_logs(icon, item):
        if os.name == "nt":
            os.startfile(DATA_DIR)

    def do_quit(icon, item):
        keeper.stop()
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem(lambda item: f"Jukebox address: {url()}", None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Open the jukebox", open_page(""), default=True),
        pystray.MenuItem("Admin settings", open_page("admin")),
        pystray.MenuItem("Party screen", open_page("tv")),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Restart the jukebox", do_restart),
        pystray.MenuItem("Open data folder", show_logs),
        pystray.MenuItem("Quit", do_quit),
    )
    pystray.Icon("SonosJukebox", image, APP_NAME, menu).run()


if __name__ == "__main__":
    if "--serve" in sys.argv:
        serve()
    else:
        tray()
