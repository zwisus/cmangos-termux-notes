# CMaNGOS 1.12 `classicmangos` 自定义法术

`z9999_01_mangos_custom_spells.sql` 来自 `custom-classic-mods` 分支，给 Paladin 脚本提供依赖：

- `20154` Seal of Righteousness / 正义圣印修正行
- `50000` 十字军打击自定义行（中文名）

只在 `classicmangos` 上执行；执行前已备份原 `Id IN (20154,50000)` 行。没有执行 item 词条的 `item_custom_data` 表 SQL。详见 [`../../docs/08-server-lua-and-realhp.md`](../../docs/08-server-lua-and-realhp.md)。

## 背包与堆叠补丁

`z20261221_01_mangos_bag_capacity_plus6_stackable_200.sql`：

- 普通背包（`class=1, subclass=0, BagFamily=0`）`ContainerSlots +6`，箭袋/弹药袋/灵魂袋/草药包/附魔包等特殊容器不动；
- 所有 `stackable > 1` 的物品把 `stackable` 改为 200；
- 用 `custom_sql_patch_history` 记录执行，重复运行不会再次 +6。

已在 live `classicmangos` 连续执行两次验证幂等；影响数量、样例和备份见 [`../../docs/12-bag-capacity-and-stack-sql.md`](../../docs/12-bag-capacity-and-stack-sql.md)。
