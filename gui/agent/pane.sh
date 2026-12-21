#!/data/data/com.termux/files/usr/bin/bash
# Foreground launcher used inside the tmux sessions created by ctl.sh.
# tmux pipe-pane captures the PTY (including console echoes) into a log file.
set -eu

ROLE="${1:-}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RT="${CMANGOS_RUNTIME_DIR:-$(cd "$SCRIPT_DIR/.." && pwd)}"
INST="${CMANGOS_INSTALL_DIR:-$HOME/eluna-build/install-termux}"
LOGS="$RT/logs"

case "$ROLE" in
    realmd) LOG="$LOGS/realmd-console.log" ;;
    mangosd) LOG="$LOGS/mangosd-console.log" ;;
    *) echo "unknown role: $ROLE" >&2; exit 2 ;;
esac

export LD_LIBRARY_PATH="$INST/lib:$PREFIX/lib/aarch64-linux-android:$PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
cd "$INST/bin"

if [ -n "${TMUX_PANE:-}" ] && command -v tmux >/dev/null 2>&1; then
    tmux pipe-pane -t "$TMUX_PANE" -o "exec cat >> '$LOG'"
else
    exec >> "$LOG" 2>&1
fi

if [ "$ROLE" = "realmd" ]; then
    exec "$INST/bin/realmd" -c "$INST/etc/realmd.conf"
else
    exec "$INST/bin/mangosd" -c "$INST/etc/mangosd.conf"
fi
