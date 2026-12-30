"""Run with QT_QPA_PLATFORM=offscreen; all fixtures use an isolated temp home."""
import os,tempfile,sys,json,time
from pathlib import Path
from datetime import datetime,timezone,timedelta
from unittest.mock import patch

root=Path(os.environ.get('LCB_TEST_ROOT',tempfile.mkdtemp(prefix='lcb-test-')))
root.mkdir(parents=True,exist_ok=True)
os.environ['XDG_CONFIG_HOME']=str(root/'config');os.environ['XDG_DATA_HOME']=str(root/'data');os.environ['XDG_CACHE_HOME']=str(root/'cache');os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from clipbar.qt import QApplication,QFont,QFontDatabase,Qt
from clipbar import main_thread, portable_archive, sync_bridge
from clipbar.store import ClipStore,ClipItem,Filter
from clipbar.clip_view import ClipView
from clipbar.editor_view import EditorView
from clipbar.settings_view import SettingsView
from clipbar.settings import Settings
from clipbar.transforms import TextTransform
from clipbar.clipboard import Clipboard
from clipbar.vault import Vault
from clipbar.hotkey import HotKey
app=QApplication([]);main_thread.install()
for f in (Path(__file__).resolve().parents[1]/'resources/fonts').iterdir():
 if f.suffix.lower() in ('.ttf','.otf'): assert QFontDatabase.addApplicationFont(str(f))>=0
from clipbar.appearance import THEMES, configure_font, refresh_theme, render_style
from clipbar import __version__, __author__, __repository__
configure_font(app);refresh_theme()
assert app.font().families()[0] == 'Inter'
assert 'Vazirmatn' in app.font().families()
settings=Settings.shared();assert settings.max_items==0 and settings.keep_days==0 and settings.shortcut=='Super+V';assert not settings.drafts_enabled
assert HotKey._to_pynput_format('Super+V')=='<cmd>+v';assert HotKey._to_keybinder_format('Super+V')=='<Super>v'
# Large text and count retention, including very old clips. No live clipboard or user history read.
large='a' * 4_100_000
s=ClipStore();s.poll_clipboard(text=large);assert len(s.items)==1 and len(s.items[0].text)==len(large)
s.items.extend(ClipItem(text=f'fixture {i}',date=datetime.now(timezone.utc)-timedelta(days=400)) for i in range(2200));s.apply_limits();assert len(s.items)==2201
assert s.save(wait=True);reload=ClipStore();reload.load();assert len(reload.items)==2201 and len(reload.items[0].text)==len(large)
# Latest save wins; writes repeatedly then flushes in order.
reload.items[0].text='first';reload.save();reload.items[0].text='final';assert reload.save(wait=True);s3=ClipStore();s3.load();assert s3.items[0].text=='final'
# Preserve locked search and multilingual input.
s=ClipStore();s.items=[ClipItem(text='ایمنی و بهداشت حرفه‌ای',pinned=True),ClipItem(text='SDS · Acetone · CAS 67-64-1'),ClipItem(text='Guten Tag, Vielen Dank für Ihre Rückmeldung.'),ClipItem(text='https://example.com'),ClipItem(text='۲۵۰'),ClipItem(text='fixture-encrypted',secret=True,title='Locked sample')]+[ClipItem(text=f'Extra clip {i}') for i in range(100)];s.refresh()
for query,expected in [('ايمني','ایمنی'),('بهداشت حرفه ای','بهداشت'),('250','۲۵۰'),('acetone','Acetone'),('RÜCKMELDUNG','Rückmeldung'),('Locked sample','fixture-encrypted')]:
 s.query=query;s.refresh();assert any(expected in x.text for x in s.visible),(query,expected)
s.query='fixture-encrypted';s.refresh();assert not s.visible
assert TextTransform.PERSIAN_CLEAN.apply('كِيفيت Café')=='کیفیت Café'
assert TextTransform.LATIN_DIGITS.apply('۱۲٣')=='123';assert TextTransform.PERSIAN_DIGITS.apply('123')=='۱۲۳';assert TextTransform.BULLET_LINES.apply('a\n\nb')=='• a\n• b'
assert Clipboard.looks_sensitive('gsk_'+'A'*32);assert not Clipboard.looks_sensitive('67-64-1')
# Payment test number (synthetic fixture only): protect Unicode decimal digits
# without crashing on superscripts considered digits by str.isdigit().
card_ascii = '4111 1111 1111 1111'
card_farsi = card_ascii.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
card_arabic = card_ascii.translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))
non_decimal = '1111111111111²'
card_fixtures = (card_ascii, card_farsi, card_arabic, card_farsi.replace(' ', '-'))
assert all(Clipboard.looks_sensitive(value) for value in card_fixtures)
assert not Clipboard.looks_sensitive(non_decimal)
assert not Clipboard.looks_sensitive(card_farsi[:-1] + '۲')  # invalid checksum
capture = ClipStore()
assert settings.skip_sensitive
for value in card_fixtures:
    capture.poll_clipboard(text=value, mime_types=['text/plain'])
