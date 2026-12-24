# 变更清单

本页回答“我们具体改变了什么”。原则是尽量少改上游、把平台差异限制在可回滚的配置/补丁里，不建立代码 fork。

## 1. 上游 Eluna-CMaNGOS-Classic

实际修改的文件只有一个：

| 文件 | 变更 | 原因 |
|---|---|---|
| `dep/include/gsoap/stdsoap2.h` | `+8` 行，位于 `#ifndef WITH_LEAN` 下 | Android Bionic 没有 `<sys/timeb.h>` / `ftime()`；在 `__ANDROID__` 下取消旧宏并启用已有的 `HAVE_GETTIMEOFDAY` 分支 |

补丁：[`patches/eluna-cmangos/0001-gsoap-android-time.patch`](patches/eluna-cmangos/0001-gsoap-android-time.patch)。

其他均未改：业务 C++、CMakeLists、Eluna 子模块、Lua、Boost、MariaDB、OpenSSL 都保持上游版本。构建时用的是 Release、PCH ON、`BUILD_ELUNA=ON`，地图提取器及 PlayerBots/AHBot 等可选模块关闭。

## 2. classic-db 安装脚本（仅运行副本）

上游 `InstallFullDB.sh` 的自动安装把空 root 密码放在未加引号的 `$3` 中，Termux bash 下参数丢失并误把确认值当密码。复制成 `InstallFullDB.termux.sh` 后只给这组参数加引号：

```diff
- if ! auto_script_create_all $2 $3 $4; then
+ if ! auto_script_create_all "$2" "$3" "$4"; then
```

补丁：[`patches/classic-db/0001-installer-quote-empty-password.patch`](patches/classic-db/0001-installer-quote-empty-password.patch)。这不是对上游数据内容的修改。

## 3. Termux 主机环境

- 安装编译/运行依赖：`git`、`build-essential`、`cmake`、`ninja`、`ccache`、`boost`/`boost-headers`/`boost-static`、`mariadb`/`mariadb-static`、`readline`、`zlib-static`、`perl`、`tmux`。
- 新建 `~/.bashrc`，让交互式 Termux shell 在 `sshd` 未运行时启动它。没有安装或保留 Termux:Boot；Android 开机广播方案被明确否定并回滚。
- MariaDB 数据目录沿用包初始化的位置；新增 `/data/data/com.termux/files/usr/etc/my.cnf.d/eluna.cnf` 指向自定义配置：
  - `bind-address=0.0.0.0`、`port=3306`；
  - `pid-file`、`log-error` 指向运行时目录；
  - `max-allowed-packet=64M`、`innodb-buffer-pool-size=512M`；
  - 删除默认匿名 `''@'localhost'` 数据库账户。
- 数据库账户 `mangos@%` 只授予四个游戏库所需权限。其密码由操作者本地保存；本仓库不记录真实密码。
- 安装 `tmux 3.8a`，用 `realmd`、`mangosd` 两个独立会话托管游戏服务。

## 4. 运行时配置与数据

- 安装前缀：`~/eluna-build/install-termux`；运行时目录：`~/eluna-runtime`。
- 将安装生成的 `.dist` 模板复制为实际配置：`realmd.conf`、`mangosd.conf`、`anticheat.conf`，随后设置数据库连接、绝对路径、PID、日志、端口及 Eluna 路径（详见 [`docs/04-runtime-services.md`](docs/04-runtime-services.md) 和 [`configs/`](configs/)）。
- `mangosd.conf`：
  - `DataDir` 指向解压后的 `~/eluna-runtime/data`；
  - `Console.Enable` 最终为 `1`，由 tmux 提供真实 PTY，从而支持远程发送 GM 命令；
  - `Ra.Enable` 与 `SOAP.Enabled` 保持关闭，不额外暴露管理接口；
  - 实机日志写入 `~/eluna-runtime/logs/mangosd.log`，控制台 PTY 由 `tmux pipe-pane` 捕获到 `mangosd-console.log`。
