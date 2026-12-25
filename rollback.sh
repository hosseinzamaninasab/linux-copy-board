#!/usr/bin/env bash
set -euo pipefail
ROOT="$HOME/.local/opt/linux-copy-board"
BACKUP="$(cat "$ROOT/backup-location.txt")"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
# Restore launcher metadata only; never roll back clipboard data.
for kind in desktop autostart launcher; do
 case "$kind" in desktop) path="$DATA/applications/clipbar.desktop";; autostart) path="$CONFIG/autostart/clipbar.desktop";; launcher) path="$HOME/.local/bin/linux-copy-board";; esac
 if [[ -e "$BACKUP/$kind.original" ]]; then cp -a -- "$BACKUP/$kind.original" "$path";
 elif [[ -e "$path" ]] && [[ "$kind" != autostart || $(grep -c "linux-copy-board" "$path" || true) -gt 0 ]]; then mv -- "$path" "$BACKUP/$kind.personal-disabled"; fi
done
printf 'Restored launcher metadata; original ClipBar remains available in /usr/bin/clipbar. Clipboard data unchanged.\n'
