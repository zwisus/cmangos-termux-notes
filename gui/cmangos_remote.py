# -*- coding: utf-8 -*-
"""SSH control client shared by the CMaNGOS GUI and CLI.

The GUI never talks to MariaDB or to a game-server port directly. Every
operation goes through SSH to the Termux control agent (``gui/ctl.sh``).
"""

from __future__ import annotations

import base64
import json
import os
import re
import shlex
import threading
from pathlib import Path
from typing import Any

import paramiko


APP_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = APP_DIR / "cmangos_gui.json"

# Public defaults use a documentation-only address (RFC 5737 TEST-NET-1).
# Put your real server address and credentials in the ignored local
# cmangos_gui.json, never in source control.
DEFAULT_CFG: dict[str, Any] = {
    "host": "192.0.2.4",
    "port": 8022,
    "user": "u0_a553",
    "password": "",
    "key_file": "",
    "remote_dir": "/data/data/com.termux/files/home/eluna-runtime",
    "realm_port": 3724,
    "world_port": 8085,
    "db_port": 3306,
}

INT_KEYS = {"port", "realm_port", "world_port", "db_port"}
PORT_KEYS = {"port", "realm_port", "world_port", "db_port"}
_HOSTKEY_LOCK = threading.Lock()
ANSI_RE = re.compile(r"\x1B(?:[@-_]|\[[0-?]*[ -/]*[@-~])")


class ControlError(RuntimeError):
    """A control operation or SSH connection failed."""


def config_path() -> Path:
    override = os.environ.get("CMANGOS_GUI_CONFIG")
    return Path(override).expanduser() if override else DEFAULT_CONFIG_PATH


