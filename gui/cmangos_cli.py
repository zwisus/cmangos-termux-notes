#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Command-line companion for cmangos_gui.pyw's remote control backend."""

from __future__ import annotations

import argparse
import json
import sys

from cmangos_remote import ControlClient, ControlError, load_cfg


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="通过 SSH 控制 Termux 上的 CMaNGOS（与 GUI 使用同一后端）"
    )
    parser.add_argument("--config", help="配置文件路径（默认: 脚本旁的 cmangos_gui.json）")
    sub = parser.add_subparsers(dest="command", required=True)
    p_status = sub.add_parser("status", help="读取服务状态")
    p_status.add_argument("--json", action="store_true", help="输出 JSON")
    sub.add_parser("start", help="启动 MariaDB（若未运行）、realmd、mangosd")
    sub.add_parser("stop", help="优雅停止 mangosd 和 realmd（不停止 MariaDB）")
    sub.add_parser("restart", help="重启 realmd 和 mangosd")
    p_send = sub.add_parser("send", help="向 mangosd 控制台发送一条命令")
    p_send.add_argument("text", nargs=argparse.REMAINDER, help="例如: .server info")
    args = parser.parse_args(argv)

    cfg = load_cfg(args.config)
    ctl = ControlClient(cfg)
    try:
        if args.command == "status":
            data = ctl.status()
            if args.json:
                print(json.dumps(data, ensure_ascii=False, indent=2))
            else:
                for key, value in data.items():
                    if not key.startswith("_"):
                        print("%s=%s" % (key, value))
            return 0
        if args.command == "send":
            text = " ".join(args.text).strip()
            if not text:
                parser.error("send 需要一条命令，例如: send .server info")
            ctl.send(text)
            print("已发送到 mangosd 控制台；回复会出现在 GUI 的“世界服控制台”页。")
            return 0
        rc, out, err = ctl.action(args.command)
        if out:
            print(out.rstrip())
        if err:
            print(err.rstrip(), file=sys.stderr)
        return rc
    except ControlError as exc:
        print("控制失败: %s" % exc, file=sys.stderr)
        return 1
    finally:
        ctl.close()


if __name__ == "__main__":
    raise SystemExit(main())
