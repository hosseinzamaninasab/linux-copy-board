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
for f in (Path(__file__).resolve().parents[1]/'resources/fonts').glob('*.ttf'): assert QFontDatabase.addApplicationFont(str(f))>=0
app.setFont(QFont('Vazirmatn',10))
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
print('PASS: unlimited >4 MB and >2000 clips, age retention, ordered flush, rich search, secret protection, encrypted backup authentication, optional sync status, pagination, minimize/maximize, editing, copy selection, and Qt widgets.')
print('Preview directory:',root)
