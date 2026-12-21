# CMaNGOS 远程服务控制台（Termux 移植版）

这是 `cmangos_gui.pyw` 的远程化/跨主机移植版：在局域网内任意一台带 Python+Tkinter 的机器，或经 VPN/端口转发可达的远程机器上运行，通过 SSH 管理 Termux 上的 Eluna-CMaNGOS 服务。

## 与服务端的关系

客户端只需要出站 TCP 到服务器的 SSH 端口（Termux 默认 `8022`）。控制 API 是一个部署在设备 `~/eluna-runtime/gui/ctl.sh` 的脚本；无需 systemd、sudo、screen，也无需把游戏控制台另开 TCP 端口。

```text
GUI/CLI ──SSH──► sshd ──► ~/eluna-runtime/gui/ctl.sh
                             ├─ mariadbd (3306)
                             ├─ tmux realmd (3724)
                             └─ tmux mangosd (8085) + 控制台
```

## 服务器端准备

目标设备已有本套部署；如要迁到另一台 Termux：

1. `pkg install -y tmux`。
2. 将 `agent/ctl.sh`、`agent/pane.sh` 复制到目标设备 `~/eluna-runtime/gui/`，`chmod 700`。
3. `ctl.sh` 默认从自身位置推导运行时目录 `~/eluna-runtime`、安装目录 `~/eluna-build/install-termux`；不同可用 `CMANGOS_RUNTIME_DIR`、`CMANGOS_INSTALL_DIR` 覆盖。
4. 将目标设备 `install-termux/etc/mangosd.conf` 的 `Console.Enable` 改为 `1`；确认实际数据库配置文件/日志/PID 设置正确。
5. 用 `ctl.sh start` 启动（旧进程需先优雅停掉，以免绕过 tmux）。

`agent/ctl.sh` 的命令：

```text
ctl.sh status
ctl.sh start
ctl.sh stop
ctl.sh restart
ctl.sh send <base64-utf8-command>
ctl.sh start-realmd | start-mangosd
```

`stop` 只停 realmd/mangosd，保留 MariaDB；`restart` 和 `start` 按需要启动数据库。mangosd 的优雅退出实测约 20 多秒，脚本最长等 75 秒。

## 客户端安装与配置

要求：Python 3.10+、Tkinter、Paramiko。

```bash
python -m pip install paramiko
```

Windows 双击 `start_gui_windows.bat`（寻找 `pyw`/`pythonw`/`python`）。Linux 图形桌面安装 `python3-tk python3-paramiko` 后运行 `python3 cmangos_gui.pyw`（需要系统有中文字体）。无桌面的机器使用 `cmangos_cli.py`。

仓库只提供脱敏模板 `cmangos_gui.example.json`。复制为 `cmangos_gui.json` 并修改，或启动 GUI 点右上角“设置”保存（真实文件已被 `.gitignore` 忽略）：

```json
{
  "host": "192.0.2.4",
  "port": 8022,
  "user": "u0_a553",
  "password": "CHANGE_ME",
  "key_file": "",
  "remote_dir": "/data/data/com.termux/files/home/eluna-runtime",
  "realm_port": 3724,
  "world_port": 8085,
  "db_port": 3306
}
```

- `host` 填从客户端可访问的服务器 IP/域名；`192.0.2.4` 只是文档占位地址。
- `password` 是 SSH 密码；若填了 `key_file`，此字段可作私钥口令，无口令则留空。
- `remote_dir` 是服务器运行时目录；日志和代理路径都从这里推导。
- 三个 `*_port` 只用于界面展示，不会由 GUI 直接连接。
- `known_hosts` 默认是脚本目录下文件，首次连接自动保存/固定服务器主机密钥；可设配置 `known_hosts` 自定义。主机密钥变化会报错，不应盲目删除信任记录。
- `cmangos_gui.json` 含明文密码，权限应仅本人可读，不要提交或打包公开分发。

## 界面功能

- 顶部显示 SSH 用户@主机:端口与连接状态；每 3 秒执行 `ctl.sh status`。
- MySQL 数据库、登录服 realmd、世界服 mangosd 三张卡片显示运行/停止与端口、运行时长；第四张显示在线人数与角色总数。
- “启动全部”：先确保 MariaDB，再启动 realmd、mangosd（已运行时幂等）。
- “停止全部”：确认后优雅停两个游戏服务；MariaDB 保持运行，因此 Navicat/数据库管理不会被断开。
- “重启全部”：确认后 stop → start。
- 三个日志页：
  - 世界服控制台 `logs/mangosd-console.log`；
  - 登录服控制台 `logs/realmd-console.log`；
  - 服务端文件日志 `logs/mangosd.log`。
- `mangos>` 输入行及历史（上下键）；快捷按钮 `.server info`、`.save all`、`.announce `、`.reload config`、清空当前标签页输出。命令通过 SSH 发到真实 mangosd 控制台，输出的命令回显和响应由世界服日志页显示。
- 设置：服务器地址、SSH 端口、用户名、密码/口令、SSH 私钥文件（可选）、远程运行时目录、登录服/世界服/数据库端口。保存后立即重建连接与日志流。

## CLI（可用于无图形远程机器）

```bash
python cmangos_cli.py status
python cmangos_cli.py status --json
python cmangos_cli.py start
python cmangos_cli.py stop
python cmangos_cli.py restart
python cmangos_cli.py send .server info
```

配置文件默认取脚本同目录 `cmangos_gui.json`，也可 `--config /path/to/file` 或设 `CMANGOS_GUI_CONFIG`。它与 GUI 共用 `cmangos_remote.py`，不会绕过 GUI 的权限/安全边界。

## 局域网和远程使用

### 同一局域网

在可访问服务器 SSH 端口的客户端上填服务器局域网地址和 8022。无需在客户端做端口转发，无需让服务器主动连客户端。

### 跨公网（服务器在 NAT 后）

RFC 1918 私网地址不能从公网路由（实际值不要写进仓库，文档统一用 `192.0.2.4` 占位）。推荐 Tailscale/ZeroTier/WireGuard 等组网，GUI 的 `host` 填设备组网地址；或使用路由器把公网非标准端口转发到 Termux 的 8022，`host/port` 相应调整。也可用一台可达跳板机做 SSH 反向/本地转发后填 `127.0.0.1` 与该转发端口。

对公网使用时必须自行生成强 SSH 密钥并限制来源；不要复用示例口令。玩 WoW 客户端还要保证 3724 和公布的 8085 地址对客户端可达；对公网暴露 3306 的风险独立于本 GUI，需另行评估。

## 已验证范围

在真实 Termux aarch64 + MariaDB/CMaNGOS 环境完成：Tk App 连接、三路日志、`.server info` 命令回显与回复、优雅停止/启动/重启、旧新 PID 变化、3306 保留、3724/8085 随启停关闭/恢复、世界服返回认证挑战、特殊字符不会进入 shell。详细记录见 [`../docs/06-remote-gui.md`](../docs/06-remote-gui.md)。
