# Eluna-CMaNGOS-Classic on Termux — 过程记录

这不是 CMaNGOS、Eluna 或 classic-db 的代码 fork，也不分发它们的完整源码、游戏客户端数据或地图文件。

这个仓库只记录一次真实的 **把 Eluna-CMaNGOS-Classic 放到 Android/Termux 上原生编译、初始化数据库、加载中文补丁和地图、运行服务，并做一个可以从其他机器远程控制的 GUI** 的过程。重点是“做了哪些改变、为什么改、怎样验证”，方便以后复现或迁移。

> 仓库中的所有地址、账号、密码均为占位或已脱敏；真实配置、SSH 凭据、数据库/游戏口令、主机密钥和地图数据都留在本地，没有提交。

## 结果一览

| 环节 | 结果 |
|---|---|
| Termux 的 SSH 自启 | 在 `~/.bashrc` 中检测并在需要时启动 `sshd`；强制停止 Termux 再冷启动后 SSH 可重新登录。没有使用 Android `BOOT_COMPLETED`。 |
| 原生编译 | Android 17 / aarch64 / Termux 下用 Clang 21.1.8 + CMake + Ninja 编译成功。未修改源码时卡在 gSOAP 的 `<sys/timeb.h>`；加一个 8 行 Android 条件补丁后完整构建、安装通过。**不需要容器。** |
| 上游内容数据库 | 使用 `cmangos/classic-db`（`master`，提交 `9f8848e`）安装 `classicmangos`、`classiccharacters`、`classicrealmd`、`classiclogs`；安装脚本的自动模式有一个空参数引号问题，仅在使用副本中修正。 |
| 简体中文补丁 | 导入用户提供的 `classicmangos_zhcn_patch.sql.gz`，写入 NPC、物品、任务、法术、广播文本等简体中文列；仓库的 [`localization/`](localization/) 保存了原始补丁。 |
| 地图数据 | 本地已有 1.12 地图 `dbc/maps/mmaps/vmaps` 共 10,672 个文件、约 2.2 GiB，经压缩后上传到设备并检查哈希、文件数；**地图文件本身未上传到本仓库。** |
| 运行 | MariaDB 13.1.2 监听 `0.0.0.0:3306`；`realmd` 监听 `3724`，`mangosd` 监听 `8085`，均启动并返回正常的登录/世界握手。 |
| 远程控制 GUI | 将原先依赖 Ubuntu `systemd/sudo/screen` 的 Tkinter 控制台移植为“客户端 SSH + Termux 代理 + tmux 控制台”；保留状态卡片、启停、日志、GM 命令输入，另加无图形界面的 CLI。 |
| AoE 一键拾取 mod（新增） | 从 `custom-classic-mods` 的 `6c8a17396d` 拆出 AoE 拾取：核心只保留 3 个补丁（4 个文件、+73/-0 行），全部策略代码在独立 `modules/mod-aoe-loot/`；已在独立 Termux 副本编译链接成功，游戏内行为留给用户手动测试。 |
| 服务端 Lua 脚本（本次） | 从 `custom-classic-mods` 安装 17 个非 item 词条 Lua：BuffExtend、DebuffClean、Paladin、PlayerTick/Cd、物品查询覆盖（空配置）、Speed、Pet、Reward、PlayerService、WeaponSkill、Hearthstone 等；item/affix 及其 SQL/插件全部排除。 |
| 群体攻击 C++ mod（本次） | `modules/mod-combat-spread/`：WorldSession 出站包钩子（C++）+ 原分支 `spell_spread.lua` / `melee_spread.lua` 两条规则；仅转发 `SMSG_ATTACKERSTATEUPDATE` 给 Eluna。已编译、安装、启用并重启服务。 |
| RealHP（本次） | 客户端 AddOn 与分支逐字节一致并归档到 `addons/RealHP/`；服务端 `Visibility.FogOfWar.Health=2` 已配置并重启生效。另修复非战斗加速触发的 speed ACK 浮点容差 kick。 |
| DBC 编辑器 SFTP（本次） | `F:\wowtools\dbc` 新增 Termux SFTP：远程 DBC 目录、拉取全部 157 个 `.dbc`、测试连接、保存后上传带 `.bak` 与原子改名；公开脱敏源码在 `tools/spell-dbc-editor/`，真实配置和缓存未上传。 |
| Termux 手动一键启动 | 家目录 `~/start-cmangos.sh`：由用户手动执行，一次启动 MariaDB + realmd + mangosd 并等 `World initialized`，flock 防重复。**不会随 Termux 启动**：`.bashrc` 自动启动已按要求移除，只保留 sshd 自启。 |
| 背包容量/堆叠 SQL（新增） | 普通背包 `ContainerSlots +6`（83 个，4–30→10–36；排除箭袋/弹药/灵魂/草药/附魔包）；所有 `stackable>1` 改 200（2319 行）。已应用到 live DB 并验证重复执行幂等；详见 `docs/12-bag-capacity-and-stack-sql.md`。 |
| PlayerBots + Lua 管理器（新增） | 源码启用 PlayerBots，初始10个随机 bot 稳定后已按用户要求加到 **50个（当前在线50）**；独立 `mod-playerbots-lua` 把 34 个管理函数和作弊位常量注册到 Lua 全局 `PlayerBots`；物品 `50000 机器人管理器`（炉石复制、换图标、无描述 Dummy Spell 18282）通过 **原生 Item Gossip 对话窗口** 提供可点击多级菜单（列表翻页/选择、动作、指令、全局、13 个作弊开关、诊断、弹窗输入、结果页），点击物品不再往聊天栏刷一大堆文本。另修了 bot 物品施法触发 Eluna SIGSEGV 和超长启动日志导致脚本误报超时。详见 `docs/13-playerbots-and-lua-manager.md`。 |
| AoE 攻击脚本开关（新增） | `mod-combat-spread` 的普通攻击（近战白字）、技能、远程（自动射击/魔杖/投掷）扩散原先一直生效；现加统一开关，**总开关默认关闭**，分类可单独开关。管理器窗口主菜单“AoE 攻击脚本”或聊天 `!aoe` / `!aoe on|off|status` 控制，状态持久化到 `lua_scripts/combat/aoe_attack_switch.state`，各 Eluna state 1秒内同步。详见 `modules/mod-combat-spread/README.md` 和 `verification/aoe-spread-switch/README.md`。 |