def load_cfg(path: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    cfg = dict(DEFAULT_CFG)
    p = Path(path) if path is not None else config_path()
    try:
        with p.open("r", encoding="utf-8") as fh:
            loaded = json.load(fh)
        if isinstance(loaded, dict):
            cfg.update(loaded)
    except FileNotFoundError:
        pass
    for key in INT_KEYS:
        try:
            cfg[key] = int(cfg[key])
        except (TypeError, ValueError):
            cfg[key] = DEFAULT_CFG[key]
    return cfg


def save_cfg(cfg: dict[str, Any], path: str | os.PathLike[str] | None = None) -> None:
    p = Path(path) if path is not None else config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    if os.name != "nt":
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass


def _known_hosts_path(cfg: dict[str, Any]) -> Path:
    value = str(cfg.get("known_hosts") or "").strip()
    return Path(value).expanduser() if value else APP_DIR / "known_hosts"


def connect_client(cfg: dict[str, Any]) -> paramiko.SSHClient:
    """Open a keepalive SSH connection, trusting a new key on first use.

    Keys are pinned in ``known_hosts`` next to the application. A later key
    mismatch is rejected by Paramiko even though AutoAddPolicy is used for the
    initial trust-on-first-use case.
    """

    kh_path = _known_hosts_path(cfg)
    key_file = str(cfg.get("key_file") or "").strip()
    with _HOSTKEY_LOCK:
        client = paramiko.SSHClient()
        if kh_path.exists():
            try:
                client.load_host_keys(str(kh_path))
            except OSError:
                pass
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        kwargs: dict[str, Any] = {
            "hostname": str(cfg["host"]),
            "port": int(cfg["port"]),
            "username": str(cfg["user"]),
            "timeout": 10,
            "banner_timeout": 15,
            "auth_timeout": 15,
            "look_for_keys": False,
            "allow_agent": False,
        }
        if key_file:
            key_path = Path(key_file).expanduser()
            if not key_path.is_file():
                raise FileNotFoundError("SSH 私钥不存在: %s" % key_path)
            kwargs["key_filename"] = str(key_path)
            # For key authentication the password field may hold a passphrase.
            pw = str(cfg.get("password") or "")
            kwargs["passphrase"] = pw or None
        else:
            kwargs["password"] = str(cfg.get("password") or "")
        client.connect(**kwargs)
        transport = client.get_transport()
        if transport:
            transport.set_keepalive(20)
        try:
            kh_path.parent.mkdir(parents=True, exist_ok=True)
            client.save_host_keys(str(kh_path))
            if os.name != "nt":
                os.chmod(kh_path, 0o600)
        except OSError:
            pass
        return client


class Remote:
    """One reusable SSH connection for short, non-interactive commands."""

    def __init__(self, cfg: dict[str, Any]):
        self.cfg = dict(cfg)
        self._client: paramiko.SSHClient | None = None
        self._lock = threading.Lock()

    def _ensure(self) -> paramiko.SSHClient:
        if (
            self._client is None
            or not self._client.get_transport()
            or not self._client.get_transport().is_active()
        ):
            self._discard()
            self._client = connect_client(self.cfg)
        return self._client

    def _discard(self) -> None:
        try:
            if self._client:
                self._client.close()
        except Exception:
            pass
        self._client = None

    def run(self, cmd: str, timeout: int = 20) -> tuple[int, str, str]:
        with self._lock:
            try:
                client = self._ensure()
                _stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
                out = stdout.read().decode("utf-8", "replace")
                err = stderr.read().decode("utf-8", "replace")
                rc = stdout.channel.recv_exit_status()
                return rc, out.replace("\r\n", "\n"), err.replace("\r\n", "\n")
            except Exception:
                self._discard()
                raise

    def close(self) -> None:
        with self._lock:
            self._discard()


class ControlClient:
    """Typed access to the remote agent; no Tkinter or OS-specific code."""

    def __init__(self, cfg: dict[str, Any], remote: Remote | None = None):
        self.cfg = dict(cfg)
        self.remote = remote if remote is not None else Remote(self.cfg)

    def _agent_command(self, action: str) -> str:
        base = str(self.cfg["remote_dir"]).rstrip("/")
        script = shlex.quote(base + "/gui/ctl.sh")
        return "bash %s %s" % (script, action)

    def _run(self, action: str, timeout: int) -> tuple[int, str, str]:
        try:
            return self.remote.run(self._agent_command(action), timeout=timeout)
        except Exception as exc:
            raise ControlError(str(exc)) from exc

    def status(self) -> dict[str, Any]:
        rc, out, err = self._run("status", timeout=15)
        data: dict[str, Any] = {}
        for line in out.splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                data[key.strip()] = value.strip()
        if rc != 0 and not data:
            raise ControlError(err.strip() or ("status.sh failed (rc=%s)" % rc))
        data["_ok"] = True
        return data

    def action(self, command: str, timeout: int = 190) -> tuple[int, str, str]:
        if command not in {"start", "stop", "restart"}:
            raise ValueError("unsupported action: %r" % command)
        return self._run(command, timeout=timeout)

    def send(self, text: str, timeout: int = 15) -> tuple[int, str, str]:
        if not text.strip():
            return 0, "", ""
        encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
        rc, out, err = self._run("send " + encoded, timeout=timeout)
        if rc != 0:
            raise ControlError(err.strip() or out.strip() or ("send failed (rc=%s)" % rc))
        return rc, out, err

    def close(self) -> None:
        self.remote.close()


def clean_terminal_line(raw: bytes | str) -> str:
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "replace")
    return ANSI_RE.sub("", raw).replace("\r", "").rstrip()


class Tailer(threading.Thread):
    """Tail one remote log over its own SSH channel, reconnecting on errors."""

    def __init__(self, cfg: dict[str, Any], path: str, lines: int, tag: str, q):
        super().__init__(daemon=True)
        self.cfg = dict(cfg)
        self.path = path
        self.lines = lines
        self.tag = tag
        self.q = q
        self._stop = threading.Event()
        self._channel = None
        self._client = None

    def stop(self) -> None:
        self._stop.set()
        try:
            if self._channel:
                self._channel.close()
        except Exception:
            pass
        try:
            if self._client:
                self._client.close()
        except Exception:
            pass

    def run(self) -> None:
        while not self._stop.is_set():
            client = None
            try:
                client = connect_client(self.cfg)
                self._client = client
                chan = client.get_transport().open_session()
                self._channel = chan
                command = "tail -F -n %d -- %s 2>/dev/null" % (
                    self.lines,
                    shlex.quote(self.path),
                )
                chan.exec_command(command)
                buf = b""
                while not self._stop.is_set():
                    data = chan.recv(65536)
                    if not data:
                        break
                    buf += data
                    while b"\n" in buf:
                        raw, buf = buf.split(b"\n", 1)
                        text = clean_terminal_line(raw)
                        if text.strip():
                            self.q.put((self.tag, text))
                chan.close()
            except Exception:
                pass
            finally:
                self._channel = None
                try:
                    if client:
                        client.close()
                except Exception:
                    pass
                self._client = None
            if not self._stop.is_set():
                self._stop.wait(3)