- `realmlist`：Realm 名字改为 `Eluna Classic`，对外公布端口 `8085`，公布地址改为服务器局域网地址（仓库用占位符）。实际 `realmd` 认证端口 `3724`。
- 实机把数据库 `mangos` 口令改成操作者指定的弱口令；**公开仓库不写入该值**，示例一律用 `CHANGE_ME`。对公网使用时应恢复强密码。
- 删除 `realmd.sql` 预置的 `ADMINISTRATOR/GAMEMASTER/MODERATOR/PLAYER` 演示账号（密码与用户名相同），创建随机密码专用 GM 账号；真实账号密码不进入仓库。
- 新增 `~/eluna-runtime/gui/ctl.sh`、`pane.sh`；原有 `start-all.sh` 等改薄为调用同一代理，避免两套启停逻辑冲突。
- 导入 classic-db、核心更新、DBC/ScriptDev2/ACID、locales、用户提供的简体中文补丁；部署本地地图数据。地图和编译二进制均**没有**上传到仓库。

## 5. 控制 GUI

原始 `cmangos_gui.pyw` 的控制路径与移植后的对照：

| 能力 | 原版（Ubuntu VM） | 移植版（Termux） |
|---|---|---|
| 状态来源 | `status.sh` 中 `systemctl`、`sudo mysql` | `gui/ctl.sh status`：socket ping、PID、`/proc` uptime、characters 查询 |
| 启动/停止/重启 | `sudo -n systemctl … mangos-realmd/mangos-worldd` | SSH 调 `ctl.sh start/stop/restart`；内部 `tmux new-session`、`SIGTERM`、等待优雅退出 |
| mangosd 控制台输入 | `screen -S mangosd -X stuff` | base64 传给代理；解码后 `tmux send-keys -l`，再发 Enter |
| 世界服控制台输出 | `bin/mangosd.console.log` | `logs/mangosd-console.log`，由 `tmux pipe-pane` 记录 PTY（包含输入回显） |
| 登录服控制台输出 | `bin/realmd.console.log` | `logs/realmd-console.log`，同样由 tmux 捕获 |
| 文件日志页 | `bin/Server.log` | `logs/mangosd.log` |
| 配置 | `host/port/user/password/bin/realm*_port...` | 新增 `key_file`、`remote_dir`、`known_hosts` 固定；默认地址改为占位 |
| SSH 安全 | `AutoAddPolicy`，仅密码 | `known_hosts` TOFU 固定主机公钥；可选 OpenSSH 私钥文件（密码栏可填口令） |
| 输出清理 | 只去 `\r` | 额外剥离 ANSI 转义，保留中文 |
| 线程安全 | 工作线程调用 `root.after`；`busy` 在后台改 | 所有 UI 更新经队列/主线程；关闭时停止事件和 tail 通道 |
| 命令行 | 仅原 GUI；另有私人 `tools/console.py` | 新增可公开的 `cmangos_cli.py`：`status/start/stop/restart/send` |

公共源码/脚本见 [`gui/`](gui/)；架构、部署和使用见 [`gui/README.md`](gui/README.md) 与 [`docs/06-remote-gui.md`](docs/06-remote-gui.md)。

## 6. 没有上传的东西

- 地图/DBC/模型文件（`dbc`、`maps`、`mmaps`、`vmaps`）。
- 编译出的 `mangosd`/`realmd`/Lua 动态库、安装树归档或数据库备份。
- 真实 `cmangos_gui.json`、SSH/数据库/游戏密码、私钥、`known_hosts` 主机密钥、带私有地址的运行日志。

这样仓库保持为可审核的“过程与改变”记录，而不是可运行的完整游戏发行包或源码镜像。

## 7. 新增：AoE 一键拾取 mod 化（2026-12-21）

来源是 `custom-classic-mods` 分支的 `6c8a17396d`，不改写原分支，只取 AoE 功能移植到当前上游 `ef43bba`：

