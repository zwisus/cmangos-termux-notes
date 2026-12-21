# SQL 补丁验证记录（背包容量与堆叠）

2026-12-21 19:24（设备本地时间）在 live `classicmangos` 执行 `z20261221_01_mangos_bag_capacity_plus6_stackable_200.sql`。

## 执行前

```text
普通背包（class=1 subclass=0 BagFamily=0 ContainerSlots>0）：
  ordinary_bags=83  min_before=4  max_before=30  total_before=882

stackable 分布：
  1:15399, 2:3, 3:4, 4:4, 5:367, 9:1, 10:465, 12:2, 15:1,
  20:1258, 25:2, 30:4, 40:4, 50:6, 100:42, 200:68, 250:87, 255:1

stackable>1 汇总：rows=2319 min=2 max=255，其中 >200 有 88 行
```

排除的容器组（未修改）：

```text
class=1 subclass=1 BagFamily=0  n=5  slots=12..28  灵魂袋
class=1 subclass=1 BagFamily=3  n=4  slots=12..36  D'Sak 系列
class=1 subclass=2 BagFamily=0  n=3  slots=12..24  草药包
class=1 subclass=2 BagFamily=6  n=1  slots=20      Test Herb Bag
class=1 subclass=3 BagFamily=0  n=3  slots=16..24  附魔包
class=11 subclass=2 BagFamily=0/1  n=14 箭袋
class=11 subclass=3 BagFamily=0/2  n=10 弹药袋
```

## 应用与幂等

```text
backup = ~/eluna-runtime/backups/bag-stack-sql-20261221_192441/item_template_before.sql.gz
backup_bytes = 865204
backup_sha256 = 9a89e07dbad38de648e730fbac4be79c2c2febc604586b1abb65d24440ff9e29
apply_rc = 0
```

应用后并再次执行同一 SQL：

```text
ordinary_bags=83 min_after=10 max_after=36 total_after=1380
stackable_gt1=2319 min_stack=200 max_stack=200 stack_200=2319
history_rows=1
```

第二次执行没有改变这些数值，证明一次性标记生效。样例：

```text
2101  Light Quiver                          class11 sub2 slots6   未改
2102  Small Ammo Pouch                      class11 sub3 slots6   未改
4496  Small Brown Pouch                     class1  sub0 slots12  6→12
11363 Medium Shot Pouch                     class11 sub3 slots10  未改
14156 Bottomless Bag                        class1  sub0 slots24  18→24
21194 D'Sak's Big Sack                      class1  sub1 slots32  未改
21340 Soul Pouch                            class1  sub1 slots20  未改
21857 Test Herb Bag                         class1  sub2 slots20  未改
22249 Big Bag of Enchantment                class1  sub3 slots24  未改
22251 Cenarion Herb Bag                     class1  sub2 slots20  未改
23162 Foror's Crate of Endless Resist Gear  class1  sub0 slots36  30→36
```

## 服务进程

SQL 已写入数据库；`item_template` 由 `mangosd` 启动时缓存，上游没有 `.reload item_template` 命令，需要重启 `mangosd` 后游戏进程才使用新值。应用时有一名在线玩家，未强制重启踢人；游戏内表现由用户手动验证。
