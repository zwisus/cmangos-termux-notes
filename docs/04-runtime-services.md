# 04 · 服务配置、启动与运行验证

> 文档地址使用 RFC 5737 的占位网段 `192.0.2.0/24`；实机私网地址和凭据不公开。

## 1. 运行时目录

```text
~/eluna-runtime/
├── data/           # dbc、maps、mmaps、vmaps（地图不在此仓库）
├── logs/           # MariaDB、realmd、mangosd 日志
├── run/            # PID 文件
├── backups/        # 世界库汉化前备份（不在此仓库）
├── classic-db/     # 上游安装脚本与内容库；中文补丁另存
├── gui/            # ctl.sh、pane.sh：远程控制代理
├── start-all.sh    # 调用 gui/ctl.sh start 的薄封装
└── mysql-eluna.cnf # MariaDB 配置
```

安装前缀为 `~/eluna-build/install-termux`；编译树 `~/eluna-build/build-termux`；源码 `~/eluna-build/Eluna-CMaNGOS-Classic`。

## 2. 生成并修改配置文件

安装只生成 `.dist`。复制为 `.conf` 后修改：

```bash
etc=~/eluna-build/install-termux/etc
cp "$etc/realmd.conf.dist" "$etc/realmd.conf"
cp "$etc/mangosd.conf.dist" "$etc/mangosd.conf"
cp "$etc/anticheat.conf.dist" "$etc/anticheat.conf"
chmod 600 "$etc"/*.conf
```

迁移前的关键改动（值已隐去）：

| 文件 | 设置 | 最终值 / 作用 |
|---|---|---|
| `realmd.conf` | `LoginDatabaseInfo` | `127.0.0.1;3306;mangos;<DB_PASSWORD>;classicrealmd` |
| | `BindIP` / `RealmServerPort` | `0.0.0.0` / `3724` |
| | `LogsDir` / `LogFile` / `LogFileLevel` | `~/eluna-runtime/logs` / `realmd.log` / `2` |
| | `PidFile` | `~/eluna-runtime/run/realmd.pid` |
| `mangosd.conf` | 四个 `*DatabaseInfo` | `127.0.0.1;3306;mangos;<DB_PASSWORD>;classic{realmd,mangos,characters,logs}` |
| | `DataDir` | `~/eluna-runtime/data` |
| | `BindIP` / `WorldServerPort` | `0.0.0.0` / `8085` |
| | `LogsDir` / `LogFile` / `LogFileLevel` | `~/eluna-runtime/logs` / `mangosd.log` / `2` |
| | `SD2ErrorLogFile` / `PidFile` | `~/eluna-runtime/logs/SD2Errors.log` / `~/eluna-runtime/run/mangosd.pid` |
| | `Console.Enable` | `1`：控制台由 tmux 的 PTY 承载，支持远程命令 |
| | `Eluna.Enabled` / `Eluna.ScriptPath` | `1` / `~/eluna-build/install-termux/bin/lua_scripts` |
| | `Ra.Enable` / `SOAP.Enabled` | `0` / `0`：不额外开放管理协议端口 |

这些目录全部写成绝对路径，避免启动工作目录不同导致日志/PID 丢失。`mangosd`、`realmd` 的工作目录仍切到 `install-termux/bin`，让 anticheat 模块的相对路径 `../etc/anticheat.conf` 能正确解析。此前从其他目录启动时曾出现 `[Anticheat] Could not find configuration file ../etc/anticheat.conf`，迁移后该错误消失，脚本/模块正常加载。

完整模板请从上游安装产物 `.dist` 获取；示例参数见 [`configs/mangos-runtime-changes.md`](../configs/mangos-runtime-changes.md)。

## 3. realmlist

`classicrealmd.realmlist` 中由初始模板改为：

| 字段 | 值 |
|---|---|
| `id` | `1` |
| `name` | `Eluna Classic` |
| `address` | 服务器局域网 IP（文档用 `192.0.2.4` 占位） |
| `port` | `8085`（这里是世界服端口，不是登录服 3724） |
| `icon` / `timezone` | `1` / `1` |

客户端连接登录服 `3724`，realmd 下发的世界服地址就是 `address:port`。`realmd` 与 `mangosd` 都监听 `0.0.0.0`，所以设备本机 `127.0.0.1` 也可连接。

## 4. 进程托管与控制代理

早期用 `nohup setsid` 启动游戏服务并用 PID 文件管理；为了让 GUI 可以像原版 `screen` 一样输入控制台命令，最终改为 tmux 托管：

