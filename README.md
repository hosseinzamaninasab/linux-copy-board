# Linux Copy Board

A local-first clipboard manager for Linux. Keep and search previous copies, edit or reuse text without reopening the original app, and optionally share the current text clipboard with trusted devices.

![Linux Copy Board](docs/board.png)

## Install and run

The latest packaged release is [v2.1.1](https://github.com/hosseinzamaninasab/linux-copy-board/releases/tag/v2.1.1). On Linux Mint, Ubuntu or Debian:

```sh
sudo apt install curl python3 python3-pyqt6 python3-pyqt6.qtsvg python3-cryptography xdotool python3-pynput
curl -fLO https://github.com/hosseinzamaninasab/linux-copy-board/releases/download/v2.1.1/Linux-Copy-Board-v2.1.1.tar.gz
tar -xzf Linux-Copy-Board-v2.1.1.tar.gz
cd linux-copy-board
bash install.sh --autostart
~/.local/bin/linux-copy-board --toggle
```

The installer is user-local and backs up existing ClipBar data and launchers. Omit `--autostart` to avoid enabling capture at login; an existing startup preference is preserved. Quit ClipBar before starting Linux Copy Board. For an existing installation, `--unlimited --super-v` changes the retention and shortcut preferences after backup.

X11 is the primary tested environment. On Wayland, clipboard capture and shortcuts depend on the compositor. If Super+V is reserved, create a desktop shortcut for `~/.local/bin/linux-copy-board --toggle`.

## Features

- Configurable unlimited text history and retention (0 in Settings → History), with incremental loading. Images retain a 50 MB safety limit; storage is still finite.
- Super+V, background capture, tray controls, minimize/maximize and click-away minimize.
- Six color themes, bundled Inter and Vazirmatn fonts.
- Search in multiple languages, pins, saved snippets, partial selection, editing and text transforms.
- Local encrypted vault, capture pause and best-effort secret detection.
- Optional current-text sync through KDE Connect and encrypted portable saved/pinned text archives.

Changes on `main` that are not yet in v2.1.1 are listed under [Unreleased](CHANGELOG.md): Unicode payment-card filtering and preserving file URL clipboard data when restoring file selections.

## How to use

1. Copy some text in any application, then press **Super+V** to open the board.
2. Search or select an entry; **Enter** pastes it, **Alt+Enter** copies it without pasting.
3. Press **F2** to edit the selected clip, or select and copy only the text you need.
4. Open Settings → General for themes and startup; Settings → History for retention.
5. Pause capture before working with sensitive data. Secret detection is not guaranteed. Optional draft recovery is off by default; enabling it can read non-password text fields.

For cross-device text, install [KDE Connect](https://kdeconnect.kde.org/download.html) separately, pair trusted devices via Settings → Device sync → Open pairing, and enable its clipboard plugin. Android 10+ uses **Send Clipboard**; iOS support is limited. The integration does not sync full history or binary files, and paired-device transfer has not been verified by the automated tests. Disable the independent KDE Connect clipboard plugin before handling sensitive text.

Encrypted archive transfer is available in Device sync for eligible saved/pinned text only (128 MiB transfer limit). Keep the passphrase separately. Locked entries, files, binaries and recognized secrets are excluded.

![Terracotta theme](docs/terracotta.png) ![Neon Circuit theme](docs/neon.png)

## Contribute

Clone the project and run the smoke tests with synthetic data (Python 3.10+ and Qt 6 recommended; install `python3-venv` if needed):

```sh
git clone https://github.com/hosseinzamaninasab/linux-copy-board.git
cd linux-copy-board
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
QT_QPA_PLATFORM=offscreen PYTHONPATH=. python tests/smoke.py
```

Report reproducible bugs with your distribution and X11/Wayland session. Pull requests are welcome: keep changes focused, add a relevant test and never include real clipboard contents or secrets. See [changelog](CHANGELOG.md) for recent changes.

To restore the previous launcher metadata, quit Linux Copy Board and run `bash rollback.sh` from the extracted package. History is not deleted or rolled back.

## Credits and license

Maintained by [@hosseinzamaninasab](https://github.com/hosseinzamaninasab). Modified derivative of [ClipBar](https://github.com/SajjadMohabati/clipbar) 1.0.1 by Sajjad Mohabati, retaining local data and vault compatibility. Licensed under [MIT](LICENSE); see [third-party notices](THIRD_PARTY.md) for fonts and dependencies. Inspired by [CopyQ](https://github.com/hluk/CopyQ), [LocalSend](https://github.com/localsend/localsend) and KDE Connect; no code from those three projects is incorporated.
