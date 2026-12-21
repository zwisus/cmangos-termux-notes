# 03 · 数据库初始化与简体中文化

## 1. MariaDB 运行配置

MariaDB 由 Termux 包安装，版本 `13.1.2-MariaDB`。数据目录沿用包初始化生成的 `$PREFIX/var/lib/mysql`。

新增 `$PREFIX/etc/my.cnf.d/eluna.cnf`（符号链接到运行时目录里的脱敏模板同类文件）：

```ini
[mysqld]
bind-address = 0.0.0.0
port = 3306
pid-file = <HOME>/eluna-runtime/run/mariadb.pid
log-error = <HOME>/eluna-runtime/logs/mariadb-error.log
max-allowed-packet = 64M
innodb-buffer-pool-size = 512M
```

示例见 [`configs/mariadb-eluna.cnf.example`](../configs/mariadb-eluna.cnf.example)。

- 监听 `0.0.0.0:3306`，设备内游戏服务仍用 `127.0.0.1:3306` 连库。
- `mariadbd` 由后台进程启动，就绪判据为 `mariadb-admin --protocol=socket -uroot ping`。
- 删除了初始化的匿名账户 `''@'localhost'`，避免干扰按用户名认证。
- 创建 `mangos@%`，使用 `mysql_native_password`，仅授予 `classicmangos/classiccharacters/classicrealmd/classiclogs` 所需权限。实际密码不入库本仓库；`configs/` 仅用 `CHANGE_ME`。
- 从另一台 Windows 机器以 TCP 独立登录验证成功：返回 `CURRENT_USER()=mangos@%`、`@@bind_address=0.0.0.0`、版本 `13.1.2-MariaDB`，读取到中文物品/NPC。远程 root 无口令连接被拒绝。

> 后续操作者要求将 `mangos` 口令改成项目默认的弱口令；该值不在公开仓库重复。MariaDB 已对局域网开放，弱口令只适合可信局域网测试，不应直接将 3306 映射到公网。

## 2. 为什么用 classic-db 的安装脚本