## 目录

```text
.
├── README.md                        总览
├── CHANGES.md                       改了什么：上游补丁、主机配置、GUI 变更清单
├── docs/
│   ├── 01-ssh-startup.md           Termux 启动时拉起 sshd
│   ├── 02-native-build.md          Termux 原生编译过程与 gSOAP 补丁
│   ├── 03-database-localization.md classic-db、日志与中文补丁覆盖
│   ├── 04-runtime-services.md      运行配置、数据库/网络变更、启停与验证
│   ├── 05-map-data.md              地图文件清单与传输记录（文件未上传）
│   ├── 06-remote-gui.md            GUI 从 systemd/screen 到 SSH/tmux 的移植
│   ├── 07-aoe-loot-mod.md          AoE 拾取 mod 化拆分、接入与上游同步方法
│   ├── 08-server-lua-and-realhp.md 服务端 Lua 安装/排除项、SQL、RealHP、C++ 速度容差
│   ├── 09-combat-spread-mod.md     群体攻击 C++ mod 设计、构建、部署
│   ├── 10-dbc-sftp-tool.md         DBC 工具新增 SFTP 的实现、本机配置、测试
│   ├── 11-termux-game-autostart.md 手动启动数据库和游戏服务；不随 Termux 自动启动
│   ├── 12-bag-capacity-and-stack-sql.md 普通背包 +6、可堆叠物品统一 200 的 SQL 补丁
│   └── 13-playerbots-and-lua-manager.md PlayerBots 启用、Lua 桥、机器人管理器物品
├── modules/
│   ├── mod-aoe-loot/               AoE 拾取独立模块（源码、CMake、说明）
│   ├── mod-combat-spread/          群体攻击 C++ 出站桥 + 两条 Lua 规则
│   └── mod-playerbots-lua/         PlayerBots Eluna API 桥 + 50000 管理器 Lua 菜单
├── lua/server/                     本次安装的 17 个普通服务端 Lua（按原分支目录）
├── addons/RealHP/                  客户端真实血量 AddOn（与分支一致）
├── sql/mangos/                     Paladin 依赖的自定义法术 SQL
├── tools/spell-dbc-editor/         1.12 DBC 编辑器 + SFTP（脱敏源码）
├── patches/
│   ├── eluna-cmangos/              原生编译用的 gSOAP Android 兼容补丁
│   │   ├── modules/                AoE/共享模块加载的核心补丁
│   │   ├── mod-combat-spread/      WorldSession 出站包钩子补丁
│   │   ├── mod-playerbots-lua/     Eluna 注册点、Spell weakptr 防护、PlayerBots SpellEvent 修复
│   │   └── compat/                 speed ACK 浮点容差兼容修复
│   ├── classic-db/                 使用副本的安装脚本书写修正
│   └── termux/                     sshd 启动片段
├── localization/                   用户提供的汉化补丁原件与说明
├── gui/                            移植后的 GUI、CLI、Termux 控制代理与文档
├── configs/                        脱敏后的配置示例和变更说明
├── scripts/                        安装 mod 的脚本；termux/ 下为设备启动脚本
└── verification/                   构建日志、运行冒烟输出和核验摘要
```

