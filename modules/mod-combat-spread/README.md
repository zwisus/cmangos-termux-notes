# mod-combat-spread

群体攻击扩散 mod：把玩家对单个敌人的伤害技能和近战白字普攻扩散到 40 码内、已在战斗中的其他敌对生物。逻辑移植自 `zwisus/Eluna-CMaNGOS-Classic` 的 `custom-classic-mods` 分支：

- `contrib/lua_scripts/combat/spell_spread.lua`（提交 `534dd34008`）
- `contrib/lua_scripts/combat/melee_spread.lua`（同一提交）
- 出站包 Eluna 钩子（提交 `008997eca5`，上游 `WorldSession.cpp` 原本只接了入站包）

## 为什么是 C++ mod + Lua 规则

技能扩散只需要 Eluna 已有的 `on_spell_cast` 事件；近战白字不是法术，必须从核心广播的 `SMSG_ATTACKERSTATEUPDATE` 出站包捕获。原分支把 `Eluna::OnPacketSend` 接到 `WorldSession::SendPacket`，否则 `melee_spread.lua` 的 `RegisterPacketEvent(..., on_send)` 永远不会触发。

本 mod 把 C++ 连接层和两份 Lua 规则都收在 `modules/mod-combat-spread/`：

```text
modules/mod-combat-spread/
├── CMakeLists.txt
├── include/mod-combat-spread.h
├── src/mod-combat-spread.cpp       C++：仅将 SMSG_ATTACKERSTATEUPDATE 送给 Eluna OnPacketSend
└── lua/combat/
    ├── spell_spread.lua            技能扩散规则
    └── melee_spread.lua            近战白字扩散规则（需要上面的 C++ 出站钩子）
```

核心只新增一个受宏保护的钩子：

```cpp
#ifdef CMANGOS_MOD_COMBAT_SPREAD
#include "mod-combat-spread.h"
#endif

// WorldSession::SendPacket, just before m_socket->SendPacket(packet)
#ifdef CMANGOS_MOD_COMBAT_SPREAD
if (!ModCombatSpread::OnOutgoingPacket(this, packet))
    return;
#endif
```

补丁：[`patches/eluna-cmangos/mod-combat-spread/0001-outgoing-packet-hook.patch`](../../patches/eluna-cmangos/mod-combat-spread/0001-outgoing-packet-hook.patch)。
另外依赖上一阶段已经提供的共享模块自动发现补丁 [`0001-autoload-modules.patch`](../../patches/eluna-cmangos/modules/0001-autoload-modules.patch)。

与原分支的差别：原提交把所有出站包都交给 Eluna；本 mod 的 C++ 只转送 `SMSG_ATTACKERSTATEUPDATE`（近战扩散唯一需要的包），避免给其他高频出站包增加 Eluna 查找开销。Lua 钩子协议、包解析、扩散规则和配置未改。

## 规则（来自原脚本）

- 范围 40 码，延迟 50ms，让主目标先完成结算；只选存活、可攻击、在战斗中、有 LOS、非原目标的其他敌对生物。
- `spell_spread.lua`：监听玩家真正按键施放的 `on_spell_cast`（`skipCheck=false`）；内置 1539 个左右单体伤害法术 ID 白名单，按职业/法术被动施放同法术；审判按施放瞬间的圣印选择对应伤害型审判；引导、AoE、链式等不在表内。
- `melee_spread.lua`：监听 `SMSG_ATTACKERSTATEUPDATE`，校验 attacker 是当前会话玩家、target 是生物、命中造成伤害且不是未命中/闪避/招架/完全格挡；`DealDamage(..., school=7)` 对次要目标补等额白字，`busy` 防止自身伤害包重入。
- 两个脚本各自独立，技能不会走白字包，不会重复。猎人自动射击/魔杖会额外消耗弹药，原脚本注释已说明。
- 调参：两个脚本顶部 `CFG`（`range`、`delay`、`debug`）；法术白名单在 `spell_spread.lua` 的 `SPREAD_SPELLS`。

## 集成

在 notes 仓库目录执行（需要已应用共享模块自动发现补丁，脚本会检查/应用）：

```bash
bash scripts/install-combat-spread-mod.sh /path/to/Eluna-CMaNGOS-Classic
```

或手工：

```bash
git -C /path/to/core apply /path/to/patches/eluna-cmangos/modules/0001-autoload-modules.patch
git -C /path/to/core apply /path/to/patches/eluna-cmangos/mod-combat-spread/0001-outgoing-packet-hook.patch
cp -a /path/to/notes/modules/mod-combat-spread /path/to/core/modules/
cmake -S /path/to/core -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_ELUNA=ON
cmake --build build -j4
cmake --install build
```

配置输出应出现 `Module discovered: mod-combat-spread`、`Module mod-combat-spread: enabled`。
`cmake --install` 会把模块的 `lua/combat/*.lua` 安装到 `<prefix>/bin/lua_scripts/combat/`；若不是用 install 部署，需要手动把 `lua/combat/` 复制到 `Eluna.ScriptPath` 下。模块要求 `BUILD_ELUNA=ON`；`-DBUILD_MOD_COMBAT_SPREAD=OFF` 可关闭。

部署后 Eluna 会递归加载 `lua_scripts/combat/*.lua`。`melee_spread.lua` 需要 C++ 钩子；若只用旧二进制没有该 mod，近战扩散不会生效，技能扩散仍由 Lua 事件工作。

## 维护/上游同步

- `modules/mod-combat-spread/` 不在上游 `src/` 路径中，上游更新不会改它。
- 共享模块自动发现补丁与 AoE 模块共用；`WorldSession.cpp` 钩子单独一个补丁，冲突面只有 include 区和 `SendPacket` 尾部两小块。
- 上游若改 `WorldSession::SendPacket` 或 Eluna `OnPacketSend` 签名，按新签名调整模块 `src/mod-combat-spread.cpp`；核心只保留 `OnOutgoingPacket(this, packet)` 调用。
- 游戏内伤害数值、技能白名单、组队/怪物行为由服务器所有者手动测试；本轮只验证构建、安装和加载。
