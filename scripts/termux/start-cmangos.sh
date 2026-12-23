#!/data/data/com.termux/files/usr/bin/bash
# One-command CMaNGOS launcher for Termux.
#
# Starts MariaDB (3306), realmd (3724) and mangosd (8085) through the existing
# runtime control agent. Safe to run repeatedly: ctl.sh skips live services
# and flock prevents two launchers racing each other.
set -u
set -o pipefail

HOME="${HOME:-/data/data/com.termux/files/home}"
RT="${CMANGOS_RUNTIME_DIR:-$HOME/eluna-runtime}"
CTL="$RT/gui/ctl.sh"
LOG="$RT/logs/start-cmangos.log"
LOCK="$RT/run/start-cmangos.lock"

mkdir -p "$RT/run" "$RT/logs"
exec 9>"$LOCK"
if ! flock -n 9; then
    echo "[$(date '+%F %T')] another start-cmangos is already running; skip"
    exit 0
fi

say() {
    printf '[%s] %s\n' "$(date '+%F %T')" "$*"
}

{
    echo
    echo "===== $(date '+%F %T') start-cmangos $* ====="
} | tee -a "$LOG"

if [ ! -x "$CTL" ]; then
    say "ERROR: control script not found or not executable: $CTL" | tee -a "$LOG" >&2
    exit 1
fi

# Keep CPU/WiFi alive while the server starts and runs in the background.
if command -v termux-wake-lock >/dev/null 2>&1; then
    termux-wake-lock >/dev/null 2>&1 9>&- || true
fi

say "Starting MariaDB, realmd and mangosd..." | tee -a "$LOG"
# PlayerBots (and the server's debug Lua) can write tens of thousands of
# lines during startup. Do not assume the readiness marker is in the last
# 500 lines: remember the log size and search bytes written by this attempt.
status_before="$("$CTL" status 2>/dev/null 9>&- || true)"
prev_mangos_pid="$(printf '%s\n' "$status_before" | sed -n 's/^mangosd_pid=//p' | head -n1)"
log_size=0
if [ -f "$RT/logs/mangosd.log" ]; then
    log_size="$(wc -c < "$RT/logs/mangosd.log" 2>/dev/null || echo 0)"
fi
# Close the flock descriptor in the control script: it spawns mariadbd and
# tmux sessions, which would otherwise inherit fd 9 and hold the launcher lock
# forever (making later idempotent runs think a start is still in progress).
"$CTL" start 2>&1 9>&- | tee -a "$LOG"
rc=${PIPESTATUS[0]}
if [ "$rc" -ne 0 ]; then
    say "ERROR: service start failed (rc=$rc). Check $RT/logs/mariadb-error.log and mangosd-console.log" | tee -a "$LOG" >&2
    exit "$rc"
fi

# ctl.sh returns when PID files exist; wait up to 5 minutes for the world to
# finish initializing (first PlayerBots start builds large equipment caches).
ready=0
for _ in $(seq 1 300); do
    st="$("$CTL" status 2>/dev/null 9>&- || true)"
    if printf '%s\n' "$st" | grep -q '^mysql=active$' &&
       printf '%s\n' "$st" | grep -Eq '^realmd_pid=[0-9]+$' &&
       printf '%s\n' "$st" | grep -Eq '^mangosd_pid=[0-9]+$'; then
        current_pid="$(printf '%s\n' "$st" | sed -n 's/^mangosd_pid=//p' | head -n1)"
        current_size="$(wc -c < "$RT/logs/mangosd.log" 2>/dev/null || echo 0)"
        search_from=$((log_size + 1))
        if [ "$current_size" -lt "$log_size" ]; then search_from=1; fi
        if tail -c +"$search_from" "$RT/logs/mangosd.log" 2>/dev/null | grep -q 'World initialized'; then
            ready=1
            break
        fi
        # Idempotent invocation: the same mangosd was already running before
        # this script called ctl start. Its existing startup marker is valid.
        if [ -n "$prev_mangos_pid" ] && [ "$prev_mangos_pid" = "$current_pid" ] &&
           grep -q 'World initialized' "$RT/logs/mangosd.log" 2>/dev/null; then
            ready=1
            break
        fi
    fi
    sleep 1
done

if [ "$ready" -eq 1 ]; then
    say "READY: MariaDB :3306, realmd :3724, mangosd :8085" | tee -a "$LOG"
    say "You can enter the game now. Log: $LOG" | tee -a "$LOG"
    exit 0
fi

# Services may be alive but the log line did not appear within the timeout.
# Report accurately instead of pretending the world is ready.
st="$("$CTL" status 2>/dev/null 9>&- || true)"
say "WARNING: services started but 'World initialized' was not confirmed within 300s." | tee -a "$LOG" >&2
printf '%s\n' "$st" | tee -a "$LOG" >&2
say "Inspect $RT/logs/mangosd-console.log and $LOG" | tee -a "$LOG" >&2
exit 1
