# 验证材料

这里保存本次过程中体积小、适合公开的原始日志/命令输出。它们是记录，不是可执行发行物。地图、编译出的二进制、数据库备份、含真实地址/凭据的运行时日志均未收入。

## 构建日志

| 文件 | 内容 |
|---|---|
| `build/configure-termux.log` | CMake 原生配置完整输出 |
| `build/build-termux.log` | 加 gSOAP 补丁后的 Ninja 续建完整输出（446 步，退出码 0） |
| `build/install-termux.log` | `cmake --install` 安装输出 |
| `smoke/mangosd-version.log` | AArch64 版本冒烟；含 Termux linker 的相对 RUNPATH 警告 |
| `smoke/mangosd-help.log` | `mangosd --help` 输出 |
| `smoke/realmd-runtime-check.log` | `realmd` 实际可执行、选项解析错误符合预期（上游 `realmd` 的 `--version` 并未提前返回） |

首次无补丁失败的原文没有单独保存为完整日志，关键错误为：

```text
[136/580] FAILED: dep/src/gsoap/CMakeFiles/gsoap.dir/stdsoap2.cpp.o
dep/include/gsoap/stdsoap2.h:816:14: fatal error: 'sys/timeb.h' file not found
```

应用 `patches/eluna-cmangos/0001-gsoap-android-time.patch` 后重新执行，`build/build-termux.log` 保存了余下 446 步成功记录。

## 数据库日志

| 文件 | 内容 |
|---|---|
| `classic-db-install.log` | 上游 `InstallFullDB.sh -InstallAll` 实际安装输出，含最终失败/成功行，结尾退出码保存在本地运行状态中为 0 |
| `zhcn-patch-apply.log` | 汉化补丁经 gzip 管道导入的 stderr；仅一条客户端对本地空口令 socket 的 SSL 提示，无 SQL 错误 |

原始安装日志可能含本地路径和数据库用户名，但不含真实密码。安装脚本中的口令是在运行时从私有配置读取。

## 运行时结果摘要（脱敏）

完整测试过程见 [`docs/06-remote-gui.md`](../docs/06-remote-gui.md)。代表性输出：

```text
mysql=active
realmd_pid=<pid>
mangosd_pid=<pid>
realmd_up=<seconds>     mangosd_up=<seconds>
players=0     chars=0（后续本地出现过 1 个角色）
tmux=tmux_3.8a
```

控制台实测：

```text
.server info
CMaNGOS/0.18 (...) for Linux_AArch64 (little-endian)
Using World DB: Classic DB version 1.12.1 "Melting Pot v2". For Classic core z2815.
Using creature EventAI: ACID 1.12.x (Classic) for CMaNGOS-CLASSIC (1.12.X Client)
Online players: 0 (max: 0) Queued players: 0 (max: 0)
Server uptime: 57 Second(s).
```

停止期间输出：

```text
3306 OPEN
3724 CLOSED (timeout)
8085 CLOSED (timeout)
```

恢复后从局域网主机测得：

```text
3306 OPEN（MySQL 握手）
3724 OPEN
8085 OPEN（8 字节 SMSG_AUTH_CHALLENGE，例如 0006ec01c406821e）
```

其中 8085 挑战中的随机字节每次连接不同，只用于证明服务在线。

## 版本/计数核验

- 世界库 194 表、角色库 60 表、realmd 13 表、logs 3 表。
- 地图文件数 `dbc=157, maps=2429, mmaps=2009, vmaps=6077`。
- 汉化覆盖详见 `docs/03-database-localization.md`，关键总数包括 `locales_creature=10371`、`locales_item=15982`、`locales_quest=4237`、`broadcast_text_locale(zhCN)=11022`、`spell_template.SpellName5=22374`。
- 原始 `classicmangos` 导入前备份留在设备本地，不在此目录。

## AoE 模块代码验证

`aoe-loot/` 保存 2026-12-21 独立 Termux 工作副本的配置、582 步构建、安装与 `mangosd --version` 日志。三个核心补丁应用成功，CMake 识别 `mod-aoe-loot`，模块对象编译并链接到新二进制；只做代码构建验证，没有重启运行中的服务，也没有进行游戏内行为测试。详情见 [`aoe-loot/README.md`](aoe-loot/README.md)。

## 服务端 Lua / combat mod / RealHP / DBC SFTP

[`server-mods/README.md`](server-mods/README.md) 记录本轮实际部署：17 个普通 Lua + 2 个 combat Lua 安装、Paladin SQL 依赖应用、live `mangosd` 替换为含 AoE + combat-spread + speed 容差的新二进制并重启、Eluna 加载 22 个脚本无报错、RealHP 的 `Visibility.FogOfWar.Health=2`、DBC 编辑器 SFTP 测试/拉取/隔离上传。详细过程见 [`docs/08-server-lua-and-realhp.md`](../docs/08-server-lua-and-realhp.md)、[`docs/09-combat-spread-mod.md`](../docs/09-combat-spread-mod.md)、[`docs/10-dbc-sftp-tool.md`](../docs/10-dbc-sftp-tool.md)。

[`aoe-spread-switch/README.md`](aoe-spread-switch/README.md) 记录 2026-12-24 的后续更新：PlayerBots 从10升到50（运行时目标50..50、实际在线50）以及普通攻击/技能/远程 AoE 扩散统一开关默认关闭的部署、SQL 备份、自检日志与文件哈希。
