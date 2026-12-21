# Start the Termux SSH daemon when an interactive Termux shell starts.
# If sshd is already running (for example, after opening another session), do nothing.
if [ -x /data/data/com.termux/files/usr/bin/sshd ] && ! pgrep -f '(^|/)sshd( |$)' >/dev/null 2>&1; then
    /data/data/com.termux/files/usr/bin/sshd >>"$HOME/.termux/sshd-start.log" 2>&1
fi