- 独立模块 `modules/mod-aoe-loot/`：扫描半径、上限、筛选、入包/金币/状态处理全在模块内，自带走查与说明。
- 根 `CMakeLists.txt`：+14 行，自动发现 `modules/mod-*/CMakeLists.txt`；没有模块目录时不启用任何功能。
- `LootMgr.h/.cpp`：+4/+43 行，仅通用批量拾取 API `Loot::AutoLootAll(Player*)` 和 `Loot::HasPendingRoll()`。
- `LootHandler.cpp`：+12 行，在 `CMANGOS_MOD_AOE_LOOT` 宏保护下、`ShowContentTo` 之前调用 `ModAoeLoot::OnLootCorpseOpened()`。
- 核心补丁合计 **4 文件、+73/-0 行**，分 3 个编号补丁独立保存；`scripts/install-aoe-mod.sh` 可一次应用。模块 CMake 可 `-DBUILD_MOD_AOE_LOOT=OFF` 关闭。
- 独立 Termux 副本构建 582 步 rc=0，模块对象已编译、链接、安装到独立前缀；未替换运行中的服务，未做游戏内手动行为测试（由用户测试）。
- 细节、上游 rebase 分支建议、原始语义边界见 [`docs/07-aoe-loot-mod.md`](docs/07-aoe-loot-mod.md)。

## 8. 服务端 Lua、SQL 与 RealHP（2026-12-21 本轮）

- 从 `custom-classic-mods` 筛选 17 个普通服务端 Lua 归档到 `lua/server/`，已复制到 live `~/eluna-build/install-termux/bin/lua_scripts`；Eluna 重启后加载 22 个脚本（19 个自定义 Lua + 3 个 ext），无 Lua 报错。
- 排除 `item/affix.lua`、`contrib/addons/ItemAffix/`、`test_affix_effects.lua`、`item_custom_data` SQL、自定义 Eluna 的 Item custom data C++ API；保留与词条无关、当前空配置的 `item/custom_tooltip.lua`。
- 应用 `sql/mangos/z9999_01_mangos_custom_spells.sql`：`classicmangos.spell_template` 新增 50000 十字军打击并替换 20154 正义圣印行；执行前备份受影响旧行。
- 服务端 `mangosd.conf` 的 `Visibility.FogOfWar.Health` 从 0 改为 2，配合客户端 RealHP；`F:\wow112\Interface\AddOns\RealHP` 已与分支版本一致，归档到 `addons/RealHP/`。
- 新增 speed ACK 容差补丁 `patches/eluna-cmangos/compat/0001-speed-ack-float-tolerance.patch`：`MovementHandler.cpp` 的 `FLT_EPSILON` → `0.01f` yard/s，解决非战斗加速脚本被客户端浮点舍入 kick 的问题。
- 部署前备份 live `lua_scripts/`、`mangosd`、`mangosd.conf`；重启后新 `mangosd`/`realmd` PID 30685/30850，`World initialized`。详见 [`docs/08-server-lua-and-realhp.md`](docs/08-server-lua-and-realhp.md)。

## 9. 群体攻击：`mod-combat-spread`

- 新增独立模块 `modules/mod-combat-spread/`：`src/mod-combat-spread.cpp` C++ 出站桥 + `lua/combat/spell_spread.lua`、`melee_spread.lua`。
- 核心补丁 `patches/eluna-cmangos/mod-combat-spread/0001-outgoing-packet-hook.patch` 只改 `WorldSession.cpp`（+12 行）：在 `SendPacket` 前受 `CMANGOS_MOD_COMBAT_SPREAD` 保护调用模块；模块只把 `SMSG_ATTACKERSTATEUPDATE` 交给 Eluna `OnPacketSend`。
- CMake 自动发现 `mod-aoe-loot` 与 `mod-combat-spread` 均 enabled；`cmake --install` 把两条 Lua 规则装到 `bin/lua_scripts/combat/`；已编译链接（437 步 + speed 修复 4 步增量）、安装并重启 live，`nm` 找到 `ModCombatSpread::OnOutgoingPacket` 与 `ModAoeLoot::OnLootCorpseOpened`。
- 当前 live `mangosd` 同时包含 AoE mod、combat-spread mod、speed 容差修复；SHA-256 `cb3ed379e358b7b4a1c68617e584028ce131bee87fd751abcc6fce718177a92c`。详见 [`docs/09-combat-spread-mod.md`](docs/09-combat-spread-mod.md)。

## 10. DBC 编辑器新增远程 SFTP

