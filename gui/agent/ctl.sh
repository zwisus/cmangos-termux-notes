#!/data/data/com.termux/files/usr/bin/bash
# CMaNGOS Termux control agent. All service I/O happens over the SSH session;
# no extra network port is opened for this control interface.
set -u
set -o pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RT="${CMANGOS_RUNTIME_DIR:-$(cd "$SCRIPT_DIR/.." && pwd)}"
INST="${CMANGOS_INSTALL_DIR:-$HOME/eluna-build/install-termux}"
RUN="$RT/run"
LOGS="$RT/logs"
TMUX_BIN="${TMUX_BIN:-$(command -v tmux 2>/dev/null || true)}"

mkdir -p "$RUN" "$LOGS"

usage() {
    echo "usage: ctl.sh {status|start|stop|restart|send <base64>|start-realmd|start-mangosd}" >&2
    exit 2
}

pid_of() {
    cat "$RUN/$1.pid" 2>/dev/null | tr -d '\r\n' || true
}

pid_alive() {
    case "${1:-}" in
        ''|*[!0-9]*) return 1 ;;
    esac
    kill -0 "$1" 2>/dev/null
}

uptime_of() {
    ps -o etimes= -p "$1" 2>/dev/null | tr -d ' \r\n' | head -n 1
}

mysql_alive() {
    mariadb-admin --protocol=socket -uroot ping >/dev/null 2>&1
}

sql_scalar() {
    mariadb --protocol=socket -uroot -N -B -e "$1" 2>/dev/null | tr -d '\r\n'
}

tmux_session_exists() {
    [ -n "$TMUX_BIN" ] && "$TMUX_BIN" has-session -t "=$1" 2>/dev/null
}

rotate_console_log() {
    local log="$1"
    if [ -f "$log" ]; then
        mv -f "$log" "$log.prev"
    fi
    : > "$log"
    chmod 600 "$log"
}

wait_for_pidfile() {
    local name="$1" tries="$2" i pid
    for ((i = 0; i < tries; i++)); do
        pid="$(pid_of "$name")"
        if pid_alive "$pid"; then
            return 0
        fi
        sleep 1
    done
    return 1
}

start_mariadb() {
    if mysql_alive; then
        echo "already running: mariadb"
        return 0
    fi
    echo "starting: mariadb"
    rm -f "$RUN/mariadb.pid"
    nohup setsid mariadbd >> "$LOGS/mariadb-stdout.log" 2>&1 < /dev/null &
    echo $! > "$RUN/mariadb-launch.pid"
    local i
    for ((i = 0; i < 30; i++)); do
        if mysql_alive; then
            echo "started: mariadb pid=$(pid_of mariadb)"
            return 0
        fi
        sleep 1
    done
    echo "ERROR: MariaDB did not become ready; see $LOGS/mariadb-error.log" >&2
    return 1
}

start_named_service() {
    local name="$1" tries="$2" log="$LOGS/$1-console.log" pid
    pid="$(pid_of "$name")"
    if pid_alive "$pid"; then
        echo "already running: $name pid=$pid"
        return 0
    fi
    if [ -z "$TMUX_BIN" ]; then
        echo "ERROR: tmux is not installed" >&2
        return 1
    fi
    if tmux_session_exists "$name"; then
        "$TMUX_BIN" kill-session -t "=$name" 2>/dev/null || true
    fi
    rm -f "$RUN/$name.pid"
    rotate_console_log "$log"
    "$TMUX_BIN" new-session -d -s "$name" -c "$INST/bin" \
        "exec bash '$SCRIPT_DIR/pane.sh' '$name'" || {
        echo "ERROR: failed to create tmux session for $name" >&2
        return 1
    }
    if wait_for_pidfile "$name" "$tries"; then
        echo "started: $name pid=$(pid_of "$name")"
        return 0
    fi
    echo "ERROR: $name did not start (PID file not created)" >&2
    echo "--- $log (last 12 lines) ---" >&2
    tail -n 12 "$log" >&2 || true
    return 1
}

