classicmangos 简体中文独立补丁
==============================

文件：
  classicmangos_zhcn_patch.sql      未压缩补丁（约 7.7 MB）
  classicmangos_zhcn_patch.sql.gz   压缩包（约 2.5 MB，使用前先解压）

适用：
  CMaNGOS-Classic 1.12.x 的 classicmangos 世界数据库。
  不依赖 mangos.sql，不依赖任何外部库或临时库。

特点：
  1. 只写简体中文列：locales_* 的 loc4、spell_template.SpellName5、
     broadcast_text_locale 的 Locale='zhCN'。
  2. 不会覆盖目标库已有的其他语言（德/法/俄/韩/繁中等）。
  3. 使用 INSERT ... ON DUPLICATE KEY UPDATE 与 JOIN UPDATE，可重复执行。
  4. 已在还原的干净 classicmangos 备份上实际导入验证，并重复执行验证。

使用前：
  请先备份目标 classicmangos 数据库。

Linux 用法：
  mysql -u<用户名> -p <数据库名> < classicmangos_zhcn_patch.sql

  例如：
  mysql -umangos -p classicmangos < classicmangos_zhcn_patch.sql

  gz 版本：
  gzip -dc classicmangos_zhcn_patch.sql.gz | mysql -u<用户名> -p <数据库名>

Windows 用法（cmd / PowerShell，mysql 在 PATH 中）：
  mysql -u<用户名> -p <数据库名> < classicmangos_zhcn_patch.sql

  gz 版本需要先解压，再执行上面的命令。

phpMyAdmin / Navicat 等：
  选择目标 classicmangos 数据库，直接导入 classicmangos_zhcn_patch.sql 即可。
  补丁内没有 USE 语句，所以必须先选中目标数据库再导入。

生效：
  导入完成后重启 mangosd 服务，新的本地化数据才会加载。

补丁覆盖数量：
  locales_creature                 10,371
  locales_item                     15,982
  locales_gameobject               10,492
  locales_quest                     4,237
  locales_page_text                 1,416
  locales_points_of_interest          244
  locales_gossip_menu_option        2,189
  locales_areatrigger_teleport         46
  locales_questgiver_greeting         200
  locales_trainer_greeting            466
  locales_npc_text                  2,938
  broadcast_text_locale (zhCN)     11,022
  spell_template.SpellName5        22,375

说明：
  补丁包含从 mangos.sql 提取的中文、classic-db 自带中文补充，
  以及少量缺失短语（训练师问候语、城市兴趣点、17 个 Custom QA 法术）的人工翻译。
  mangos.sql 本身没有中文的内容（部分旧 npc_text、部分对话选项等）不在补丁内。
