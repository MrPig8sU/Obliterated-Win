"""
Heretic as a Windows app: starts server.py and shows the UI in its own window.
Dropping model folders on the window calls window.hereticDropped([paths]) in the page.
Closing the window stops any running job (its checkpoint is kept, so it can resume).

    pythonw app.py
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent          # <install>\app
DATA = HERE.parent / "data"                      # <install>\data: jobs, logs, checkpoints, outputs
os.environ["HERETIC_APP_DATA"] = str(DATA)
os.environ["TEMP"] = os.environ["TMP"] = str(DATA / "tmp")  # temp files stay inside the install folder
os.environ["PYTHONNOUSERSITE"] = "1"             # only the bundled runtime's packages, also for Heretic itself
os.environ.setdefault("HF_HOME", str(DATA / "hf"))  # downloads stay in this folder unless HF_HOME is already set
(DATA / "tmp").mkdir(parents=True, exist_ok=True)
if sys.stdout is None:  # pythonw has no console
    sys.stdout = sys.stderr = open(DATA / "app_console.log", "a", encoding="utf-8", buffering=1)
os.chdir(HERE)
sys.path.insert(0, str(HERE))

PORT = int(os.environ.get("HERETIC_APP_PORT", "8078"))
URL = f"http://127.0.0.1:{PORT}/"
window = None
ICON = HERE / "ui" / "obliterated.ico"


def _set_window_icon(title: str = "Obliterated") -> None:
    """pywebview shows python's icon on Windows; swap in ours once the window exists."""
    user32 = ctypes.windll.user32
    for _ in range(50):
        hwnd = user32.FindWindowW(None, title)
        if hwnd:
            for size, which in ((32, 1), (16, 0)):  # ICON_BIG=1, ICON_SMALL=0
                h = user32.LoadImageW(None, str(ICON), 1, size, size, 0x10)  # IMAGE_ICON, LR_LOADFROMFILE
                if h:
                    user32.SendMessageW(hwnd, 0x80, which, h)  # WM_SETICON
            return
        time.sleep(0.1)


def _up() -> bool:
    try:
        urllib.request.urlopen(URL + "api/system", timeout=1).close()
        return True
    except Exception:
        return False


class Api:
    """Called from the page as window.pywebview.api.*"""

    def pick_model_folder(self) -> str | None:
        import webview
        r = window.create_file_dialog(webview.FileDialog.FOLDER)
        return r[0] if r else None

    def pick_save_folder(self) -> str | None:
        return self.pick_model_folder()

    # The window is frameless (the page draws its own title bar), so the page drives these.
    def minimize(self) -> None:
        window.minimize()

    def toggle_maximize(self) -> None:
        Api._max = not getattr(Api, "_max", False)
        window.maximize() if Api._max else window.restore()

    def close(self) -> None:
        window.destroy()


def _window_size() -> tuple[int, int]:
    """1440x900 design size, shrunk to fit the screen minus the taskbar (in scaled units, like pywebview)."""
    from ctypes import wintypes
    r = wintypes.RECT()
    if not ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0):  # SPI_GETWORKAREA
        return 1440, 900
    return min(1440, r.right - r.left - 40), min(900, r.bottom - r.top - 40)


def _on_drop(e: dict) -> None:
    files = (e.get("dataTransfer") or {}).get("files") or []
    paths = [f["pywebviewFullPath"] for f in files if f.get("pywebviewFullPath")]
    if paths:
        window.evaluate_js(f"window.hereticDropped && window.hereticDropped({json.dumps(paths)})")


def _bind(win) -> None:
    threading.Thread(target=_set_window_icon, daemon=True).start()
    from webview.dom import DOMEventHandler
    win.dom.document.events.dragover += DOMEventHandler(lambda e: None, prevent_default=True)
    win.dom.document.events.drop += DOMEventHandler(_on_drop, prevent_default=True)


def main() -> None:
    global window
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("BlueRose.Obliterated")
    if _up():
        sys.exit("Obliterated is already running.")  # one GPU, one server
    import server
    threading.Thread(target=lambda: server.app.run("127.0.0.1", PORT, threaded=True, use_reloader=False),
                     daemon=True).start()
    for _ in range(100):
        if _up():
            break
        time.sleep(0.1)

    import webview
    w, h = _window_size()
    window = webview.create_window("Obliterated", URL, width=w, height=h, min_size=(min(1100, w), min(640, h)),
                                   background_color="#0b0b0d", frameless=True, easy_drag=False, js_api=Api())
    webview.start(_bind, window, gui="edgechromium", private_mode=False, storage_path=str(DATA / "webview"))

    for proc in list(server.procs.values()):  # don't leave a GPU job running with no window
        server._kill(proc)
    os._exit(0)


if __name__ == "__main__":
    main()