## 上游版本与来源

- 核心：[Eluna-Ports/Eluna-CMaNGOS-Classic](https://github.com/Eluna-Ports/Eluna-CMaNGOS-Classic)，`master` 提交 `ef43bbaeb951dfd628aac6b61512916ac8d6d62b`。
- Eluna 子模块：`1b06f28ff3a00054d915d824c725fb4283fee74d`。
- PlayerBots 模块：`cmangos/playerbots`，`master` commit `dd197baded11a517c3f56e81b24abd866f2c349c`（CMake FetchContent 拉取，不 vendoring）。
- 数据库：[cmangos/classic-db](https://github.com/cmangos/classic-db)，`master` 提交 `9f8848e66d1abe778e21a3d2c190156613cdf63b`。
- 汉化补丁：由仓库所有者提供，原文件见 [`localization/`](localization/)；其来源和范围以补丁自带说明为准。
- 控制台最初版本：用户本地已有的 `cmangos_gui.pyw`；本仓库的 [`gui/`](gui/) 是移植后的衍生版本，没有上传原始私人配置。

## 阅读顺序

1. 先看 [变更清单](CHANGES.md)，快速了解哪些是上游源码改动、哪些是 Termux 环境改动。
2. [Termux 原生编译](docs/02-native-build.md) 说明为什么只需要一个很小的 Android 兼容补丁。
3. [数据库与汉化](docs/03-database-localization.md) 记录数据来源、安装顺序和实测覆盖。
4. [运行配置](docs/04-runtime-services.md) 与 [地图数据](docs/05-map-data.md) 记录如何把服务真正启动。
5. [远程 GUI](docs/06-remote-gui.md) 和 [`gui/README.md`](gui/README.md) 说明怎样从另一台局域网机器或经 VPN/端口转发安全控制。
6. 新增的 [AoE 一键拾取模块](docs/07-aoe-loot-mod.md)：哪些改主源码、哪些独立维护、如何接入以及上游更新时如何 rebase。
7. [服务端 Lua 与 RealHP](docs/08-server-lua-and-realhp.md)：本次安装/排除了哪些脚本、SQL 依赖、C++ 兼容修复和 live 验证。
8. [群体攻击 mod](docs/09-combat-spread-mod.md) 与 [DBC 编辑器 SFTP](docs/10-dbc-sftp-tool.md)。
9. [Termux 手动启动游戏服务](docs/11-termux-game-autostart.md)：`~/start-cmangos.sh` 手动一起启动数据库与游戏服务；不随 Termux 自动启动。
10. [背包与堆叠 SQL 补丁](docs/12-bag-capacity-and-stack-sql.md)：筛选条件、影响数量、幂等和备份。
11. [PlayerBots 与机器人管理器](docs/13-playerbots-and-lua-manager.md)：启用过程、Termux 配置、SQL、Lua API、物品 50000、崩溃修复和验证。

## 许可与声明

- 本仓库是过程记录和配套脚本，不是官方项目，也不代表 CMaNGOS、Eluna 或暴雪。
- 上游源码、数据库内容和汉化文本的版权/许可归各自作者；补丁和片段保留其原有归属。完整源码请从对应上游仓库获取。
- 地图、DBC、vmaps、mmaps 等由客户端数据提取或衍生的内容没有提交，也不应随本记录仓库分发。
- 若要复现到公网环境，请自行生成强 SSH/数据库凭据并启用密钥认证；不要照搬示例中的占位口令或弱默认口令。
