# Linux Copy Board

A local-first clipboard manager for Linux with six selectable color themes, unlimited text history, an editor, multilingual search, and optional cross-device clipboard sharing.

Maintained by [@hosseinzamaninasab](https://github.com/hosseinzamaninasab). This community edition is a modified derivative of [ClipBar](https://github.com/SajjadMohabati/clipbar) 1.0.1 by Sajjad Mohabati (MIT). It retains compatibility with ClipBar's local data and encrypted vault. See [LICENSE](LICENSE) and [THIRD_PARTY.md](THIRD_PARTY.md).

![Linux Copy Board](docs/board.png)

## Features

- **No application-imposed text-length or history-count cap.** Unlimited retention is a configurable option (0 in Settings → History). Actual memory and disk capacity still matter; the existing 50 MB image safety cap remains. History is progressively rendered in batches rather than loading every widget at once.
- **Super+V** opens the board globally on supported Linux desktop sessions. Minimize, maximize/restore, close-to-tray, click-away minimize, tray icon, and optional start at login. Clipboard capture continues in the background while the board is minimized.
- **Appearance:** Emerald & Gold, Terracotta, Neon Circuit, Amber Orange, Midnight Ocean and Velvet Plum; live theme switching in Settings → General. English uses Times New Roman if installed, otherwise Liberation Serif (open, metrically compatible). Persian uses the bundled Vazirmatn fallback. Proprietary fonts are not redistributed.
- **Edit and reuse:** double-click/edit or F2, select and copy any part of a clip, find and replace, plain-text editing, pins, saved snippets, text transforms, JSON formatting, URL encoding, Persian normalization and digit conversions.
- **Multilingual search:** Persian/Arabic letter normalization, half-space and numeric variants, German casefolding, titles and file names. Locked entries are searchable by title only.
- **Local privacy:** optional draft recovery remains off by default. Best-effort recognition of common secrets, visible pause control, local AES-GCM vault, ordered atomic history saves. Never treat secret detection as foolproof; pause capture for sensitive work.
- **Device sync:** optional KDE Connect bridge on the same trusted network. Incoming text from a paired device arrives on Linux's system clipboard and is captured normally; copying locally makes text available to paired devices when KDE Connect's clipboard plugin is enabled. No separate mobile app, no new relay server, no automatic pairing. Android 10+ uses **Send Clipboard** from KDE Connect; iOS clipboard support is limited. Other systems depend on their KDE Connect implementation. This syncs the **current text clipboard**, not an entire history or binary images.
- **Encrypted portable archive:** explicitly export eligible saved/pinned text into an authenticated encrypted `.lcb` file. Transfer with [LocalSend](https://github.com/localsend/localsend) or USB, then import into another Linux Copy Board installation. Duplicates and recognized secrets are skipped; locked items, binaries and files are omitted. The passphrase is never stored. The portable transfer safety limit is 128 MiB, separate from history limits.

## Install on Linux Mint, Ubuntu or Debian

```sh
sudo apt install python3 python3-pyqt6 python3-pyqt6.qtsvg python3-cryptography xdotool python3-pynput
bash install.sh --autostart
```

The install script is user-local (no sudo required after dependencies). It installs to `~/.local/opt/linux-copy-board`, adds `~/.local/bin/linux-copy-board`, and creates the application launcher. `--autostart` explicitly opts into background monitoring at login; omit it if you do not want that. Previous ClipBar startup preference is preserved. Use `--unlimited --super-v` to migrate existing settings to unlimited text-history retention and the Super+V shortcut after a local backup. New installations default to unlimited retention and Super+V. The original system ClipBar package remains installed. Quit existing ClipBar before opening Linux Copy Board; both use a compatible single-instance socket.

```sh
~/.local/bin/linux-copy-board --version
~/.local/bin/linux-copy-board --toggle
~/.local/bin/linux-copy-board --background
~/.local/bin/linux-copy-board --quit
```

If a desktop reserves Super+V or a global shortcut backend is unavailable, assign your desktop's custom shortcut to `~/.local/bin/linux-copy-board --toggle`. X11 is the primary tested target. On Wayland, background clipboard and global shortcuts depend on compositor restrictions; no security restrictions are bypassed. For OCR install `tesseract-ocr` plus desired language packs. Optional draft recovery uses AT-SPI and can read non-password text fields when enabled. Do not enable it unless you understand what it captures.

### Device sync setup

1. Install [KDE Connect](https://kdeconnect.kde.org/download.html) on the Linux computer and each device you want to share with. The desktop package is commonly available as `kdeconnect` on Debian-based distributions.
2. In Linux Copy Board → Settings → Device sync, click **Open pairing**. Pair **only** devices you trust using the KDE Connect application and enable its clipboard plugin. Disable other unneeded plugins. This does not change firewall rules or permissions.
3. Copy a harmless sample on each device. On Android 10+, use KDE Connect's Send Clipboard action to transmit it to Linux. Review the [platform-specific instructions](https://userbase.kde.org/KDEConnect#Clipboard). The Linux board should capture incoming text if capture is active. The board does not control KDE Connect's independent clipboard-sharing behavior; disable its plugin before handling sensitive text.

The integration is implemented via the existing KDE Connect local application, not a bespoke network protocol. Pairing and end-to-end remote device tests require your own paired devices; only local status handling is covered by automated tests.

## Screenshots

![Terracotta theme](docs/terracotta.png) ![Neon Circuit theme](docs/neon.png)

![About](docs/about.png)

![Editor](docs/editor.png)
![Device sync](docs/sync.png)

## Development and verification

Python 3.10+ and Qt 6 are recommended. Dependencies: `PyQt6`, `cryptography`; optional `pynput`, `xdotool`, Tesseract, and KDE Connect. Run the isolated smoke test using only synthetic data:

```sh
python3 -m pip install -r requirements.txt
QT_QPA_PLATFORM=offscreen PYTHONPATH=. python3 tests/smoke.py
```

Tests exercise >4 MB clips, >2,000 retained clips, no age pruning in unlimited mode, ordered saves, Unicode search, vault-compatible data, privacy filters, encrypted archives, pagination, minimize/restore, selection copying and editing. Actual desktop global-key delivery and pairing are OS-dependent.

## Back up and roll back

The installer backs up existing local ClipBar configuration/history and any launcher entries privately on the device. It never uploads clipboard contents. After quitting Linux Copy Board, run `bash rollback.sh` from the same extracted package to restore the previous launcher metadata. History files are not reverted or removed. Manage retention in Settings; unlimited history can consume disk space and may contain private content.

## Inspirations

Features were designed after reviewing [CopyQ](https://github.com/hluk/CopyQ) (editing, selection, privacy), [LocalSend](https://github.com/localsend/localsend) (cross-platform local transport patterns), and [KDE Connect](https://invent.kde.org/network/kdeconnect-kde) (authenticated device pairing and shared clipboard). No code from these projects was incorporated; KDE Connect and LocalSend are separately installed tools.
