# 06 · 把本地控制台移植成远程 GUI

## 起点

操作者原来的 `cmangos_gui.pyw` 是一个 Windows 上的 Tkinter 控制台，用 Paramiko SSH 到一台 Ubuntu 虚拟机。它提供：

- MySQL / realmd / mangosd 状态卡片、运行时长、在线玩家与角色数；
- 启动全部 / 停止全部 / 重启全部；
- 三页实时日志（mangosd 控制台、realmd 控制台、文件日志）；
- GM 命令输入行、历史记录、快捷按钮。

但后端假设了 Ubuntu 环境：`status.sh` 调 `systemctl is-active mysql`、`ps -C realmd/mangosd`、`sudo -n mysql`；操作按钮执行 `sudo -n systemctl start/stop/restart mangos-realmd/mangos-worldd`；命令输入靠 `screen -S mangosd -X stuff`。这些在普通 Termux 上都不存在：没有 systemd、`sudo`，当时也未安装 screen。

## 移植原则

不重写熟悉的 GUI 外观，把差异放到一个轻量 SSH 控制代理；客户端仍只需要 Python + Tkinter + Paramiko，通过同一个 SSH 端口控制服务器。

```text
远程客户端（GUI / CLI）
        │ SSH/Paramiko，到 <server-ip>:8022
        ▼
Termux sshd（u0_a553）
        └─ ~/eluna-runtime/gui/ctl.sh
             ├─ status：socket ping + PID/运行时间 + characters 查询
             ├─ start/stop/restart：tmux new-session / SIGTERM / 等待退出
             └─ send：base64 解码 → tmux send-keys -l → Enter
                  ├─ tmux realmd  → realmd :3724
                  ├─ tmux mangosd → mangosd :8085 + 可交互控制台
                  └─ MariaDB :3306（独立管理端口，GUI 不直接连它）
```

**没有新增公网管理端口。** GUI 的权限边界就是 SSH 用户本身。

## 服务端改造

1. `pkg install tmux`（实测 3.8a）。
2. 实机 `mangosd.conf` 从 `Console.Enable = 0` 改为 `1`。`mangosd`、`realmd` 从 `nohup setsid` 迁移到 tmux 会话中运行。
3. 新增 [`gui/agent/pane.sh`](../gui/agent/pane.sh)：在 tmux pane 内设置 `LD_LIBRARY_PATH`、切到 `install-termux/bin`、用 `tmux pipe-pane` 把 PTY 输出写入 `logs/<service>-console.log` 后 `exec` 对应服务。
4. 新增 [`gui/agent/ctl.sh`](../gui/agent/ctl.sh)：
   - `status` 保持原 `status.sh` 的 key=value 协议，GUI 卡片逻辑不用重写。状态含 `mysql=active|inactive`、`realmd_pid`、`mangosd_pid`、`*_up`（秒）、`players`、`chars`。
   - `start` 同时确保 MariaDB 已起，再起两个游戏服务；已运行则幂等跳过。
   - `stop` 对 mangosd/realmd 发 SIGTERM 并轮询 `/proc`；只停游戏服务，保留数据库供查询。
   - `restart` 是优雅 stop + start。
   - `send <base64>` 避免命令行/中文/引号的转义歧义；解码拒绝换行；`tmux send-keys -l --` 原样写入 PTY，再发 Enter。
5. 原来的 `start-all.sh` 等改为调用 `ctl.sh`，避免两套启停逻辑并存。

原始 `mangosd.conf` 已备份为 `mangosd.conf.pre-gui.bak`（只在设备本地）。

## 客户端改造

源码在 [`gui/`](../gui/)：

