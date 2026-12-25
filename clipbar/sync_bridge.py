"""Optional KDE Connect bridge; no listener, pairing, credentials, or network code here.

KDE Connect owns device pairing, authenticated transport and the system clipboard.
This app reads the same local clipboard, so incoming remote text enters its history
under the normal capture/privacy rules. Pairing is always done by the user in KDE Connect.
"""
from __future__ import annotations
import shutil, subprocess

DOWNLOAD_URL = 'https://kdeconnect.kde.org/download.html'
GUIDE_URL = 'https://userbase.kde.org/KDEConnect#Clipboard'


def installed() -> bool:
    return shutil.which('kdeconnect-cli') is not None


def status() -> tuple[bool, str]:
    command = shutil.which('kdeconnect-cli')
    if not command:
        return False, 'KDE Connect not installed. Install it to enable device pairing.'
    try:
        result = subprocess.run([command, '--list-available'], check=False, capture_output=True, text=True, timeout=5)
        if result.returncode != 0:
            return False, 'KDE Connect is installed but its local service is unavailable.'
        return True, result.stdout.strip() or 'No available devices. Pair a trusted device first.'
    except (OSError, subprocess.TimeoutExpired):
        return False, 'KDE Connect did not respond.'


def open_pairing() -> bool:
    for binary in ('kdeconnect-app', 'kdeconnect-settings', 'kdeconnect-indicator'):
        path = shutil.which(binary)
        if path:
            try:
                subprocess.Popen([path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
            except OSError:
                pass
    return False