assert not capture.items
capture.poll_clipboard(text=non_decimal, mime_types=['text/plain'])
assert [item.text for item in capture.items] == [non_decimal]
assert capture.save(wait=True)
capture_reloaded = ClipStore(); capture_reloaded.load()
assert [item.text for item in capture_reloaded.items] == [non_decimal]
# Re-copy a captured file selection as file URLs, not a string of paths.
file_dir = root / 'file selection'
file_dir.mkdir(exist_ok=True)
file_a = file_dir / 'sample text.txt'
file_b = file_dir / 'نمونه #2.txt'
file_a.write_text('fixture A'); file_b.write_text('fixture B')
selected_files = [str(file_a), str(file_b), str(file_dir)]
file_store = ClipStore()
file_store.poll_clipboard(files=selected_files, mime_types=['text/uri-list'])
assert len(file_store.items) == 1 and file_store.items[0].kind == 'files'
file_store.copy(file_store.items[0])
file_mime = app.clipboard().mimeData()
assert file_mime.hasUrls(), 'Re-copied files lost their clipboard URLs'
assert [url.toLocalFile() for url in file_mime.urls()] == selected_files
assert bytes(file_mime.data('x-special/gnome-copied-files')).splitlines() == [b'copy'] + [bytes(url.toEncoded()) for url in file_mime.urls()]
assert file_mime.text() == '\n'.join(selected_files)
file_store.poll_clipboard(text=file_mime.text(), files=[url.toLocalFile() for url in file_mime.urls()], mime_types=list(file_mime.formats()))
assert len(file_store.items) == 1 and file_store.items[0].kind == 'files'
assert file_store.save(wait=True)
file_store.copy(ClipItem(text='ordinary fixture text'))
assert app.clipboard().text() == 'ordinary fixture text' and not app.clipboard().mimeData().hasUrls()
# Export/import authentication and wrong password/tamper rejection.
data=[{'title':'test','text':'fixture text'}];enc=portable_archive.encrypted_archive(data,'FixtureOnly-2026!');assert b'fixture text' not in enc;assert portable_archive.read_archive(enc,'FixtureOnly-2026!')==data
for bad,passphrase in [(enc,'WrongFixture-2026!'),(enc[:-1]+bytes([enc[-1]^1]),'FixtureOnly-2026!')]:
 try: portable_archive.read_archive(bad,passphrase)
 except Exception: pass
 else: raise AssertionError('tamper/password accepted')
with patch('clipbar.sync_bridge.shutil.which',return_value=None):assert not sync_bridge.status()[0] and not sync_bridge.open_pairing()
# Render actual widgets, using dummy contents only.
s.query='';s.refresh();panel=ClipView(s,lambda *_:None,lambda *_:None,lambda:None,lambda:None);panel.show();app.processEvents();panel.grab().save(str(root/'board.png'))
assert len(panel.filter_buttons)==6 and panel._render_limit==50
panel._load_more();assert panel._render_limit==100
panel.btn_paused.click();assert s.paused and panel.btn_paused.text()=='Paused';panel.btn_paused.click();assert not s.paused
panel.search_input.setText('acetone');app.processEvents();assert len(s.visible)==1 and 'Acetone' in s.visible[0].text
panel._set_mode('saved');app.processEvents();assert not panel.filter_bar.isVisible() and panel.btn_templates.isVisible()
from clipbar.personal_snippets import SNIPPETS
panel._add_template(*SNIPPETS[0]);panel._add_template(*SNIPPETS[0]);assert len(s.saved)==1;assert s.save(wait=True)
panel._set_mode('history');panel.showNormal();app.processEvents();panel.btn_maximize.click();app.processEvents();assert panel.isMaximized();panel.btn_maximize.click();app.processEvents();assert not panel.isMaximized();panel.btn_minimize.click();app.processEvents();assert panel.isMinimized();panel.showNormal();app.processEvents()
with patch.object(panel,'isActiveWindow',return_value=False), patch.object(QApplication,'activeWindow',return_value=None), patch.object(QApplication,'activeModalWidget',return_value=None), patch.object(QApplication,'activePopupWidget',return_value=None):
 panel._minimize_when_inactive();assert panel.isMinimized()
 panel.showNormal()
 settings.minimize_on_focus_loss=False;panel._minimize_when_inactive();assert not panel.isMinimized();settings.minimize_on_focus_loss=True