- `cmangos_remote.py`：从 GUI 抽出的可测试 SSH/ControlClient/Tailer 层。
  - Paramiko 连接，keepalive 20 秒；密码或 OpenSSH 私钥（`key_file`，密码栏可作为口令）。
  - 首次连接采用 TOFU，并把主机公钥保存到同目录 `known_hosts`；之后的密钥不匹配会被 Paramiko 拒绝。仓库不包含真实 `known_hosts`。
  - 每次重连/长连接有清理，Tailer.stop 会关闭通道避免旧日志线程残留。
  - 日志行统一转 UTF-8、剥离 ANSI 控制序列和 CR；控制台日志由 tmux PTY 写入。
- `cmangos_gui.pyw`：保留原有视觉布局和快捷按钮，更新字段/路径/提示：
  - 配置从旧 `bin` 改为 `remote_dir`（默认 `~/eluna-runtime`）；
  - 新增可选 `key_file`、`known_hosts`、端口项都可在设置里改；
  - 日志页对应 `logs/mangosd-console.log`、`logs/realmd-console.log`、`logs/mangosd.log`；
  - 默认服务器地址仅为占位 `192.0.2.4`，真实值写在未入库的本地 `cmangos_gui.json`；
  - 写入工作线程不再直接动 Tk 控件，而是把结果放入队列由主线程更新；关闭时停止事件/尾随线程。
- `cmangos_cli.py`：无图形远程机器/排障使用，输出同样走 SSH 代理。
- `start_gui_windows.bat`：自动寻找 `pyw/pythonw/python` 启动，不绑定某台机器的 Python 路径。

## 安全上的额外改动

- 原版 `AutoAddPolicy` 无条件信任任何主机密钥；移植版 TOFU 后写入并校验 `known_hosts`。
- 可选私钥认证，适合经 VPN 或受控端口转发使用。
- 命令只进入 mangosd 控制台，不经过远程 shell：base64 字符串只含安全字符，解码后用 tmux 字面发送。
- 凭据不硬编码在源代码；真实配置被 `.gitignore` 排除。
- 本项目不应把原始简单的 SSH 密码或数据库弱口令公开到互联网；公开仓库所有示例均为占位。

## 实际验证

完整配置/使用见 [`gui/README.md`](../gui/README.md)。实测记录摘要：

1. **真实 Tk App 启动**：加载 `.pyw` 并运行事件循环，`connected=True`；标题旁显示 `● 已连接` 与用户@主机:端口；三张服务卡均为“运行中”，在线/角色卡显示数值；三个日志文本框都收到内容，标签正确。
2. **从 GUI 输入 `.server info`**：先在本机文本区显示 `mangos>.server info`；远端 tmux 收到字面命令；随后日志通道收到 `Online players: 0 (max: 0) Queued players: 0 (max: 0)`、`Server uptime: ...`。输入、PTY 回显和 GUI 日志显示形成闭环。
3. **同后端 CLI `stop`**：返回码 0，耗时约 22.8 秒；realmd/mangosd PID 为空，MySQL still active；从 Windows 测 3306 开放，3724/8085 关闭。
4. **CLI `start`**：返回码 0，约 2.9 秒；新 PIDs，三端口恢复，8085 返回 `SMSG_AUTH_CHALLENGE`。
5. **CLI `restart`**：返回码 0，约 26 秒；realmd/mangosd PIDs 均变化，服务恢复。
6. **三个 Tailer**：首轮分别成功读到世界控制台、登录控制台、文件日志的内容；继续跟随新输出无异常。
7. **字面输入/注入测试**：通过 `ctl.sh send` 发送包含双引号、`$()`、反引号、中文的故意无效 GM 命令，远端 mangosd 原样回显并回复 `There is no such command`；用于探测的命令所引用的标记文件未出现，证明没有进入远程 shell。
8. Windows 批处理启动器实际启动 `pythonw`，窗口标题 `CMaNGOS 服务控制台`，随后正常关闭。

## 未包含的内容

真实预填凭据的 `cmangos_gui.json`、`known_hosts`、带密码的便携 ZIP、Windows 上实际连接到的私网地址/账号均留在操作者本地。仓库中的 GUI 是可从零配置的通用移植版本。
