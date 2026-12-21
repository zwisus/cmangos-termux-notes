# 服务端 Lua 脚本（非 item 词条）

这里是从 `zwisus/Eluna-CMaNGOS-Classic` 的 `custom-classic-mods` 分支筛选出的 17 个普通服务端 Lua 文件，保持原分支内容。`masterscript.lua` 是去掉启动 ASCII 横幅的版本。

安装：把本目录内容复制到运行中的 `Eluna.ScriptPath`（本次为 `~/eluna-build/install-termux/bin/lua_scripts`）；Eluna 会递归加载 `aura/class/core/item/movement/pet/reward/service/skills/travel/util` 下所有 `.lua`。

不在这里的内容：

- `item/affix.lua`（item 词条）及 `ItemAffix` 客户端插件、词条测试、`item_custom_data` SQL：按用户要求排除。
- `combat/spell_spread.lua`、`combat/melee_spread.lua`：属于独立 `modules/mod-combat-spread/`，随该 mod 的 C++ 出站包钩子一起安装，不混入普通 Lua 包。
- `item/custom_tooltip.lua` 是通用物品查询显示覆盖框架，当前配置为空，与词条无关，保留。

Paladin 脚本需要的自定义法术 SQL 在 [`../../sql/mangos/z9999_01_mangos_custom_spells.sql`](../../sql/mangos/z9999_01_mangos_custom_spells.sql)。RealHP 是客户端 AddOn，在 [`../../addons/RealHP/`](../../addons/RealHP/)；其服务端前提 `Visibility.FogOfWar.Health = 2` 已配置。

详细安装/验证记录见 [`../../docs/08-server-lua-and-realhp.md`](../../docs/08-server-lua-and-realhp.md)。