settingsview=SettingsView(s);settingsview.show();app.processEvents();idx=list(settingsview.PANES).index('Sync');settingsview.nav_list.setCurrentRow(idx);app.processEvents();settingsview.grab().save(str(root/'sync.png'))
editor=EditorView(s,ClipItem(text='First line\nSecond line'),lambda *_:None,lambda:None);editor.show();app.processEvents()
editor.find_input.setText('Second');editor.replace_input.setText('Third');editor._replace_all();assert editor.text_editor.toPlainText()=='First line\nThird line'
cursor=editor.text_editor.textCursor();cursor.setPosition(0);cursor.setPosition(5,cursor.MoveMode.KeepAnchor);editor.text_editor.setTextCursor(cursor);assert editor.btn_copy.text()=='Copy selection';editor._do_copy();assert app.clipboard().text()=='First';editor.grab().save(str(root/'editor.png'))
# Verify all six real palettes, live updates, persisted preferences, and close-to-tray.
from clipbar.qt import QLabel
assert __version__ == '2.1.1' and __author__ == 'Hossein (@hosseinzamaninasab)'
assert __repository__.endswith('/hosseinzamaninasab/linux-copy-board')
def luminance(color):
    c = [int(color[i:i+2],16)/255 for i in (1,3,5)]
    c = [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]
    return sum(a*b for a,b in zip(c,(.2126,.7152,.0722)))
def contrast(a,b):
    v=sorted([luminance(a),luminance(b)])
    return (v[1]+.05)/(v[0]+.05)
settingsview.nav_list.setCurrentRow(0)
for key, palette in THEMES.items():
    _, deep, surface, selection, border, accent, text, muted=palette
    for fg in (text, muted, accent):
        assert min(contrast(fg,bg) for bg in (deep,surface,selection)) >= 4.5, (key,fg,selection)
    settingsview.theme_combo.setCurrentIndex(settingsview.theme_combo.findData(key))
    app.processEvents()
    assert settings.theme == key and Settings().theme == key
    assert panel.container.styleSheet() == render_style(panel.container._lcb_base_style,key)
    assert editor.text_editor.styleSheet() == render_style(editor.text_editor._lcb_base_style,key)
    panel.showNormal();app.processEvents()
    from clipbar.qt import QtCore, QEvent
    QtCore.QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete);app.processEvents()
    panel.list_layout.activate();app.processEvents()
    rows=[panel.list_layout.itemAt(i).widget() for i in range(panel.list_layout.count())]
    rows=[r for r in rows if r is not None]
    assert all(a.geometry().bottom() < b.geometry().top() for a,b in zip(rows,rows[1:])), key
    assert panel.btn_close.geometry().right() <= panel.btn_close.parentWidget().width()
    panel.grab().save(str(root/f'theme-{key}.png'))
    settingsview.grab().save(str(root/f'settings-{key}.png'))
settingsview.nav_list.setCurrentRow(list(settingsview.PANES).index('About'));app.processEvents()
assert any(__author__ in label.text() for label in settingsview.findChildren(QLabel))
settingsview.grab().save(str(root/'about.png'))
# The signal was connected at construction; test with a real callback on a new view.
close_panel=None
def hide_board(): close_panel.hide()
close_panel=ClipView(s,lambda *_:None,lambda *_:None,lambda:None,hide_board)
close_panel.show();close_panel.btn_close.click();assert not close_panel.isVisible() and not s.paused
close_panel.show();assert close_panel.isVisible()
settingsview.theme_combo.setCurrentIndex(settingsview.theme_combo.findData('emerald'));refresh_theme()
assert panel.container.styleSheet() == panel.container._lcb_base_style
print('PASS: six live themes, persisted theme, contrast, About identity, and close control.')
print('PASS: unlimited >4 MB and >2000 clips, age retention, ordered flush, rich search, secret protection, encrypted backup authentication, optional sync status, pagination, minimize/maximize, editing, copy selection, and Qt widgets.')
print('Preview directory:',root)
