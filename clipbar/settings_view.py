"""Settings window matching SettingsView.swift."""

from __future__ import annotations
from clipbar.appearance import apply_style, THEMES, refresh_theme
from clipbar import __version__, __author__, __repository__
import os
import subprocess
from pathlib import Path
from typing import Optional

from clipbar.clipboard import Clipboard
from clipbar.qt import (
    QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QStackedLayout, QCheckBox, QSpinBox,
    QComboBox, QPushButton, QDialog, QLineEdit, Qt, QIcon, QSize, QFileDialog, QInputDialog, QMessageBox
)
from clipbar.settings import Settings, get_config_dir, get_data_dir
from clipbar.store import ClipStore, ClipItem
from clipbar import sync_bridge, portable_archive
import shutil
from clipbar.styles import CLIPBAR_QSS, get_icon, switch_qss, tile_icon


def is_autostart_enabled() -> bool:
    desktop_file = Path.home() / ".config" / "autostart" / "clipbar.desktop"
    return desktop_file.exists()


def set_autostart(enabled: bool) -> None:
    autostart_dir = Path.home() / ".config" / "autostart"
    autostart_dir.mkdir(parents=True, exist_ok=True)
    desktop_file = autostart_dir / "clipbar.desktop"
    if enabled:
        launcher = str(Path.home() / ".local" / "bin" / "linux-copy-board")
        icon = str(Path.home() / ".local" / "opt" / "linux-copy-board" / "resources" / "clipbar.svg")
        content = f"""[Desktop Entry]
Type=Application
Name=Linux Copy Board
Comment=Local-first clipboard history for Linux
Exec="{launcher}" --background
Icon={icon}
Terminal=false
Categories=Utility;
X-GNOME-Autostart-enabled=true
"""
        try:
            with open(desktop_file, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception:
            pass
    else:
        if desktop_file.exists():
            try:
                desktop_file.unlink()
            except Exception:
                pass


class SettingsView(QMainWindow):
    """Full preferences window with sidebar navigation matching SettingsView.swift."""

    # Same symbols and colors as the Mac settings sidebar.
    PANES = {
        "General": ("gear", "#8e8e93"),
        "Pasting": ("paste", "#54a978"),
        "Screenshots": ("camera", "#bf5af2"),
        "Drafts": ("drafts", "#30d158"),
        "Privacy": ("hand", "#5e5ce6"),
        "History": ("clock_arrow", "#d6b367"),
        "Sync": ("link", "#427d57"),
        "About": ("info", "#40c8e0"),
    }

    PANE_TITLES = {"General":"General", "Pasting":"Pasting", "Screenshots":"Screenshots", "Drafts":"Drafts", "Privacy":"Privacy", "History":"History", "Sync":"Device sync", "About":"About"}
    PANE_SUBTITLES = {"General":"Startup, global shortcut and window behavior.", "Pasting":"Send text into your previously active application.", "Screenshots":"Capture screenshots into clipboard history.", "Drafts":"Optional local recovery for text typed in other applications.", "Privacy":"Avoid saving known passwords, API keys and secrets.", "History":"Set optional retention limits; zero means unlimited.", "Sync":"Pair trusted devices or transfer encrypted text snippets."}

    def __init__(self, store: ClipStore, parent=None):
        super().__init__(parent)
        self.store = store
        self.settings = Settings.shared()

        self.setWindowTitle("Settings")
        self.resize(720, 520)
        apply_style(self, CLIPBAR_QSS + switch_qss() + "QLabel { color: #e0e9df; }"
            "QSpinBox, QComboBox { background: #25382e; color: #f4f7ef;"
            " border: 1px solid #4b725b; border-radius: 7px; padding: 4px 8px; min-width: 70px; }"
            "QComboBox QAbstractItemView { background: #1a2821; color: #f4f7ef; selection-background-color: #54a978; }")

        self._init_ui()

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Left Sidebar
        sidebar = QFrame()
        sidebar.setFixedWidth(200)
        sidebar.setObjectName("SettingsSidebar")
        apply_style(sidebar,
            "QFrame#SettingsSidebar { background: #131e1a; border-right: 1px solid #2c493a; }"
        )
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(10, 14, 10, 14)
        sb_layout.setSpacing(4)

        self.nav_list = QListWidget()
        apply_style(self.nav_list,
            "QListWidget { background: transparent; border: none; outline: none; }"
            "QListWidget::item { padding: 8px 12px; border-radius: 8px; color: #d0ddd1; font-size: 13px; font-weight: 500; }"
            "QListWidget::item:hover { background: #25382e; color: #f4f7ef; }"
            "QListWidget::item:selected { background: #4b725b; color: #f4f7ef; font-weight: 600; }"
        )

        self.nav_list.setIconSize(QSize(22, 22))
        for title, (icon_name, tint) in self.PANES.items():
            self.nav_list.addItem(QListWidgetItem(tile_icon(icon_name, tint), self.PANE_TITLES.get(title, title)))

        sb_layout.addWidget(self.nav_list)
        main_layout.addWidget(sidebar)

        # 2. Right Content Stack
        self.content_stack = QStackedLayout()
        content_container = QWidget()
        content_container.setObjectName("SettingsContent")
        apply_style(content_container, "QWidget#SettingsContent { background: #101914; }")
        self.content_stack.setContentsMargins(28, 22, 28, 22)
        content_container.setLayout(self.content_stack)

        self.content_stack.addWidget(self._create_general_pane())
        self.content_stack.addWidget(self._create_pasting_pane())
        self.content_stack.addWidget(self._create_screenshots_pane())
        self.content_stack.addWidget(self._create_drafts_pane())
        self.content_stack.addWidget(self._create_privacy_pane())
        self.content_stack.addWidget(self._create_history_pane())
        self.content_stack.addWidget(self._create_sync_pane())
        self.content_stack.addWidget(self._create_about_pane())

        self.nav_list.currentRowChanged.connect(self.content_stack.setCurrentIndex)
        self.nav_list.setCurrentRow(0)

        main_layout.addWidget(content_container, 1)

    # MARK: - Panes

    def _create_general_pane(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(16)

        layout.addWidget(self._pane_header("General", "Startup, appearance and the shortcut that opens Linux Copy Board."))

        # Autostart
        chk_autostart = QCheckBox("Launch at login")
        chk_autostart.setChecked(is_autostart_enabled())
        chk_autostart.toggled.connect(set_autostart)
        layout.addWidget(chk_autostart)

        # Pause
        chk_pause = QCheckBox("Pause clipboard capture")
        chk_pause.setChecked(self.store.paused)
        chk_pause.toggled.connect(lambda c: (setattr(self.store, "paused", c), self.store._notify()))
        layout.addWidget(chk_pause)
        chk_focus = QCheckBox("Minimize when clicking outside the board")
        chk_focus.setChecked(self.settings.minimize_on_focus_loss)
        chk_focus.toggled.connect(lambda c: setattr(self.settings, "minimize_on_focus_loss", c))
        layout.addWidget(chk_focus)

        # Appearance — live preview and persistent preference.
        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("Color theme:"))
        self.theme_combo = QComboBox()
        for key, palette in THEMES.items():
            self.theme_combo.addItem(palette[0], key)
        self.theme_combo.setCurrentIndex(self.theme_combo.findData(self.settings.theme))
        self.theme_combo.currentIndexChanged.connect(self._change_theme)
        theme_row.addWidget(self.theme_combo, 1)
        layout.addLayout(theme_row)

        # Shortcut
        s_box = QFrame()
        s_box.setObjectName("s_boxCard")
        apply_style(s_box, "QFrame#s_boxCard { background: #21332a; border-radius: 8px; padding: 12px; }")
        sb_layout = QHBoxLayout(s_box)
        sb_layout.addWidget(QLabel("Global shortcut:"))
        shortcut_input = QLineEdit(self.settings.shortcut)
        apply_style(shortcut_input, "background: #2c493a; border-radius: 6px; padding: 4px 8px; color: #f4f7ef;")
        shortcut_input.editingFinished.connect(lambda: setattr(self.settings, "shortcut", shortcut_input.text()))
        sb_layout.addWidget(shortcut_input)
        layout.addWidget(s_box)
        hint = QLabel("Super+V is the Windows logo key plus V. Global hotkeys depend on your desktop and display server. If unavailable, use your desktop shortcut settings to launch linux-copy-board --toggle.")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        layout.addStretch()
        return w

    def _change_theme(self, index: int):
        theme = self.theme_combo.itemData(index)
        if theme in THEMES:
            self.settings.theme = theme
            refresh_theme()

    def _create_pasting_pane(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(16)

        layout.addWidget(self._pane_header("Pasting", "Send the chosen item straight into the app you were using."))

        chk_autopaste = QCheckBox("Paste directly into active app")
        chk_autopaste.setChecked(self.settings.auto_paste)
        chk_autopaste.toggled.connect(lambda c: setattr(self.settings, "auto_paste", c))
        layout.addWidget(chk_autopaste)

        # Status box
        status_box = QFrame()
        status_box.setObjectName("status_boxCard")
        apply_style(status_box, "QFrame#status_boxCard { background: #21332a; border-radius: 8px; padding: 12px; }")
        st_layout = QVBoxLayout(status_box)
        can_paste = Clipboard.can_paste()
        st_title = QLabel("Permission / Paste Utility:" + (" ✓ Detected" if can_paste else " ⚠ Tool missing"))
        apply_style(st_title, f"font-weight: 600; color: {'#9cdfad' if can_paste else '#e5bf74'};")
        st_desc = QLabel(
            "Linux Copy Board simulates Ctrl+V to paste automatically into other apps.\n"
            + ("Ready on this system." if can_paste else "Install xdotool (for X11) or wtype/ydotool (for Wayland) to enable direct pasting.")
        )
        apply_style(st_desc, "color: #b4c3b9; font-size: 12px;")
        st_layout.addWidget(st_title)
        st_layout.addWidget(st_desc)
        layout.addWidget(status_box)

        layout.addStretch()
        return w

    def _create_screenshots_pane(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(16)

        layout.addWidget(self._pane_header("Screenshots", "Every screenshot you take lands in your history, ready to paste."))

        chk_capture = QCheckBox("Add screenshots to history")
        chk_capture.setChecked(self.settings.capture_screenshots)
        chk_capture.toggled.connect(lambda c: setattr(self.settings, "capture_screenshots", c))
        layout.addWidget(chk_capture)

        # Linux-only safeguard against duplicate entries: the desktop already
        # puts a screenshot in the system clipboard, so ClipBar re-copying it
        # makes the same picture appear twice.  Off by default on Linux.
        chk_copy = QCheckBox("Also copy screenshots to clipboard")
        chk_copy.setChecked(self.settings.copy_screenshots)
        chk_copy.setToolTip(
            "On Linux the desktop usually copies a screenshot to the clipboard "
            "as soon as you take it. Keep this off to avoid duplicates."
        )
        chk_copy.toggled.connect(lambda c: setattr(self.settings, "copy_screenshots", c))
        layout.addWidget(chk_copy)

        hint = QLabel(
            "💡 Tip: Linux Copy Board watches your default screenshot directory "
            "(~/Pictures/Screenshots) and runs on-device OCR so text in screenshots is searchable.\n"
            "Linux already copies screenshots to the clipboard, so Linux Copy Board only adds them "
            "to your history once — no duplicates."
        )
        hint.setWordWrap(True)
        apply_style(hint, "color: #b4c3b9; font-size: 12px; background: #21332a; border-radius: 8px; padding: 10px;")
        layout.addWidget(hint)

        layout.addStretch()
        return w

    def _create_drafts_pane(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(16)

        layout.addWidget(self._pane_header("Drafts", "Never lose a message you typed: Linux Copy Board keeps a copy while you write."))

        chk_drafts = QCheckBox("Capture typed drafts in other apps")
        chk_drafts.setChecked(self.settings.drafts_enabled)
        chk_drafts.toggled.connect(lambda c: setattr(self.settings, "drafts_enabled", c))
        layout.addWidget(chk_drafts)

        from clipbar.draft_watcher import DraftWatcher
        if not DraftWatcher.is_available():
            missing = QLabel("Drafts needs Linux Accessibility: sudo apt install python3-gi gir1.2-atspi-2.0 at-spi2-core")
            missing.setWordWrap(True)
            missing.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            apply_style(missing, "color: #d6b367; font-size: 11px;")
            layout.addWidget(missing)

        # Min length
        len_row = QHBoxLayout()
        len_row.addWidget(QLabel("Only text longer than:"))
        spin_len = QSpinBox()
        spin_len.setRange(10, 500)
        spin_len.setValue(self.settings.draft_min_length)
        spin_len.valueChanged.connect(lambda v: setattr(self.settings, "draft_min_length", v))
        len_row.addWidget(spin_len)
        len_row.addWidget(QLabel("characters"))
        len_row.addStretch()
        layout.addLayout(len_row)

        # How long and how many, with the same choices and limits as the Mac app
        hours_row = QHBoxLayout()
        hours_row.addWidget(QLabel("Keep drafts for:"))
        combo_hours = QComboBox()
        choices = [1, 3, 6, 12, 24, 72, 168]
        for hours in choices:
            label = (f"{hours} hour" + ("s" if hours > 1 else "")) if hours < 24 else (
                "1 day" if hours == 24 else f"{hours // 24} days")
            combo_hours.addItem(label, hours)
        combo_hours.setCurrentIndex(choices.index(self.settings.draft_hours) if self.settings.draft_hours in choices else 3)
        combo_hours.currentIndexChanged.connect(
            lambda i: setattr(self.settings, "draft_hours", combo_hours.itemData(i)))
        hours_row.addWidget(combo_hours)
        hours_row.addStretch()
        layout.addLayout(hours_row)

        count_row = QHBoxLayout()
        count_row.addWidget(QLabel("Maximum items:"))
        spin_count = QSpinBox()
        spin_count.setRange(1, 50)
        spin_count.setValue(self.settings.draft_count)
        spin_count.valueChanged.connect(lambda v: setattr(self.settings, "draft_count", v))
        count_row.addWidget(spin_count)
        count_row.addWidget(QLabel("drafts"))
        count_row.addStretch()
        layout.addLayout(count_row)

        # Clear drafts button
        btn_clear_d = QPushButton("Clear Drafts")
        apply_style(btn_clear_d, "background: #3e2027; color: #f89191; border-radius: 6px; padding: 6px 12px; max-width: 140px;")
        btn_clear_d.clicked.connect(self.store.clear_drafts)
        layout.addWidget(btn_clear_d)

        desc = QLabel(
            "Linux Copy Board polls the focused text field once a second via AT-SPI2 accessibility.\n"
            "It never records raw keystrokes, never reads password or search fields, and skips terminals,\n"
            "password managers and any app it can't identify, on X11 and Wayland alike.\n"
            "Drafts stay entirely on this machine."
        )
        desc.setWordWrap(True)
        apply_style(desc, "color: #b4c3b9; font-size: 11px;")
        layout.addWidget(desc)

        layout.addStretch()
        return w

    def _create_privacy_pane(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(16)

        layout.addWidget(self._pane_header("Privacy", "Keep passwords and secrets out of your history."))

        chk_sensitive = QCheckBox("Ignore passwords and secret keys")
        chk_sensitive.setChecked(self.settings.skip_sensitive)
        chk_sensitive.toggled.connect(lambda c: setattr(self.settings, "skip_sensitive", c))
        layout.addWidget(chk_sensitive)

        note = QLabel("Local storage only by default. Secret detection is best effort; pause capture for sensitive work.")
        note.setWordWrap(True)
        apply_style(note, "color: #c3d1c5; font-size: 12px; background: #21332a; border-radius: 8px; padding: 10px;")
        layout.addWidget(note)

        layout.addStretch()
        return w

    def _create_history_pane(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(16)

        layout.addWidget(self._pane_header("History", "How long items are kept, and how many."))

        # Keep days
        d_row = QHBoxLayout()
        d_row.addWidget(QLabel("Keep for:"))
        spin_days = QSpinBox()
        spin_days.setRange(0, 36500)
        spin_days.setSpecialValueText("Unlimited")
        spin_days.setValue(self.settings.keep_days)
        spin_days.valueChanged.connect(lambda v: setattr(self.settings, "keep_days", v))
        d_row.addWidget(spin_days)
        d_row.addWidget(QLabel("days"))
        d_row.addStretch()
        layout.addLayout(d_row)

        # Max count
        c_row = QHBoxLayout()
        c_row.addWidget(QLabel("Maximum items:"))
        spin_max = QSpinBox()
        spin_max.setRange(0, 2147483647)
        spin_max.setSpecialValueText("Unlimited")
        spin_max.setSingleStep(50)
        spin_max.setValue(self.settings.max_items)
        spin_max.valueChanged.connect(lambda v: setattr(self.settings, "max_items", v))
        c_row.addWidget(spin_max)
        c_row.addWidget(QLabel("items"))
        c_row.addStretch()
        layout.addLayout(c_row)

        chk_clean_pinned = QCheckBox("Include pinned items when applying retention limits")
        chk_clean_pinned.setChecked(self.settings.clean_pinned)
        chk_clean_pinned.toggled.connect(lambda c: setattr(self.settings, "clean_pinned", c))
        layout.addWidget(chk_clean_pinned)

        btn_clear_h = QPushButton("Clear History…")
        apply_style(btn_clear_h, "background: #3e2027; color: #f89191; border-radius: 6px; padding: 6px 12px; max-width: 140px;")
        btn_clear_h.clicked.connect(lambda: self.store.clear(including_pinned=False) if QMessageBox.question(self, "Clear history?", "Unpinned clipboard history will be deleted. Saved and pinned clips are retained.") == QMessageBox.StandardButton.Yes else None)
        layout.addWidget(btn_clear_h)

        layout.addStretch()
        return w

    def _create_sync_pane(self) -> QWidget:
        w = QWidget(); layout = QVBoxLayout(w); layout.setSpacing(12)
        layout.addWidget(self._pane_header("Sync", ""))
        description = QLabel("Optional KDE Connect integration links the system clipboard to paired Android, Linux, Windows and macOS devices. On Android 10+, use Send Clipboard in KDE Connect to push text to the PC. This is live text clipboard sharing, not full history replication.")
        description.setWordWrap(True); layout.addWidget(description)
        self.sync_status = QLabel("Click Check devices to inspect the local KDE Connect service.")
        self.sync_status.setWordWrap(True); self.sync_status.setTextFormat(Qt.TextFormat.PlainText); layout.addWidget(self.sync_status)
        row=QHBoxLayout()
        for label, fn in [("Check devices", self._check_devices), ("Open pairing", self._open_pairing), ("Get KDE Connect",lambda: subprocess.Popen(["xdg-open",sync_bridge.DOWNLOAD_URL]))]:
            b=QPushButton(label); b.setProperty("class","StandardButton"); b.clicked.connect(fn); row.addWidget(b)
        layout.addLayout(row)
        warning=QLabel("Pair only trusted devices. Clipboard transfer is controlled by KDE Connect; pausing this board only pauses local history, not KDE Connect. Disable other unneeded KDE Connect plugins. Nothing is paired or shared automatically by this app.")
        warning.setWordWrap(True); apply_style(warning, "color:#e5bf74;font-size:12px;"); layout.addWidget(warning)
        cap=QLabel("Encrypted portable text archive");apply_style(cap, "font-weight:700;color:#eaca84;");layout.addWidget(cap)
        detail=QLabel("Export unlocked, non-secret saved and pinned text to an authenticated encrypted .lcb file. Transfer with LocalSend or a USB drive, then import into another Linux Copy Board. Images, files, locked items and recognized secrets are omitted; the passphrase is never stored.")
        detail.setWordWrap(True);layout.addWidget(detail)
        row2=QHBoxLayout(); export=QPushButton("Export encrypted archive"); export.setProperty("class","StandardButton"); export.clicked.connect(self._export_archive); row2.addWidget(export)
        imp=QPushButton("Import archive");imp.setProperty("class","StandardButton");imp.clicked.connect(self._import_archive);row2.addWidget(imp);layout.addLayout(row2);layout.addStretch();return w

    def _check_devices(self):
        # Bounded local command; does not pair or transmit clipboard data.
        ok, message=sync_bridge.status();self.sync_status.setText(message)

    def _open_pairing(self):
        if not sync_bridge.open_pairing(): self.sync_status.setText("Install KDE Connect, then open its app to pair manually.")

    def _export_archive(self):
        clips=[];seen=set()
        for item in self.store.saved+[x for x in self.store.items if x.pinned]:
            if item.is_locked or item.image or item.files or not item.text or Clipboard.looks_sensitive(item.text):continue
            pair=(item.title or "",item.text)
            if pair not in seen:seen.add(pair);clips.append({"title":pair[0],"text":pair[1]})
        if not clips: QMessageBox.information(self,"Export","No eligible text clips.");return
        if QMessageBox.question(self,"Export encrypted text",f"Export {len(clips)} unlocked saved/pinned text clips? Secret detection is best effort. Use a strong passphrase.")!=QMessageBox.StandardButton.Yes:return
        password,ok=QInputDialog.getText(self,"Archive passphrase","At least 10 characters; save this separately.",QLineEdit.EchoMode.Password)
        if not ok:return
        again,ok=QInputDialog.getText(self,"Confirm passphrase","Repeat passphrase",QLineEdit.EchoMode.Password)
        if not ok or password!=again:QMessageBox.warning(self,"Export","Passphrases did not match.");return
        path,_=QFileDialog.getSaveFileName(self,"Export encrypted archive","clipboard.lcb","Linux Copy Board archives (*.lcb)")
        if not path:return
        try:
            data=portable_archive.encrypted_archive(clips,password)
            dest=Path(path);temp=dest.with_name(dest.name+".tmp")
            with open(temp,"xb") as fp: os.chmod(temp,0o600);fp.write(data)
            temp.replace(dest)
            QMessageBox.information(self,"Export",f"Encrypted {len(clips)} text clips. Share the file using a trusted transport.")
        except Exception as exc: QMessageBox.warning(self,"Export",str(exc))

    def _import_archive(self):
        path,_=QFileDialog.getOpenFileName(self,"Import encrypted archive","","Linux Copy Board archives (*.lcb)")
        if not path:return
        password,ok=QInputDialog.getText(self,"Archive passphrase","Passphrase",QLineEdit.EchoMode.Password)
        if not ok:return
        try:
            p=Path(path)
            if p.stat().st_size>portable_archive.MAX_IMPORT_BYTES:raise ValueError("Archive exceeds 128 MiB transfer limit.")
            items=portable_archive.read_archive(p.read_bytes(),password)
        except Exception: QMessageBox.warning(self,"Import","Archive is invalid, damaged, or the passphrase is incorrect.");return
        if QMessageBox.question(self,"Import text",f"Add up to {len(items)} text snippets to Saved? Existing data will not be overwritten.")!=QMessageBox.StandardButton.Yes:return
        seen={(it.title or "",it.text) for it in self.store.saved if not it.is_locked};added=[]
        for item in items:
            pair=(item['title'],item['text'])
            if not pair[1] or pair in seen or Clipboard.looks_sensitive(pair[1]):continue
            seen.add(pair);added.append(ClipItem(title=pair[0] or None,text=pair[1]))
        self.store.saved=added+self.store.saved;self.store._notify();self.store.save(wait=True)
        QMessageBox.information(self,"Import",f"Added {len(added)} text snippets; duplicates and known secrets skipped.")

    def _create_about_pane(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)

        icon_lbl = QLabel()
        app_icon = Path(__file__).resolve().parent.parent / "resources" / "clipbar.png"
        icon_lbl.setPixmap(QIcon(str(app_icon)).pixmap(112, 112))
        layout.addWidget(icon_lbl)

        title = QLabel("Linux Copy Board")
        apply_style(title, "font-size: 24px; font-weight: 700; color: #f4f7ef;")
        layout.addWidget(title)

        ver = QLabel(f"Version {__version__} · Linux")
        apply_style(ver, "color: #adbaaf; font-size: 13px;")
        layout.addWidget(ver)

        desc = QLabel("Local-first clipboard manager with multilingual search, text tools, and optional device sync.")
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        apply_style(desc, "color: #d0ddd1; font-size: 13px;")
        layout.addWidget(desc)

        author = QLabel(f"Maintainer: {__author__} · MIT License")
        apply_style(author, "color: #8ba395; font-size: 11px;")
        layout.addWidget(author)

        contributor = QLabel("Derived from ClipBar by Sajjad Mohabati (MIT)")
        contributor.setWordWrap(True)
        apply_style(contributor, "color: #b4c3b9; font-size: 11px;")
        layout.addWidget(contributor)
        btn_gh = QPushButton("View Linux Copy Board on GitHub")
        apply_style(btn_gh, "background: #345244; color: #f4f7ef; border-radius: 8px; padding: 6px 16px; font-weight: 600;")
        btn_gh.clicked.connect(lambda: subprocess.Popen(["xdg-open", __repository__]))
        layout.addWidget(btn_gh)

        return w

    def _pane_header(self, title: str, subtitle: str) -> QWidget:
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 10)
        row.setSpacing(12)

        icon_name, tint = self.PANES.get(title, ("gear", "#8e8e93"))
        tile = QLabel()
        tile.setPixmap(tile_icon(icon_name, tint, 40).pixmap(40, 40))
        row.addWidget(tile)

        text = QVBoxLayout()
        text.setSpacing(2)
        t = QLabel(self.PANE_TITLES.get(title, title))
        apply_style(t, "font-size: 17px; font-weight: 700; color: #f4f7ef;")
        s = QLabel(self.PANE_SUBTITLES.get(title, subtitle))
        s.setWordWrap(True)
        apply_style(s, "font-size: 12px; color: #b4c3b9;")
        text.addWidget(t)
        text.addWidget(s)
        row.addLayout(text, 1)
        return box
