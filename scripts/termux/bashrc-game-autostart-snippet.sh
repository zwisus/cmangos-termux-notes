# CMANGOS_GAME_AUTOSTART
# Append this block to ~/.bashrc on Termux (after the sshd startup block).
# Opening an interactive Termux shell launches the game services in the
# background. The launcher is idempotent and protected by flock.
if [ -x "$HOME/start-cmangos.sh" ]; then
    nohup "$HOME/start-cmangos.sh" --auto >>"$HOME/eluna-runtime/logs/autostart.log" 2>&1 </dev/null &
fi
