#!/usr/bin/env bash
set -euo pipefail
umask 077
AUTOSTART_REQUEST=no; UNLIMITED_REQUEST=no; SUPER_REQUEST=no
for arg in "$@"; do
 case "$arg" in --autostart) AUTOSTART_REQUEST=yes;; --unlimited) UNLIMITED_REQUEST=yes;; --super-v) SUPER_REQUEST=yes;; *) printf 'Unknown option: %s\n' "$arg" >&2; exit 2;; esac
done
HERE="$(cd -- "$(dirname -- "$0")" && pwd)"
ROOT="$HOME/.local/opt/linux-copy-board"
BIN="$HOME/.local/bin/linux-copy-board"
DESKTOP="${XDG_DATA_HOME:-$HOME/.local/share}/applications/clipbar.desktop"
AUTOSTART="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/clipbar.desktop"
BACKUPS="${XDG_DATA_HOME:-$HOME/.local/share}/linux-copy-board-backups"
/usr/bin/python3 - <<'PY'
import PyQt6,cryptography
PY
stamp="$(date +%Y%m%d-%H%M%S)-$$"
backup="$BACKUPS/$stamp"
mkdir -p "$backup" "$(dirname "$ROOT")" "$(dirname "$BIN")" "$(dirname "$DESKTOP")"
chmod 700 "$BACKUPS" "$backup"
# Only this edition's own files and local ClipBar launcher are eligible for replacement.
for kind in desktop autostart launcher; do
 case "$kind" in desktop) path="$DESKTOP";; autostart) path="$AUTOSTART";; launcher) path="$BIN";; esac
 if [[ -e "$path" ]]; then cp -a -- "$path" "$backup/$kind.original"; fi
done
# Preserve a local snapshot without inspecting the clipboard history or its contents.
for spec in "${XDG_CONFIG_HOME:-$HOME/.config}/clipbar" "${XDG_DATA_HOME:-$HOME/.local/share}/clipbar"; do
 if [[ -d "$spec" ]]; then
   case "$spec" in "${XDG_CONFIG_HOME:-$HOME/.config}"/*) folder=config;; *) folder=data;; esac
   mkdir -p "$backup/$folder"; chmod 700 "$backup/$folder"
   cp -a -- "$spec" "$backup/$folder/"
 fi
done
stage="$(mktemp -d "$(dirname "$ROOT")/.linux-copy-board-stage.XXXXXX")"
cp -a -- "$HERE/clipbar" "$HERE/resources" "$HERE/LICENSE" "$HERE/README.md" "$stage/"
find "$stage" -type d -name __pycache__ -exec rm -rf {} +
if [[ -e "$ROOT" ]]; then mv -- "$ROOT" "$backup/personal-edition.original"; fi
mv -- "$stage" "$ROOT"
cat > "$BIN.tmp" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
ROOT="$HOME/.local/opt/linux-copy-board"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
exec /usr/bin/python3 -m clipbar.main "$@"
EOF
chmod 755 "$BIN.tmp"; mv -f -- "$BIN.tmp" "$BIN"
cat > "$DESKTOP.tmp" <<EOF
[Desktop Entry]
Type=Application
Name=Linux Copy Board
Comment=Personal clipboard manager for Linux
Exec="$BIN"
Icon=$ROOT/resources/clipbar.svg
Terminal=false
Categories=Utility;
StartupNotify=false
EOF
chmod 644 "$DESKTOP.tmp"; mv -f -- "$DESKTOP.tmp" "$DESKTOP"
# Keep a prior startup preference if it was already set; do not enable startup anew.
if [[ -f "$AUTOSTART" ]] && grep -Eq '^Exec=(/usr/bin/)?clipbar([[:space:]]|$)|^Exec=.*(zoro-clipbar|linux-copy-board)' "$AUTOSTART"; then
 /usr/bin/python3 - "$AUTOSTART" "$BIN" "$ROOT/resources/clipbar.svg" <<'PY'
import pathlib,sys,re
p=pathlib.Path(sys.argv[1]);s=p.read_text();s=re.sub(r'^Exec=.*$',lambda m:'Exec="'+sys.argv[2]+'" --background',s,flags=re.M);s=re.sub(r'^Name=.*$', 'Name=Linux Copy Board',s,flags=re.M);s=re.sub(r'^Icon=.*$',lambda m:'Icon='+sys.argv[3],s,flags=re.M);t=p.with_suffix('.tmp');t.write_text(s);t.chmod(0o644);t.replace(p)
PY
fi
if [[ "$AUTOSTART_REQUEST" == yes ]]; then
 mkdir -p "$(dirname "$AUTOSTART")"
 cat > "$AUTOSTART.tmp" <<EOF
[Desktop Entry]
Type=Application
Name=Linux Copy Board
Exec="$BIN" --background
Icon=$ROOT/resources/clipbar.svg
Terminal=false
X-GNOME-Autostart-enabled=true
EOF
 chmod 644 "$AUTOSTART.tmp"; mv -f -- "$AUTOSTART.tmp" "$AUTOSTART"
fi
if [[ "$UNLIMITED_REQUEST" == yes || "$SUPER_REQUEST" == yes ]]; then
 /usr/bin/python3 - "${XDG_CONFIG_HOME:-$HOME/.config}/clipbar/settings.json" "$UNLIMITED_REQUEST" "$SUPER_REQUEST" <<'PY_PREFS'
import json,sys,pathlib,os
p=pathlib.Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True)
x=json.loads(p.read_text()) if p.exists() else {}
if not isinstance(x,dict):raise SystemExit('Existing settings are invalid, not overwritten.')
if sys.argv[2]=='yes':x.update(clearAfterDays=0,clearAfterCount=0)
if sys.argv[3]=='yes':x['shortcut']='Super+V'
t=p.with_suffix('.tmp');t.write_text(json.dumps(x,indent=2));t.chmod(0o600);t.replace(p)
PY_PREFS
fi
printf '%s\n' "$backup" > "$ROOT/backup-location.txt"
"$BIN" --version
printf 'Installed Linux Copy Board. Original system package remains installed.\nLocal backup: %s\n' "$backup"