- `F:\wowtools\dbc`（CMaNGOS 1.12）新增 `sftp_sync.py`，`SpellDbcTool.pyw` 增加启用/主机/端口/用户/密码/远程目录/测试/拉取/上传及自动拉取、自动上传选项；`editor_dialog.py` 与 `skill_line_ability.py` 保存后自动推送对应 DBC。
- 本机配置指向 Termux `<termux-lan-ip>:8022`（文档占位 `192.0.2.4`）、远程 `/data/data/com.termux/files/home/eluna-runtime/data/dbc`，本地缓存 `server_dbc_cache`；真实 `spell_dbc_tool.json` 与缓存不入库。
- 实测 SFTP 测试 157 个 `.dbc`/28,000,278 字节；首次拉取 157 个，第二次全部 unchanged；隔离远程目录上传带 `.bak.时间戳` 并原子替换成功，无临时残留；SQL schema 159 列检查通过。
- 脱敏可运行副本归档在 `tools/spell-dbc-editor/`（含 example 配置，无真实密码/缓存）。详见 [`docs/10-dbc-sftp-tool.md`](docs/10-dbc-sftp-tool.md)。

## 11. Termux 手动一键启动游戏服务器与数据库（不随 Termux 自动启动）

- 设备 `$HOME/start-cmangos.sh`（0700）：用户手动执行，通过 `ctl.sh start` 一次启动 MariaDB :3306、realmd :3724、mangosd :8085，等待 `World initialized` 后输出 READY；重复执行幂等。
- **最终状态：不随 Termux 启动。** 20:59 用户明确要求数据库和 mangos 服务器都不要自动启动，改用脚本手动启动。已从 `~/.bashrc` 移除此前加入的 `CMANGOS_GAME_AUTOSTART` 块；`.bashrc` 只保留原 sshd 自启。自动启动片段已从仓库删除；备份在 `~/.termux/bashrc.before-removing-game-autostart.bak`。
- 使用 `flock -n` 防并发启动；修复了子进程继承 fd 9 导致锁不释放的问题（调用 `ctl.sh` / `termux-wake-lock` 时 `9>&-`）。日志在 `~/eluna-runtime/logs/start-cmangos.log`。
- 移除自动启动后验证：模拟打开交互式 shell，`autostart.log` mtime 不变、没有 launcher 进程被拉起；手动脚本保留可用，锁持有者 0。
- 启用 PlayerBots 后发现启动日志超过 500 行会把旧的 `tail -n 500 | grep World initialized` 埋掉，导致脚本误报 45s 超时；改为记录启动前日志字节偏移、只查本次新增（或已运行同 PID 的既有 marker），并把等待上限改为 300 秒。2026-12-24 在已运行的新 PlayerBots 服务上重跑脚本：立即输出 READY，退出码 0。
- 归档：[`scripts/termux/start-cmangos.sh`](scripts/termux/start-cmangos.sh)；说明见 [`docs/11-termux-game-autostart.md`](docs/11-termux-game-autostart.md)。

## 12. SQL 补丁：普通背包容量 +6、可堆叠物品统一 200

- 新增 `sql/mangos/z20261221_01_mangos_bag_capacity_plus6_stackable_200.sql`。
- 普通背包条件 `class=1 AND subclass=0 AND BagFamily=0 AND ContainerSlots>0`；83 个背包容量从 4–30 变为 10–36，总容量 882→1380。箭袋/弹药袋（class 11）、灵魂袋（subclass 1）、草药包（subclass 2）、附魔包（subclass 3）、BagFamily 非 0 的容器全部排除。
- `stackable > 1` 的 2319 行全部设为 200（包含原有 250/255 的 88 行降到 200）；`stackable=1` 的非堆叠物品不动。
- 用 `custom_sql_patch_history` 做一次性标记；live 上连续执行两次验证幂等。应用前完整 `item_template` 备份在设备 `~/eluna-runtime/backups/bag-stack-sql-20261221_192441/item_template_before.sql.gz`。
- 详见 [`docs/12-bag-capacity-and-stack-sql.md`](docs/12-bag-capacity-and-stack-sql.md)。

