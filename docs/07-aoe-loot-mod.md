# 07 · AoE 一键拾取：从定制分支移植成独立模块

## 来源与目标

原始功能在 `zwisus/Eluna-CMaNGOS-Classic` 的 `custom-classic-mods` 分支提交 `6c8a17396d`（`Add AOE loot for nearby corpses`，2026-12-15）中，当时基线较旧，与该分支一起还混有其他 mod 和私人定制。本次以当前上游 `Eluna-Ports/Eluna-CMaNGOS-Classic` `master`（`ef43bbaeb951dfd628aac6b61512916ac8d6d62b`）为新基线，只移植 AoE 拾取，并把“上游兼容补丁”和“功能实现”拆开。

原始提交改动 5 个文件、纯新增 286 行：

- `src/game/Loot/AoeLoot.cpp`、`AoeLoot.h`：扫描与拾取策略；
- `src/game/Loot/LootHandler.cpp`：打开尸体时触发；
- `src/game/Loot/LootMgr.h/.cpp`：新增 `Loot::AutoLootAll()`、`HasPendingRoll()`。

直接把这 5 个文件混入主源码虽然能工作，但上游每次改动 Loot 相关文件都要在同一个大 diff 中处理，也不便于单独开关/升级 mod。本次按 AzerothCore 的 `modules/mod-*` 思路重组。

## 拆分结果

### 独立 mod：`modules/mod-aoe-loot/`

```text
modules/mod-aoe-loot/
├── CMakeLists.txt
├── README.md
├── include/mod-aoe-loot.h
└── src/mod-aoe-loot.cpp
```

模块自包含全部 AoE 策略：40 码扫描、最多 30 具、只处理 `LOOT_CORPSE`、跳过主尸体/roll/无权/已拾取尸体、背包满保留、完成后摘除闪光。它只通过一个公开函数 `ModAoeLoot::OnLootCorpseOpened(Player*, Loot*)` 暴露给核心。

模块的 CMake 在配置时把自己加入已存在的 `game` target，定义私有宏 `CMANGOS_MOD_AOE_LOOT`；不会创建新进程、动态库或额外端口。`-DBUILD_MOD_AOE_LOOT=OFF` 可关闭模块（默认 ON）。

### 主源码只保留三个补丁

位于 [`patches/eluna-cmangos/modules/`](../patches/eluna-cmangos/modules/)：

| 补丁 | 文件 | 变更量 | 职责 |
|---|---|---:|---|
| `0001-autoload-modules.patch` | 根 `CMakeLists.txt` | +14 | 在 `add_subdirectory(src)` 之后扫描 `modules/mod-*/CMakeLists.txt` 并加入构建 |
| `0002-loot-bulk-extension.patch` | `LootMgr.h`、`LootMgr.cpp` | +4 / +43 | 通用批量拾取原语：`Loot::AutoLootAll(Player*)`、`Loot::HasPendingRoll()` |
| `0003-aoe-loot-hook.patch` | `LootHandler.cpp` | +12 | `#ifdef CMANGOS_MOD_AOE_LOOT` 下包含模块头，并在 `loot->ShowContentTo(_player)` 前调用模块 |

合计核心补丁 **4 个文件、73 行新增、0 行删除**，没有修改任何已有 C++ 语句。模块目录不在上游 `src/` 中，上游更新不会直接触碰它。

核心钩子：

```cpp
if (Loot* loot = sLootMgr.GetLoot(_player, lguid))
{
    _player->DoLoot();
#ifdef CMANGOS_MOD_AOE_LOOT
    if (lguid.IsUnit())
        ModAoeLoot::OnLootCorpseOpened(_player, loot);
#endif
    loot->ShowContentTo(_player); // 玩家点击的主尸体仍必须回 SMSG_LOOT_RESPONSE
}
```

模块必须在主尸体开窗前执行，但绝不能跳过主尸体的 `ShowContentTo()`；否则客户端发了 `CMSG_LOOT` 却收不到响应，会卡在拾取动作。这个不变量写在模块/钩子注释里，后续维护不要调换顺序。

### 为什么这两个 Loot 方法算核心通用 API

`AutoLootAll` 不包含“40 码”“附近尸体”“AoE”等策略，只负责把一个已经判定可拾取的 `Loot` 批量入包并按核心现有规则结算金币；`HasPendingRoll` 只是暴露 `m_roll` 是否非空。原提交也正是把这两个方法放在 `LootMgr`。保留在核心可以避免模块访问 `Loot` 私有成员，也不需要为了 mod 改类布局；若以后要更薄的核心，可把它们重构为受控的 friend/接口，但策略代码继续留在模块内。

## 行为保留

与原提交一致：

- 打开一具怪物尸体才触发；扫描半径 40 码，最多处理 30 具其它尸体。
- 不处理玩家点击的那具；不处理箱子、物品、剥皮、偷窃、钓鱼等。
- 仅当目标有 `m_loot`、类型是 `LOOT_CORPSE`、无进行中的 roll、`CanLoot(player)`、未对玩家拾取完才处理。
- 物品走 `Loot::AutoStore`：背包满时发原有装备错误、返回 false，模块不标记该尸体已完成，可再试。
- 金币单人直接入账；组队按 `m_ownerSet` 人数均分给在线成员并发 `SMSG_LOOT_MONEY_NOTIFY`，与 `SendGold` 相同。若物品未全部装下，金币已按该函数顺序先结算，尸体仍可拾取剩余物品。
- 完成后 `SetLootStatus(CREATURE_LOOT_STATUS_LOOTED)` 并强制刷新 `UNIT_DYNAMIC_FLAGS`，客户端星标消失。