仓库：[cmangos/classic-db](https://github.com/cmangos/classic-db)，固定提交 `9f8848e66d1abe778e21a3d2c190156613cdf63b`（2026-12-15）。

它不是单独一个 SQL 文件，而是：

- `Full_DB/ClassicDB_1_12_1_z2815.sql.gz` 基础全库；
- `Updates/` 大量按编号排序的内容修正；
- `locales/` 多语言数据、`ACID/`、`utilities/cmangos_custom.sql`；
- core 自身 `sql/base/*.sql`、`sql/updates/*`、DBC、ScriptDev2 等。

直接用 `InstallFullDB.sh -InstallAll` 能保证官方顺序、版本列和核心更新齐全。完整安装输出见 [`verification/classic-db-install.log`](../verification/classic-db-install.log)。

### 安装前修复（只改运行副本）

执行自动模式时，脚本在 Termux bash 下把未加引号的空 root 密码参数丢掉，随后错误读取用户确认并立即退出。复制 `InstallFullDB.sh` → `InstallFullDB.termux.sh`，只修改：

```diff
- if ! auto_script_create_all $2 $3 $4; then
+ if ! auto_script_create_all "$2" "$3" "$4"; then
```

补丁见 [`patches/classic-db/0001-installer-quote-empty-password.patch`](../patches/classic-db/0001-installer-quote-empty-password.patch)。安装配置 `InstallFullDB.config` 写入本机 MariaDB 二进制路径、核心源码路径、四个库名和本地数据库凭据；真实配置未上传。

## 3. 数据库结果

| 数据库 | 表数 | 数据+索引（约） | 核心版本校验列（存在） |
|---|---:|---:|---|
| `classicmangos` | 194 | 363.4 MiB | `required_z2840_01_mangos_mask_widen` |
| `classiccharacters` | 60 | 1.4 MiB | `required_z2838_01_characters_playerbot_saved_data_drop` |
| `classicrealmd` | 13 | 0.1 MiB | `required_z2820_01_realmd_joindate_datetime` |
| `classiclogs` | 3 | 0.1 MiB | `required_z2778_01_logs_anticheat` |

- World DB 标题：`Classic DB version 1.12.1 "Melting Pot v2". For Classic core z2815.`
- ACID 标记：`ACID 1.12.x (Classic) for CMaNGOS-CLASSIC (1.12.X Client)`。
- 核心 `Database::CheckRequiredField()` 的实际逻辑是检查对应 `required_*` **列存在**（SQL `SELECT column ... LIMIT 1` 成功即可），不是要求 bit 值为 1。四个检查随后实际启动时全部通过。
- 安装日志中还会出现 `--ssl-verify-server-cert is disabled` 提示：本地 socket 空口令连接的安全提示，并非失败。

## 4. 汉化补丁

来源是操作者提供的 `E:\Downloads\cmangos汉化补丁`。原件完整放在 [`localization/`](../localization/)：

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `classicmangos_zhcn_patch.sql` | 8,011,087 | `56b97452ae3a3d475c308d272380e09fab96bffeccec888dffbd589fdc496402` |
| `classicmangos_zhcn_patch.sql.gz` | 2,528,218 | `b4ffc9bc5147fc4bd4f911dfdc9b5b3e175fca01636bf4c368c04449187797da` |

补丁自带说明见 [`localization/README_zhcn_patch.txt`](../localization/README_zhcn_patch.txt)：针对 CMaNGOS-Classic 1.12.x 的 `classicmangos`，只写简体中文列，不覆盖其他语言，可重复执行。

导入前先备份世界库：

```bash
mariadb-dump ... --single-transaction --quick --routines --triggers \
  --default-character-set=utf8mb4 classicmangos | gzip -1 > classicmangos-before-zhcn.sql.gz
gzip -dc classicmangos_zhcn_patch.sql.gz | \
  mariadb -h127.0.0.1 -P3306 -umangos --default-character-set=utf8mb4 classicmangos
```

仅在命令交互输入密码或通过受限环境变量，不把真实密码写入仓库。备份约 20 MiB，SHA-256 `ec621420cb84ca7d088102c02c788a999115ba9e92274756455f2e41ba7ffd2f`；备份留在设备本地。

### 覆盖统计（导入后实测）

| 表 / 列 | 非空中文行数 |
|---|---:|
| `locales_creature` | 10,371 |
| `locales_item` | 15,982 |
| `locales_gameobject` | 10,492 |
| `locales_quest` | 4,237 |
| `locales_page_text` | 1,416 |
| `locales_points_of_interest` | 244 |
| `locales_gossip_menu_option` | 2,189 |
| `locales_areatrigger_teleport` | 46 |
| `locales_questgiver_greeting` | 200 |
| `locales_trainer_greeting` | 466 |
| `locales_npc_text` | 2,938 |
| `broadcast_text_locale` (`Locale='zhCN'`) | 11,022 |
| `spell_template.SpellName5` | 22,374 |

说明：README 中法术名称覆盖数写 22,375，但该版本 `spell_template` 实际只有 22,374 行，实测全部已填。其余与说明一致。`broadcast_text_locale` 原有 66,624 条其他语言记录保持不变。

示例查询结果：

- NPC 3=`食腐者`、6=`狗头人歹徒`、30=`森林蜘蛛`；
- 物品 17=`马丁之怒`、25=`破损的短剑`；
- 法术 5=`死亡之触`；
- 广播文本 1=`救命啊！我动不了了！`。

补丁有少量条目仍为英文（例如部分旧法术名/NPC 名），属于源补丁未覆盖范围，不是导入编码问题。

## 5. 演示账号处理

上游 `sql/base/realmd.sql` 的初始数据包含四个旧演示账号 `ADMINISTRATOR/GAMEMASTER/MODERATOR/PLAYER`。实测这些账号的密码就是各自用户名，权限分别 3/2/1/0。由于服务将对局域网开放，已删除四个演示账号并新建随机密码专用管理员账号（账号口令不公开）。公网或多人环境绝不应保留这些默认账号。