stop_named_service() {
    local name="$1" tries="$2" pid i
    pid="$(pid_of "$name")"
    if pid_alive "$pid"; then
        echo "stopping: $name pid=$pid"
        kill -TERM "$pid" 2>/dev/null || true
        for ((i = 0; i < tries; i++)); do
            if ! pid_alive "$pid"; then
                break
            fi
            sleep 1
        done
        if pid_alive "$pid"; then
            echo "ERROR: $name (pid=$pid) did not stop within ${tries}s" >&2
            return 1
        fi
        echo "stopped: $name"
    else
        echo "already stopped: $name"
    fi
    rm -f "$RUN/$name.pid"
    if tmux_session_exists "$name"; then
        "$TMUX_BIN" kill-session -t "=$name" 2>/dev/null || true
    fi
    return 0
}

cmd_status() {
    local rpid mpid mpid_up rap
    if mysql_alive; then
        echo "mysql=active"
    else
        echo "mysql=inactive"
    fi
    mpid="$(pid_of mariadb)"
    echo "mysql_pid=$(pid_alive "$mpid" && echo "$mpid" || true)"
    echo "mariadb_up=$(pid_alive "$mpid" && uptime_of "$mpid" || true)"

    rpid="$(pid_of realmd)"
    echo "realmd_pid=$(pid_alive "$rpid" && echo "$rpid" || true)"
    echo "realmd_up=$(pid_alive "$rpid" && uptime_of "$rpid" || true)"

    mpid="$(pid_of mangosd)"
    echo "mangosd_pid=$(pid_alive "$mpid" && echo "$mpid" || true)"
    echo "mangosd_up=$(pid_alive "$mpid" && uptime_of "$mpid" || true)"

    if mysql_alive; then
        echo "players=$(sql_scalar 'SELECT COUNT(*) FROM classiccharacters.characters WHERE online = 1')"
        echo "chars=$(sql_scalar 'SELECT COUNT(*) FROM classiccharacters.characters')"
    else
        echo "players=0"
        echo "chars=0"
    fi
    echo "tmux=$( [ -n "$TMUX_BIN" ] && "$TMUX_BIN" -V | tr ' ' '_' || echo none)"
}

cmd_start() {
    termux-wake-lock >/dev/null 2>&1 || true
    start_mariadb || return 1
    start_named_service realmd 15 || return 1
    start_named_service mangosd 20 || return 1
    return 0
}

cmd_stop() {
    local rc=0
    stop_named_service mangosd 75 || rc=1
    stop_named_service realmd 15 || rc=1
    return "$rc"
}

cmd_restart() {
    cmd_stop || return 1
    sleep 1
    cmd_start
}

cmd_send() {
    local b64="${1:-}" text target="=mangosd:0.0"
    if [ -z "$b64" ]; then
        echo "ERROR: missing base64 command" >&2
        return 2
    fi
    if [ -z "$TMUX_BIN" ] || ! tmux_session_exists mangosd; then
        echo "ERROR: mangosd console session is not running" >&2
        return 1
    fi
    text="$(printf '%s' "$b64" | base64 -d 2>/dev/null)" || {
        echo "ERROR: invalid base64 command" >&2
        return 2
    }
    case "$text" in
        *$'\n'*|*$'\r'*)
            echo "ERROR: only single-line console commands are supported" >&2
            return 2
            ;;
    esac
    "$TMUX_BIN" send-keys -t "$target" -l -- "$text" || return 1
    sleep 0.08
    "$TMUX_BIN" send-keys -t "$target" Enter || return 1
}

case "${1:-}" in
    status) cmd_status ;;
    start) cmd_start ;;
    stop) cmd_stop ;;
    restart) cmd_restart ;;
    send) shift; cmd_send "${1:-}" ;;
    start-realmd)
        termux-wake-lock >/dev/null 2>&1 || true
        start_mariadb || exit 1
        start_named_service realmd 15
        ;;
    start-mangosd)
        termux-wake-lock >/dev/null 2>&1 || true
        start_mariadb || exit 1
        start_named_service mangosd 20
        ;;
    *) usage ;;
esac