只做的非行为改动：源文件/命名空间改为 `mod-aoe-loot` / `ModAoeLoot`，注释改为 ASCII 英文以便跨平台，诊断日志前缀保持 `[AoeLoot]`；核心新增注释。模块 README 也记录了原提交的组队分配边界，未在本轮擅自改变语义。

## 集成

在 notes 仓库本地/克隆中执行（需要 `git`、bash）：

```bash
bash scripts/install-aoe-mod.sh /path/to/Eluna-CMaNGOS-Classic
```

脚本先检查目标是否为干净的适用源码（三个补丁 `git apply --check` 全部通过且模块目录不存在），再应用补丁并复制 `modules/mod-aoe-loot`。随后重新配置/编译：

```bash
cmake -S /path/to/Eluna-CMaNGOS-Classic -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
# 输出应含：Module discovered: mod-aoe-loot / Module mod-aoe-loot: enabled
cmake --build build -j4
```

手工方式见 [`modules/mod-aoe-loot/README.md`](../modules/mod-aoe-loot/README.md)。Termux 还需既有的 gSOAP Android 补丁，参见 [`02-native-build.md`](02-native-build.md)；本模块没有改动 gSOAP。

## 上游更新时怎么处理冲突

把改动按“核心兼容层”和“模块”分开维护，推荐本地/ fork 分支：

1. `upstream/master`：只读上游镜像，不提交。
2. `core-hooks`：只包含 `0001`、`0002`、`0003` 三个小提交（或等价的独立 commit）。上游更新后对它执行 `git rebase upstream/master`。
3. `mods/aoe-loot`：在 `core-hooks` 之上只增加 `modules/mod-aoe-loot/`（必要时加配置/测试），rebase 后继续维护。

```bash
git fetch upstream
git switch core-hooks
git rebase upstream/master
git switch mods/aoe-loot
git rebase core-hooks
```

发生冲突时：

- `0001` 冲突：只需把自动发现循环放回 `add_subdirectory(src)` 后、extractor 前。
- `0002` 冲突：核对 `Loot::AutoStore` / `SendGold` 的签名和金币、roll 规则是否变化，再把通用 API 适配到新实现。
- `0003` 冲突：只要保留“在 `HandleLootOpcode` 的 `GetLoot` 成功分支里、`ShowContentTo` 前调用”的位置即可；其余 hunk 通常极小。
- 模块代码：上游不会修改 `modules/mod-aoe-loot/`，一般无冲突；只有上游改 `Loot`/`Creature` 接口时才集中改模块源码。

如果不想维护带核心补丁的 fork，也可以每次发布时在干净上游上依次 `git apply` 这三个补丁，再复制模块目录；补丁文件本身是 canonical 变更记录。

## 本轮代码验证（非游戏内测试）

按用户要求，游戏内行为由用户手动测试，本轮不启动/重启游戏服、不修改运行中的二进制、不代替玩家测试。

在独立 Termux 工作副本（原上游 `ef43bba` + 已有 gSOAP Android 补丁）上：

1. 三个补丁依次 `git apply --check` 和 `git apply` 全部成功；`git diff --check` 无空白错误。
2. 使用全新构建目录、独立安装前缀 `~/eluna-mod-work/install-aoe-mod`，`-DBUILD_ELUNA=ON -DPCH=ON -DBUILD_EXTRACTORS=OFF -DCMAKE_BUILD_TYPE=Release`。
3. CMake 输出 `Module discovered: mod-aoe-loot`、`Module mod-aoe-loot: enabled`；Ninja 共 582 步，退出码 0。模块对象 `modules/mod-aoe-loot/src/mod-aoe-loot.cpp.o` 已编译，`mangosd`、`realmd` 链接成功。
4. `nm -C` 看到 `T ModAoeLoot::OnLootCorpseOpened(Player*, Loot*)`、`T Loot::AutoLootAll(Player*)`；`HasPendingRoll()` 为头文件内联函数无独立符号。新 `mangosd --version` 正常输出版本；这是链接冒烟，不是游戏玩法测试。
5. 运行中的原服务进程未被替换/重启。构建/安装日志在 [`verification/aoe-loot/`](../verification/aoe-loot/)。
6. 另用 `-DBUILD_MOD_AOE_LOOT=OFF` 配置独立目录成功，输出 `Module mod-aoe-loot: disabled`；未再完整编译该禁用版二进制。
7. 从 GitHub 公开 notes 仓库克隆后，用其中的 `scripts/install-aoe-mod.sh` 对另一份全新源码副本回放：三个补丁全部检查并应用成功，模块目录复制成功，`git diff --stat` 为 4 文件、73 行新增、0 删除。

因此本轮可确认的是**可应用、可构建、可链接、模块发现与开关接入正常**。物品是否入包、金币分配、背包满、组队/roll、客户端星标消失等游戏内行为仍需用户按模块 README 的语义手动确认。
