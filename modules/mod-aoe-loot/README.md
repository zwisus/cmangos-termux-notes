# mod-aoe-loot

一键拾取（AoE Loot）的独立模块实现，移植自 `zwisus/Eluna-CMaNGOS-Classic` 的 `custom-classic-mods` 分支提交 `6c8a17396d`（Add AOE loot for nearby corpses），基线为当前上游 `Eluna-Ports/Eluna-CMaNGOS-Classic` `ef43bba`。

## 设计

```text
modules/mod-aoe-loot/          ← 独立维护，上游不会修改此目录
├── CMakeLists.txt             只向已存在的 game target 添加源文件和宏
├── include/mod-aoe-loot.h     模块对核心暴露的唯一函数
└── src/mod-aoe-loot.cpp       扫描、资格判断、收集与状态处理

主源码只保留 3 个独立补丁（见 notes 仓库 patches/eluna-cmangos/modules/）：
0001-autoload-modules.patch        根 CMakeLists.txt：自动发现 modules/mod-*/CMakeLists.txt
0002-loot-bulk-extension.patch     LootMgr.h/.cpp：通用批量拾取原语 AutoLootAll、HasPendingRoll
0003-aoe-loot-hook.patch           LootHandler.cpp：受 CMANGOS_MOD_AOE_LOOT 宏保护的一处调用
```

核心没有 `#include` 模块的业务实现；`LootHandler.cpp` 只在模块 CMake 定义了 `CMANGOS_MOD_AOE_LOOT` 时包含 `mod-aoe-loot.h` 并调用 `ModAoeLoot::OnLootCorpseOpened()`。未安装模块时，钩子不参与编译，核心行为与上游一致。

## 行为（保留原始提交语义）

玩家打开一具怪物尸体（`CMSG_LOOT`，`lguid.IsUnit()`）时：

1. 仅当本次主掉落是 `LOOT_CORPSE` 才继续；箱子、物品、剥皮、偷窃不处理。
2. 以玩家为中心 40 码内查找已死亡的 `Creature`；跳过玩家点开的主尸体，由核心照常 `ShowContentTo()` 返回 `SMSG_LOOT_RESPONSE`。
3. 对其它尸体：必须有 `m_loot`、掉落类型为 `LOOT_CORPSE`、`HasPendingRoll()` 为 false、`CanLoot(player)` 为 true、`!IsLootedFor(player)`。
4. 每次点击最多处理 30 具符合条件的尸体。
5. `Loot::AutoLootAll(player)`：
   - 调已有 `Loot::AutoStore(player)` 把该玩家有资格的可见物品按正常背包空间检查存入；失败会发送装备错误并保留失败物品在尸体上。
   - 金币：单人直接 `ModifyMoney`；组队且 `m_lootMethod != NOT_GROUP_TYPE_LOOT` 时按 `m_ownerSet` 人数均分并向在线成员发 `SMSG_LOOT_MONEY_NOTIFY`，与上游 `SendGold` 的分配方式一致。
   - 返回 false 表示有物品没装下，模块不把该尸体标为已拾取，玩家可腾出背包后再点。
6. 全部装下且 `IsLootedFor(player)` 为真：`SetLootStatus(CREATURE_LOOT_STATUS_LOOTED)`，并 `ForceValuesUpdateAtIndex(UNIT_DYNAMIC_FLAGS)` 让客户端去掉闪光。

模块不是把原实现整段粘进核心：核心只多出通用的批量入包/金币结算 API 和一处事件钩子；范围、上限、筛选、尸体处理全部在模块里，方便单独修改或删除。

## 构建接入

在已应用 3 个核心补丁的源码根目录：

```bash
cp -a /path/to/cmangos-termux-notes/modules/mod-aoe-loot modules/
cmake -S . -B build-with-mods -G Ninja -DCMAKE_BUILD_TYPE=Release
# 或复用已有 build 目录：cmake -S . -B build
cmake --build build-with-mods -j4
```

配置输出应出现：

```text
-- Module discovered: mod-aoe-loot
-- Module mod-aoe-loot: enabled
```

关闭模块：`cmake -DBUILD_MOD_AOE_LOOT=OFF ...`。禁用时 `LootHandler.cpp` 中的受保护代码不会编译；`0002` 增加的两个通用 `Loot` 方法仍在，但不改变默认行为。

## 可调项

目前沿用原提交的编译期常量，位于 `src/mod-aoe-loot.cpp` 顶部：

- `AOE_LOOT_RANGE = 40.0f`：扫描半径（码）。
- `AOE_LOOT_MAX = 30`：单次点击最多处理的其它尸体数。
- `AOE_LOOT_DEBUG = false`：改成 `true` 重新编译后逐具尸体输出 `[AoeLoot]` 诊断日志。

## 已知边界（来自原始提交，按原样移植）

- 这是服务器端自动拾取，没有新增客户端插件或 UI；依赖玩家点击一具尸体触发。
- 组队分配复杂场景（例如 master loot、刚生成但尚未打开、因此还没开始 roll 的 blocked 物品）继承原始提交的判断范围，可能不适合直接用于重视分配公平的团队服。单人及常规场景是首要目标；需要更严格规则时建议只改本模块，例如在 `HasPendingRoll()` 或模块过滤条件中收紧。
- `AutoLootAll` 不发送额外拾取窗口；Eluna 的 `OnLootItem`/`OnLootMoney` 钩子在原提交的这条批量路径中也没有调用，保持原样。
- 自动化阶段只验证了补丁可应用、CMake 模块发现、编译链接、符号存在、服务器二进制能启动；游戏内物品/金币/组队行为由仓库所有者手动测试。

## 上游同步建议

把“核心补丁”和“模块目录”分开保存/提交，不要直接把整个 fork 当作唯一来源：

```bash
git remote add upstream https://github.com/Eluna-Ports/Eluna-CMaNGOS-Classic.git
git fetch upstream
# 在只含 0001/0002/0003 三个小提交的 core-hooks 分支上：
git rebase upstream/master
# 再把 modules/mod-aoe-loot 合并/复制到更新后的源码树
```

上游若改动了 `LootHandler.cpp`/`LootMgr.*`，冲突只可能落在这三个小补丁的上下文；按 `git rebase` 提示重放即可。模块文件不在上游路径中，通常无需解决冲突；上游 `Loot` API 变化时集中适配 `src/mod-aoe-loot.cpp`。