## 13. PlayerBots、Eluna Lua API 桥与机器人管理器物品 50000

- CMaNGOS `ef43bba` 上开启 `BUILD_PLAYERBOTS=ON`；CMake FetchContent 拉取 `cmangos/playerbots` commit `dd197baded11a517c3f56e81b24abd866f2c349c`。全量 1064 目标构建成功，生成 live `mangosd`。
- 应用 PlayerBots 的上游 characters（6 文件）、world（3 文件）和 world/classic（5 文件）SQL；先停 mangosd/realmd 并完整备份 classicmangos/classiccharacters/classicrealmd 到 `~/eluna-runtime/backups/playerbots-enable-20261224_073246/`。
- Termux 配置：Enabled=1、随机 bot=10、账号池=10、等级1–60、经典地图0,1、AhBot disabled。首次缓存构建约6分4秒，之后启动21秒；自动创建10个RNDBOT账号共90个离线bot角色，实际在线10个，RSS约1.1GB。日志见 `verification/playerbots/`。
- 新模块 `modules/mod-playerbots-lua/`：C++ Eluna 桥在每个 Lua state 注册全局 `PlayerBots`，34 个函数覆盖状态/列表、`HandlePlayerbotCommand` 原生命令、玩家与随机 bot 的管理、复活/刷新/换装/随机化/传送/策略/移除/作弊/召唤/诊断、批量动作、运行时人口/活动率、远程命令与帮助；`PlayerBots.CHEAT` 为 BotCheatMask 常量。
- 新物品 SQL `sql/mangos/z20261224_01_mangos_playerbot_manager_item.sql`：`item_template.entry=50000`（未占用），复制炉石 6948，名称 `机器人管理器`，displayid=15150（Gnomish Universal Remote），spellid_1=18282（已有 `Dummy Spell/假人法术`，无描述、无光环、不实际施放），description 空。初版 Lua 用 `ITEM_EVENT_ON_USE` 返回 false 并显示 `!bots` 文本菜单（**已由 13.1 的原生对话窗口替换**）；SQL 幂等并已连续执行两次，GM 邮件送到角色 `大领主` 1 件（mail 1/item_instance 2087）。
- 修复实机崩溃：PlayerBots `BotUseItemSpell::ForceSpellStart` 的 SpellEvent 没赋回 `Spell::m_spellEvent`，Eluna `OnSpellCast` 推送 spell userdata 时空指针 SIGSEGV。补丁 `0003-playerbots-item-spell-event.patch` 补赋值；`0002-eluna-spell-weakptr-null-guard.patch` 给 `Spell::GetWeakPtr` / `GetWeakPtrFor` 加空保护。重编增量7步、部署新二进制并启动成功。
- `~/start-cmangos.sh` 就绪检测改为日志字节偏移/300秒上限，避免 PlayerBots 超长日志把 `World initialized` 挤出 tail-500 导致误报。手动脚本仍不随 Termux 自启；已在新服务上验证幂等运行 READY。
- 详见 [`docs/13-playerbots-and-lua-manager.md`](docs/13-playerbots-and-lua-manager.md)、[`modules/mod-playerbots-lua/README.md`](modules/mod-playerbots-lua/README.md)、[`verification/playerbots/README.md`](verification/playerbots/README.md)。

### 13.1 管理器改为原生对话窗口（gossip，v2.0-gossip）

