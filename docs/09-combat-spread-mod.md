# 09 · 群体攻击扩散：mod-combat-spread

## 需求与来源

把 `custom-classic-mods` 分支里的战斗扩散从“散落的 Lua + 对核心出站包钩子的依赖”整理成独立 mod，便于单独开关、升级，不与 AoE 拾取或普通 Lua 混在一起。来源文件：

- `contrib/lua_scripts/combat/spell_spread.lua`（448 行，1539 个左右单体伤害法术白名单）
- `contrib/lua_scripts/combat/melee_spread.lua`（187 行，监听近战白字广播包）
- 分支 C++ 提交 `008997eca5`（Hook outgoing packets to Eluna OnPacketSend）：上游 Eluna 原本只接了入站包，没有这个出站钩子，`melee_spread.lua` 不会触发。

## 为什么需要 C++，以及怎么放进 mod

技能扩散靠 Eluna 已有的 `on_spell_cast`，但近战白字不是法术，只能从核心 `WorldSession::SendPacket` 发出的 `SMSG_ATTACKERSTATEUPDATE` 捕获。mod 把两层都放在 `modules/mod-combat-spread/`：

```text
modules/mod-combat-spread/
├── CMakeLists.txt
├── README.md
├── include/mod-combat-spread.h
├── src/mod-combat-spread.cpp       C++ 出站包桥
└── lua/combat/
    ├── spell_spread.lua
    └── melee_spread.lua
```

主源码只新增一个受宏保护的小钩子，见 [`patches/eluna-cmangos/mod-combat-spread/0001-outgoing-packet-hook.patch`](../patches/eluna-cmangos/mod-combat-spread/0001-outgoing-packet-hook.patch)：

- `WorldSession.cpp` include 区 `#include "mod-combat-spread.h"`；
- `WorldSession::SendPacket` 在 `m_socket->SendPacket(packet)` 前调用 `ModCombatSpread::OnOutgoingPacket(this, packet)`；返回 false 则丢弃该收件人的这个包。

模块 C++ 只对 `SMSG_ATTACKERSTATEUPDATE` 调用 `sWorld.GetEluna()->OnPacketSend(...)`，其它出站包直接放行，避免原分支“所有出站包都走一次 Eluna 查找”的开销。模块要求 `BUILD_ELUNA=ON`；CMake 自动发现后定义 `CMANGOS_MOD_COMBAT_SPREAD`。模块的 `lua/combat/*.lua` 由 `cmake --install` 安装到 `<prefix>/bin/lua_scripts/combat/`，由 Eluna 递归加载。

上一阶段为 AoE 引入的共享自动发现补丁 `patches/eluna-cmangos/modules/0001-autoload-modules.patch` 同时服务本 mod。安装脚本 [`scripts/install-combat-spread-mod.sh`](../scripts/install-combat-spread-mod.sh) 会按需应用共享补丁与 WorldSession 钩子，再复制模块目录。

## 规则（原脚本语义）

- 范围 40 码，延迟 50ms；只选存活、可攻击、在战斗中、有 LOS（忽略朝向）、非原目标的其他敌对生物。
- `spell_spread.lua`：玩家真正按键施放（`skipCheck=false`）且法术在 `SPREAD_SPELLS` 表内；引导、AoE、链式、多目标不扩散；审判按当前圣印解析为对应伤害型审判；被动 `CastSpell` 施放同法术到次要目标。
- `melee_spread.lua`：解析 `SMSG_ATTACKERSTATEUPDATE`，要求 attacker 是当前会话玩家、target 是生物、伤害>0 且非 miss/dodge/parry；用 `DealDamage(..., school=7)` 对次要目标补等额白字；`busy` 防自身伤害包重入；用目标 counter（mod 2^24）正确排除原目标。
- 调参在各脚本顶部 `CFG`（`range`、`delay`、`debug`）；技能白名单在 `spell_spread.lua`。
- 不新增客户端插件或 UI；由玩家正常战斗触发。

## 实际构建/部署

工作副本：`~/eluna-mod-work/Eluna-CMaNGOS-Classic`（上游 `ef43bba` + Android gSOAP 补丁 + 上一阶段 AoE mod + 本阶段 combat mod + speed 容差修复）。CMake 输出：

```text
-- Module discovered: mod-aoe-loot
-- Module mod-aoe-loot: enabled
-- Module discovered: mod-combat-spread
-- Module mod-combat-spread: enabled
```

独立安装前缀构建：`ninja -C build-aoe-mod -j4` 退出码 0（本轮加入 combat mod 后构建到 437 步，随后 speed 容差改动 4 步增量重建）；`cmake --install build-aoe-mod` 退出码 0。产物检查：

```text
$ nm -C install-aoe-mod/bin/mangosd | grep -E 'ModCombatSpread|ModAoeLoot|AutoLootAll'
... T ModAoeLoot::OnLootCorpseOpened(Player*, Loot*)
... T ModCombatSpread::OnOutgoingPacket(WorldSession const*, WorldPacket const&)
... T Loot::AutoLootAll(Player*)
```

安装树 `install-aoe-mod/bin/lua_scripts/combat/` 下有 `melee_spread.lua`（7179 B）和 `spell_spread.lua`（31570 B），与源文件一致。随后将最终 `mangosd`（含 speed 容差）部署到 live 安装前缀，并重启服务；live 二进制 `nm` 同样找到上述符号，Eluna 加载 19 个 Lua + 3 个 ext 无错误。详见 [`08-server-lua-and-realhp.md`](08-server-lua-and-realhp.md) 的部署记录。

## 维护与上游同步

- 模块目录在上游 `src/` 之外，上游更新不会直接改它；两个 Lua 规则和 C++ 桥都在模块内独立维护。
- 共享模块自动发现补丁 + `WorldSession.cpp` 钩子是两个很小且可单独回退的核心兼容层；上游更新时只在这两处可能冲突。
- 上游若改 `WorldSession::SendPacket` 或 `Eluna::OnPacketSend` 签名，只需适配 `modules/mod-combat-spread/src/mod-combat-spread.cpp` 和钩子调用；Lua 规则不动。
- 禁用：`-DBUILD_MOD_COMBAT_SPREAD=OFF`。若不用 `cmake --install`，需手工把 `modules/mod-combat-spread/lua/combat/` 复制到 `Eluna.ScriptPath/combat/`。
- 游戏内效果（额外目标伤害、近战/技能扩散、猎人弹药消耗、组队/怪物行为）由服务器所有者手动测试，自动化阶段只验证补丁应用、编译、安装、符号和加载日志。
