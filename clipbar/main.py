"""Main entry point for ClipBar Linux matching main.swift."""

from __future__ import annotations
import argparse
import os
import signal
import socket
import sys
import threading
from pathlib import Path
from clipbar import __version__


def get_socket_path() -> str:
    uid = os.getuid() if hasattr(os, "getuid") else 1000
    return f"/tmp/clipbar-{uid}.sock"


def send_to_existing_instance(command: str) -> bool:
    sock_path = get_socket_path()
    if not os.path.exists(sock_path):
        return False
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(sock_path)
        s.sendall(command.encode("utf-8"))
        s.close()
        return True
    except Exception:
        # Stale socket file
        try:
            os.unlink(sock_path)
        except Exception:
            pass
        return False


def start_ipc_server(app_controller) -> None:
    from clipbar.qt import QtCore, Signal

    class Bridge(QtCore.QObject):
        # Emitted on the listener thread, delivered on the GUI thread (queued connection).
        command = Signal(str)

    bridge = Bridge()
    actions = {
        "toggle": app_controller.toggle_panel,
        "settings": app_controller.open_settings,
        "quit": app_controller.quit,
    }
    bridge.command.connect(lambda name: actions.get(name, lambda: None)())
    app_controller._ipc_bridge = bridge  # keep it alive

    sock_path = get_socket_path()
    if os.path.exists(sock_path):
        try:
            os.unlink(sock_path)
        except Exception:
            pass

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(sock_path)
    os.chmod(sock_path, 0o600)
    server.listen(5)

    def loop():
        while True:
            try:
                conn, _ = server.accept()
            except OSError:
                break
            try:
                data = conn.recv(1024).decode("utf-8").strip()
            except Exception:
                data = ""
            finally:
                conn.close()
            if data in actions:
                bridge.command.emit(data)

    threading.Thread(target=loop, daemon=True).start()


def main() -> int:
    parser = argparse.ArgumentParser(description="Linux Copy Board — Local-first clipboard manager")
    parser.add_argument("--background", action="store_true", help="Start monitoring without showing a window")
    parser.add_argument("--quit", action="store_true", help="Quit the running clipboard manager after saving")
    parser.add_argument("--toggle", action="store_true", help="Toggle the ClipBar panel")
    parser.add_argument("--settings", action="store_true", help="Open ClipBar settings")
    parser.add_argument("--version", action="version", version=f"Linux Copy Board {__version__} (Linux)")
    args = parser.parse_args()

    # Preserve the existing single-instance protocol used by ClipBar migrations.
    if args.quit:
        return 0 if send_to_existing_instance("quit") else 1
    if args.background:
        if send_to_existing_instance("status"):
            return 0
    elif args.toggle:
        if send_to_existing_instance("toggle"):
            return 0
    elif args.settings:
        if send_to_existing_instance("settings"):
            return 0
    else:
        # Plain launch: if already running, toggle panel and exit
        if send_to_existing_instance("toggle"):
            return 0

    # Initialize Qt
    from clipbar.qt import QApplication, QT_BINDING
    if QT_BINDING is None:
        print("Error: Neither PyQt6 nor PySide6 is installed.", file=sys.stderr)
        print("Please install PyQt6: sudo apt install python3-pyqt6 (Ubuntu/Debian) or pip install PyQt6", file=sys.stderr)
        return 1

    # On Wayland only the focused window may read the clipboard, so a clipboard manager that
    # runs in the background has to watch it through XWayland, where it's shared with every app.
    if os.environ.get("WAYLAND_DISPLAY") and "QT_QPA_PLATFORM" not in os.environ:
        os.environ["QT_QPA_PLATFORM"] = "xcb"

    app = QApplication(sys.argv)
    app.setApplicationName("Linux Copy Board")
    app.setApplicationDisplayName("Linux Copy Board")
    app.setQuitOnLastWindowClosed(False)
    # Load bundled Latin and Persian fonts; configure script fallbacks.
    from clipbar.qt import QFontDatabase
    for path in sorted((Path(__file__).resolve().parent.parent / "resources" / "fonts").iterdir()):
        if path.suffix.lower() not in (".ttf", ".otf"):
            continue
        QFontDatabase.addApplicationFont(str(path))
    from clipbar.appearance import configure_font, refresh_theme
    configure_font(app)
    refresh_theme()

    from clipbar.app import ClipBarApp
    controller = ClipBarApp(app)
    controller.launch()

    # Start single-instance IPC server
    start_ipc_server(controller)
    if args.settings:
        controller.open_settings()
    elif not args.background:
        controller.show_panel()

    # Clean signal handling
    signal.signal(signal.SIGINT, lambda *_: controller.quit())
    signal.signal(signal.SIGTERM, lambda *_: controller.quit())

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