- 第一版物品点击使用 `ITEM_EVENT_ON_USE` 向聊天栏打印文本菜单，用户实测反馈“不是对话窗口，聊天栏一大堆信息”。已重写 `modules/mod-playerbots-lua/lua/playerbots_manager.lua` 为 **Item Gossip**：`RegisterItemGossipEvent(50000, GOSSIP_EVENT_ON_HELLO/SELECT)`，HELLO 返回 false 取消 18282 施法并打开 `SMSG_GOSSIP_MESSAGE` 窗口；不再调用 `SendBroadcastMessage` 打菜单。
- 新增 `sql/mangos/z20261224_02_mangos_playerbot_manager_gossip_ui.sql`：在 `npc_text` 59100..59110 和 `locales_npc_text` loc4(zhCN) 写入中文窗口标题，应用前备份两表并验证幂等。live 执行 `.reload npc_text` + `.reload eluna` 热更新，无踢人/重启。
- 对话窗口主菜单和子页：状态、我的/随机机器人列表（8/页翻页，点名字选中）、单机器人动作、随机重生子菜单、延迟输入、二次确认移除/删除、下指令（13快捷+自定义输入）、全局管理（人口±5/精确输入、活动±10/输入、全体动作、重载）、13 个 cheat 独立开关+ALL/NONE、诊断、添加/收回/按名字选择/创建/原始命令的弹窗输入、结果输出页、帮助/API。短提示只用居中 `SendNotification`，长结果在窗口内显示最多20行。
- live 客户端实测日志：`gossip hello player=大领主 item=50000`，随后 `gossip select action=9/1/2001/2002/4`（帮助/主菜单/随机列表页/下指令），没有脚本错误，也没有聊天菜单输出。文档/模块说明/验证已同步为窗口版。

### 13.2 随机机器人提升到50 + AoE 攻击脚本总开关（默认关闭）

- 用户要求在10个随机 bot 稳定基础上“加到50个”。live `aiplayerbot.conf` 的 `MinRandomBots`/`MaxRandomBots` 改为50（保留账号池10、地图0,1、等级1–60）；先备份旧配置，再用临时脚本在 world thread `PlayerBots.ReloadConfig()` 热读，未重启/未踢人。运行时 `target=50..50 max_allowed=50`。上游异步登录会超登：先多出1个（51），用 `RandomCommand("logout Grusotre")` 下线；随后登录队列继续补到59，队列稳定后一次性把9个超额 bot `logout`（都只下线不删角色），回落到50。再观察30秒并删除临时脚本/`.reload eluna` 后仍稳定在线50个 RNDBOT + 1 真人，`ctl.sh status players=51`，`bot_count=50`。RSS约0.52GB、available约7.6GB，未见错误。仓库 `configs/aiplayerbot.termux.overrides.conf` 同步50。
- 用户要求“我的aoe攻击脚本加个开关，默认关闭，包含普通攻击，技能，远程”。新增 `modules/mod-combat-spread/lua/combat/aoe_attack_switch.lua`（安装为 `bin/lua_scripts/combat/aoe_attack_switch.lua`）：模块 `_G.AOEAttackSwitch`，总开关 `enabled` **默认 false**，分类 `melee`/`spell`/`ranged` 默认 true 但都受总开关约束。状态文件 `combat/aoe_attack_switch.state` 是唯一跨 Eluna map states 的持久化来源，`os.time` 缓存每秒重读、临时文件+`os.rename`写入；缺文件/缺字段回退总开关false。
- `melee_spread.lua`（普通攻击/近战白字）和 `spell_spread.lua`（技能/法术）均在事件入口和延迟50ms回调检查开关；`spell_spread` 把远程自动攻击 75/5019/2764 分到 `ranged`，其他技能走 `spell`。`CFG.enabled=false`也写明默认。关闭时直接 return。无需重编译。
- 可操作入口：① 管理器窗口主菜单新增“AoE 攻击脚本：总开关 关（默认）| 已启用分类 3/3（点击管理）”，子页可分别切换总开关、普通攻击、技能、远程并显示是否生效；② 聊天 `!aoe`（切总开关）、`!aoe on|off|status`（只回一条居中提示）；③ 直接编辑 state 文件。仓库样本 `configs/aoe_attack_switch.state`：`enabled=0, melee=1, spell=1, ranged=1`。
- 新 SQL `sql/mangos/z20261224_03_mangos_aoe_spread_gossip_header.sql`：`npc_text`/`locales_npc_text` 59111 标题，备份两表再应用，连续执行两次仍1行、history1。live 热 `.reload npc_text` + `.reload eluna`；三张地图 boot 日志均 `AoE switch boot: master=false melee=true spell=true ranged=true`。live 写入自检只切换分类 melee 0→1，总开关始终false，最终文件恢复默认，无扩散启用。源码模块与 notes 仓库已同步。详见 docs13、`modules/mod-combat-spread/README.md`、`verification/aoe-spread-switch/README.md`。
