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

## 机器人管理器物品

`z20261224_01_mangos_playerbot_manager_item.sql`：以炉石 `entry=6948` 为模板，新增 `item_template.entry=50000 机器人管理器`，displayid=`15150`，使用已有无描述 Dummy Spell `18282`（假人法术），description 置空；不改任何已有物品/法术。用 `custom_sql_patch_history` 做一次性插入，重复运行验证保持 1 行。应用前备份整表在设备 `~/eluna-runtime/backups/playerbot-manager-item-20261224_073158/`；物品行为由 `modules/mod-playerbots-lua/lua/playerbots_manager.lua` 的 Item Gossip 事件提供。详见 [`../../docs/13-playerbots-and-lua-manager.md`](../../docs/13-playerbots-and-lua-manager.md)。

`z20261224_02_mangos_playerbot_manager_gossip_ui.sql`：为管理器原生对话窗口新增 `npc_text` IDs `59100..59110` 与 `locales_npc_text` zhCN(loc4) 标题文本（两张表均为 MyISAM，插入前已备份并确认 ID 未占用）。SQL 连续执行两次仍各 11 行、history 1 条。物品行为现由 `RegisterItemGossipEvent` HELLO/SELECT 驱动（`GossipMenuAddItem` + `GossipSendMenu(header,item)`），不再向聊天栏打印文本菜单。详见 docs13 的“对话窗口改造”。

`z20261224_03_mangos_aoe_spread_gossip_header.sql`：仅新增 `npc_text`/`locales_npc_text` 59111 一行，作为管理器新增“AoE 攻击脚本”开关页的窗口标题。应用前备份两表到设备 `~/eluna-runtime/backups/aoe-spread-switch-20261224_132309/npc_text_before.sql.gz`（563,694 bytes，SHA-256 `947d5bc34eb3d6e67a620a9888a5502dcb404b22115feba45bd4619d4de4e5ca`）；连续执行两次仍1行标题、history 1条。开关本身默认关闭，不在此 SQL 中启用任何攻击扩散。
