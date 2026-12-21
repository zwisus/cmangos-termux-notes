# 12 · SQL 补丁：普通背包容量 +6、所有可堆叠物品改为 200

SQL 文件：[`sql/mangos/z20261221_01_mangos_bag_capacity_plus6_stackable_200.sql`](../sql/mangos/z20261221_01_mangos_bag_capacity_plus6_stackable_200.sql)。作用库：`classicmangos.item_template`。

## 筛选口径

### 普通背包（容量 +6）

只更新满足全部条件的行：

```sql
class = 1 AND subclass = 0 AND BagFamily = 0 AND ContainerSlots > 0
```

`class=1` 是容器；`subclass=0` 且 `BagFamily=0` 表示通用背包。**不更新**：

- 箭袋/弹药袋：`class=11` 的 quiver / ammo pouch；
- 灵魂袋：`class=1, subclass=1`（如 Soul Pouch、Felcloth Bag、D'Sak's Sack）；
- 草药包：`class=1, subclass=2`（Herb Pouch、Cenarion Herb Bag、Satchel of Cenarius、Test Herb Bag）；
- 附魔包：`class=1, subclass=3`（Enchanted Mageweave/Runecloth Pouch、Big Bag of Enchantment）；
- 任意 `BagFamily != 0` 的特殊容器。

补丁用 `ContainerSlots = ContainerSlots + 6`，所以每个普通背包都在当前值基础上增加 6。

### 堆叠数（>1 全部改 200）

```sql
UPDATE item_template SET stackable = 200 WHERE stackable > 1;
```

`stackable=1` 的非堆叠物品不动；原本大于 200 的也统一改为 200（当前库中 87 条 250、1 条 255 会从原值降到 200，这是按“都改成 200”的要求执行）。

## 实际影响（live classicmangos）

| 指标 | 修改前 | 修改后 |
|---|---:|---:|
| 普通背包行数 | 83 | 83 |
| 普通背包最小容量 | 4 | 10 |
| 普通背包最大容量 | 30 | 36 |
| 普通背包容量合计 | 882 | 1,380 |
| `stackable > 1` 的物品数 | 2,319 | 2,319 |
| 这些物品的 stackable 范围 | 2–255 | 200–200 |
| `stackable = 200` 的行数 | 68（原本就是 200） | 2,319（所有可堆叠） |

样例（修改后）：

| entry | 物品 | 类型 | ContainerSlots |
|---:|---|---|---:|
| 4496 | Small Brown Pouch | 普通背包 6→12 | 12 |
| 14156 | Bottomless Bag | 普通背包 18→24 | 24 |
| 23162 | Foror's Crate of Endless Resist Gear Storage | 普通背包 30→36 | 36 |
| 2101 | Light Quiver | 箭袋，未改 | 6 |
| 2102 | Small Ammo Pouch | 弹药袋，未改 | 6 |
| 11363 | Medium Shot Pouch | 弹药袋，未改 | 10 |
| 21340 | Soul Pouch | 灵魂袋，未改 | 20 |
| 21194 | D'Sak's Big Sack | 灵魂袋，未改 | 32 |
| 21857 | Test Herb Bag | 草药包，未改 | 20 |
| 22251 | Cenarion Herb Bag | 草药包，未改 | 20 |
| 22249 | Big Bag of Enchantment | 附魔包，未改 | 24 |

## 幂等与备份

补丁先创建 `custom_sql_patch_history` 表，用 `patch_id = z20261221_01_mangos_bag_capacity_plus6_stackable_200` 记录是否已执行；更新语句都带 `@already_applied = 0` 条件，重复执行不会再次 +6。已在 live 上**连续执行两次**验证：第二次后仍为 83 个普通背包、总容量 1,380、stackable>1 的 2,319 行全为 200、历史记录只有 1 条。

执行前已将整张 `item_template` 用 `mariadb-dump --single-transaction --quick ... | gzip -1` 备份到设备：

```text
~/eluna-runtime/backups/bag-stack-sql-20261221_192441/item_template_before.sql.gz
865,204 bytes
SHA-256 9a89e07dbad38de648e730fbac4be79c2c2febc604586b1abb65d24440ff9e29
```

备份留在设备本地，不上传仓库。

## 生效方式

SQL 已应用到 live `classicmangos`。`item_template` 在 `mangosd` 启动时读入内存，当前上游没有 `.reload item_template` 命令，因此要让在线服务使用新容量/堆叠值，需要重启 `mangosd`（或等下次重启）。SQL 数据已生效，重启只影响内存缓存；实际游戏内背包界面/堆叠表现由用户手动验证。
