# CMaNGOS 1.12 `classicmangos` 自定义法术

`z9999_01_mangos_custom_spells.sql` 来自 `custom-classic-mods` 分支，给 Paladin 脚本提供依赖：

- `20154` Seal of Righteousness / 正义圣印修正行
- `50000` 十字军打击自定义行（中文名）

只在 `classicmangos` 上执行；执行前已备份原 `Id IN (20154,50000)` 行。没有执行 item 词条的 `item_custom_data` 表 SQL。详见 [`../../docs/08-server-lua-and-realhp.md`](../../docs/08-server-lua-and-realhp.md)。
