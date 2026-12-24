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
    ├── aoe_attack_switch.lua       统一开关模块（默认关闭，文件持久化，各 Eluna state 共享）
    ├── spell_spread.lua            技能 + 远程自动攻击扩散规则（按分类开关）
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

## 统一开关（默认关闭）

第一版两个攻击扩散脚本运行即生效、没有开关。2026-12-24 按用户要求新增统一开关，**默认关闭**：

| 开关 | 默认 | 作用 |
|---|---|---|
| 总开关 `enabled` | **关** | 关时近战白字、技能、远程全部不扩散；延迟 50ms 回调也会再次检查 |
| 普通攻击 `melee` | 开（受总开关约束） | `melee_spread.lua` 近战白字普攻扩散 |
| 技能 `spell` | 开（受总开关约束） | `spell_spread.lua` 除远程自动攻击以外的单体伤害技能/法术、审判 |
| 远程 `ranged` | 开（受总开关约束） | `spell_spread.lua` 中猎人自动射击75、魔杖射击5019、投掷2764 |

默认状态文件（`configs/aoe_attack_switch.state`，live 在 `~/eluna-build/install-termux/bin/lua_scripts/combat/aoe_attack_switch.state`）：

```ini
enabled=0
melee=1
spell=1
ranged=1
```

实现：`lua/combat/aoe_attack_switch.lua` 定义 `_G.AOEAttackSwitch`。Eluna 每个地图是独立 Lua state，所以开关写入同目录的 `aoe_attack_switch.state` 小文件，各 state 通过 `os.time()` 每秒最多重读一次；文件缺失或旧文件没有字段时 `enabled` 回退为 false。`melee_spread.lua` / `spell_spread.lua` 在事件入口和延迟回调都检查对应 channel，关闭时直接 return，不做后续解析/施放。远程法术 75/5019/2764 从技能通道分离到 `ranged`，其余仍走 `spell`。

三种操作方式（任选）：

1. **机器人管理器对话窗口**：主菜单新增 `AoE 攻击脚本：总开关 关（默认）| 已启用分类 3/3（点击管理）` -> 子页可分别点击总开关、普通攻击、技能、远程；页面显示每项开/关及是否实际生效。原生物品 gossip 窗口，无聊天刷屏。
2. **聊天快捷命令**（只回一条居中提示）：`!aoe` 切换总开关；`!aoe on` / `!aoe off`；`!aoe status` 查看状态。分类独立开关用窗口。
3. **配置/文件**：直接编辑 `aoe_attack_switch.state` 的 0/1（或复制 `configs/aoe_attack_switch.state` 默认关闭）。不需要重编译，最多1秒生效。

设置持久化：文件写入采用同目录临时文件 + `os.rename` 原子替换；服务重启后仍保留；全新安装默认关闭。`!reload eluna` 后三个 state 的 boot 日志均显示 `master=false melee=true spell=true ranged=true`。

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