- `realmd` → tmux 会话 `realmd` → `$INST/bin/realmd -c .../realmd.conf`
- `mangosd` → tmux 会话 `mangosd` → `$INST/bin/mangosd -c .../mangosd.conf`

`gui/pane.sh` 在 panes 内设置库路径、`cd "$INST/bin"`，先执行：

```bash
tmux pipe-pane -t "$TMUX_PANE" -o "exec cat >> '<runtime>/logs/<service>-console.log'"
```

再把进程 `exec` 成实际服务。这样日志记录的是 PTY 的完整输出，包括控制台输入回显；与 `mangosd.log`（文件日志）区分。

控制入口只有 `~/eluna-runtime/gui/ctl.sh`：

| 命令 | 行为 |
|---|---|
| `status` | 输出 `mysql=active/inactive`、`*_pid`、`*_up`（秒）、`players`、`chars`、`tmux` 等 key=value |
| `start` | 若 MariaDB 未启动先启动；然后新建 realmd、mangosd tmux 会话，等待 PID 文件出现 |
| `stop` | 先对 mangosd 发 SIGTERM 并等优雅退出（最多 75 秒），再停 realmd（最多 15 秒）；**保留 MariaDB** 供查询/管理 |
| `restart` | stop → start；旧 PIDs 变化 |
| `send <base64>` | 仅当 mangosd tmux 会话存在；UTF-8 文本 base64 解码后 `tmux send-keys -l -- "$text"`，再发送 `Enter` |

`start-all.sh`、`start-realmd.sh`、`start-mangosd.sh` 现在只是 `ctl.sh` 的薄封装，防止旧脚本绕过 tmux 启动导致 GUI 输入失效。

## 5. 内网访问

- 数据库：`<server-lan-ip>:3306`，供机器上的 Navicat 等 TCP 客户端使用。服务端只把该账户权限限制在四个游戏库。
- 登录服：`<server-lan-ip>:3724` TCP。
- 世界服：`<server-lan-ip>:8085` TCP；realm 列表公布地址需与客户端可达地址一致。
- 从 Windows 宿主机经真实局域网端口测试，3306/3724/8085 均可连；3306 用独立 MySQL 协议客户端登录并查询到中文数据；8085 返回 8 字节 `SMSG_AUTH_CHALLENGE`；3306 握手有服务器版本前缀。
- 设备内回环测试 `127.0.0.1` 与局域网地址的 3306/3724/8085 共 6 个组合均连上。

“开外网”在这里指对局域网其他设备开放。若要让公网访问数据库，需要另在路由器做端口映射；本过程没有修改路由器，也不建议直接把 3306 暴露到公网。

## 6. 实测启停与日志

最终 GUI/CLI 与控制代理联调时记录：

| 操作 | 结果 |
|---|---|
| 初始 `status` | MariaDB active；realmd、mangosd PID 存在，运行时间递增 |
| GUI/CLI `restart` | 约 26 秒；旧 PIDs 退出，新 PIDs 启动，三端口恢复 |
| GUI/CLI `stop` | 约 23 秒；mangosd、realmd PID 为空，3306 保持开放，3724/8085 关闭 |
| GUI/CLI `start` | 约 3 秒返回；新 PIDs、三端口重新开放，8085 重新发送认证挑战 |
| 控制台 `.server info` | 回显并返回版本、World DB 标题、ACID 信息、在线人数、运行时间 |
| 三路日志尾部读取 | `mangosd-console.log`、`realmd-console.log`、`mangosd.log` 均收到内容 |

完整操作见 [`06-remote-gui.md`](06-remote-gui.md)，代表版本 PIDs 会随重启变化，不是固定配置。

## 7. 已知非致命项与边界

启动日志中有 8 条上游数据校验错误：

1. `Gameobject (Entry: 129 GoType: 6)` 引用的 `data3=41232` 法术在 `spell_template` 不存在。
2. `creature_conditional_spawn` 表为空。
3. 6 条 `script_texts` 的广播文本 ID 在 `broadcast_text` 不存在：19263、19244、22068、22069、22070、21649。

它们没有阻止 `World initialized`，服务持续运行、端口可达、GM 命令正常。日志级别 2 会输出较多 `Holder of spell ...` / `LoadPath ...` 调试信息，属上游正常调试输出。

验证边界：没有可用的真实 WoW 1.12 客户端进行图形登录/进游戏测试；完成了真实服务启动、登录服/世界服握手、数据库加载、控制台命令验证。账号的 SRP6 verifier 按核心算法生成，但“进入角色选择并创建角色”未由本记录验证。
