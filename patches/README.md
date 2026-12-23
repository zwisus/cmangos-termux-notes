# 补丁索引

| 路径 | 对象 | 是否上游源码改动 | 说明 |
|---|---|---|---|
| `eluna-cmangos/0001-gsoap-android-time.patch` | Eluna-CMaNGOS-Classic `dep/include/gsoap/stdsoap2.h` | 是，Android 编译兼容 | Android Bionic 无 `<sys/timeb.h>/ftime`，启用已有 gettimeofday 分支 |
| `classic-db/0001-installer-quote-empty-password.patch` | classic-db `InstallFullDB.sh` | 仅运行副本 | `-InstallAll` 自动路径参数加引号，使空密码保持参数位置 |
| `termux/sshd-on-termux-open.bashrc` | Termux `~/.bashrc` | 否，环境片段 | Termux 打开/交互式 shell 时按需启动 sshd |
| `eluna-cmangos/modules/0001-autoload-modules.patch` | 根 `CMakeLists.txt` | 是，mod 核心兼容层 | 自动发现 `modules/mod-*/CMakeLists.txt` 并加入构建 |
| `eluna-cmangos/modules/0002-loot-bulk-extension.patch` | `src/game/Loot/LootMgr.h/.cpp` | 是，mod 核心通用 API | 新增 `Loot::AutoLootAll()`、`Loot::HasPendingRoll()` |
| `eluna-cmangos/modules/0003-aoe-loot-hook.patch` | `src/game/Loot/LootHandler.cpp` | 是，mod 核心钩子 | `CMANGOS_MOD_AOE_LOOT` 保护下在 `ShowContentTo` 前调用独立模块 |
| `eluna-cmangos/mod-combat-spread/0001-outgoing-packet-hook.patch` | `src/game/Server/WorldSession.cpp` | 是，combat mod 核心钩子 | `CMANGOS_MOD_COMBAT_SPREAD` 保护下在 `SendPacket` 前调用模块出站桥 |
| `eluna-cmangos/compat/0001-speed-ack-float-tolerance.patch` | `src/game/MotionGenerators/MovementHandler.cpp` | 是，兼容修复 | 强制速度 ACK 浮点比较容差 `FLT_EPSILON` → `0.01f`，防止 `movement/speed.lua` 被误 kick |
| `eluna-cmangos/mod-playerbots-lua/0001-eluna-register-playerbots-table.patch` | `src/game/LuaEngine/LuaEngine.cpp` | 是，mod 核心扩展点 | `CMANGOS_MOD_PLAYERBOTS_LUA` 保护下在每个 Eluna state 注册 `PlayerBots` 全局表 |
| `eluna-cmangos/mod-playerbots-lua/0002-eluna-spell-weakptr-null-guard.patch` | `src/game/Spells/Spell.cpp`, `src/game/LuaEngine/ElunaTemplate.cpp` | 是，崩溃修复 | `Spell::GetWeakPtr` / `GetWeakPtrFor` 对空 `m_spellEvent` 或空 caster 不崩溃 |
| `eluna-cmangos/mod-playerbots-lua/0003-playerbots-item-spell-event.patch` | `src/modules/PlayerBots/playerbot/strategy/actions/UseItemAction.cpp` | 是，PlayerBots FetchContent 源码修复 | `BotUseItemSpell::ForceSpellStart` 把 `SpellEvent` 写回 `Spell::m_spellEvent`，修复 bot 施放物品技能触发 Eluna 空指针 SIGSEGV；该文件是 CRLF，建议 `git apply --ignore-space-at-eol` |

应用 gSOAP 补丁（在干净的上游源码根目录）：

```bash
git apply /path/to/0001-gsoap-android-time.patch
git diff --stat
```

classic-db 的修复仅在下载后的仓库副本上把 `InstallFullDB.sh` 复制为 `InstallFullDB.termux.sh` 后应用；没有向上游提交，也不影响数据库数据版本。原始源码完整地址见根目录 README。

AoE 模块的三个补丁应在上述 gSOAP 平台补丁之外，按编号顺序应用到上游 `ef43bba` 基线的核心源码；再把仓库的 `modules/mod-aoe-loot/` 复制到核心根 `modules/`。详见 [`docs/07-aoe-loot-mod.md`](../docs/07-aoe-loot-mod.md) 与 [`modules/mod-aoe-loot/README.md`](../modules/mod-aoe-loot/README.md)。

combat-spread 模块依赖共享的 `modules/0001-autoload-modules.patch`，另加 `mod-combat-spread/0001-outgoing-packet-hook.patch`；`scripts/install-combat-spread-mod.sh` 会处理这两个补丁并复制模块。speed 容差补丁是普通 Lua `movement/speed.lua` 在当前上游运行所需，详见 [`docs/08-server-lua-and-realhp.md`](../docs/08-server-lua-and-realhp.md) 与 [`docs/09-combat-spread-mod.md`](../docs/09-combat-spread-mod.md)。

PlayerBots 构建前先让 CMake FetchContent 拉取 `src/modules/PlayerBots`，再应用 `mod-playerbots-lua/0001`、`0002`、`0003` 三个补丁并把 `modules/mod-playerbots-lua/` 复制到核心根 `modules/`。0003 的 CRLF 目标可用 `git apply --ignore-space-at-eol`；0001/0002 是 LF。详见 [`docs/13-playerbots-and-lua-manager.md`](../docs/13-playerbots-and-lua-manager.md)。
