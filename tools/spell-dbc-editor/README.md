# Spell.dbc 编辑器 / 同步工具（CMaNGOS Classic 1.12）

一个 Windows 图形工具，把 MySQL `classicmangos.spell_template` 与客户端 `Spell.dbc` 放在一起编辑，
并一键重新打包 `Data\patch-3.MPQ`。

**只支持 CMaNGOS Classic 1.12（build 5875）**：`spell_template` 必须是 159 列，`Spell.dbc` 必须是
173 字段 × 692 字节。别的版本（TBC/WotLK/vmangos 新 schema）会直接拒绝。

## 两种用法

### A. 直接在工具里编辑（推荐，SQL + DBC 一起改）

1. 双击 **`启动SpellDbcTool.bat`**（或 `SpellDbcTool.pyw`）
2. 填 MySQL 连接（默认 `127.0.0.1:3306 mangos/mangos classicmangos`）和客户端目录（默认 `F:\wow112`）
   - **「DBC 目录」**可选：留空 = `客户端目录\dbc`；如果 `Spell.dbc` 放在别处（单独的工作目录等），在这里单独填或点「浏览…」。
     `Spell.dbc` 的读写、打包 MPQ 的 `.dbc` 来源都用这个目录；MPQ 仍输出到 `客户端目录\Data\`，备份仍在 `客户端目录\dbc_backup\`
3. 打开「**技能编辑器（SQL + DBC）**」标签页，输入技能 ID 或名称搜索
4. 双击一行打开编辑器，改完点「保存（写 SQL + Spell.dbc）」
5. **以现有技能为模板新建技能**：在搜索结果里选中模板 → 点「**复制选中为新技能**」（或打开模板编辑器点「**复制为新技能…**」）→ 输入一个唯一的新 ID（会校验 SQL 与 Spell.dbc 里都不存在）→ 弹出新建模式编辑器，已带模板的全部字段（含说明/提示/名称/图标等），改完保存即可。

复制为新技能保存时会：
- 在 `spell_template` **INSERT** 一整行（模板 SQL 行 + 你的改动）
- 在 `Spell.dbc` **整条复制**模板记录（Description/ToolTip/语言标志等全部保留，共享数值以 SQL 新行为准）
- 勾了自动打包就直接重打 MPQ；保存后窗口自动切回普通编辑模式，之后再改就是 UPDATE
- 不需要改任何字段也能保存（按模板原样复制一份）

编辑器把 180 个字段分成 10 组，每个字段标明写入目标：

| 字段类型 | 例子 | 保存时写哪里 |
|---|---|---|
| 共享字段（数值/名称/等级） | `School`、`ManaCost`、`Effect1`、名称/等级各语言槽 | SQL `spell_template` + `Spell.dbc` 同时写 |
| 仅 DBC | 说明 `Description1-8`、提示 `ToolTip1-8`、`SpellVisual2`、4 个语言标志 | 只写 `Spell.dbc`（数据库里没有这些列） |
| 仅 SQL | `EffectBonusCoefficient1-3`、`EffectBonusCoefficientFromAP1-3`、`IsServerSide`、`AttributesServerside` | 只写 `spell_template` |

- zhCN 客户端只显示第 5 个语言槽：中文名、中文等级、**中文说明（Description5 / DBC 142）**、**中文提示（ToolTip5 / DBC 151）**
- 某个共享字段如果 DB 与 DBC 当前不一致，行尾会橙色提示 `⚠ DB≠DBC（DBC=…）`，输入框标黄
- 技能只在 SQL 里（DBC 没有）：提示「保存时自动新建」，保存会自动在 `Spell.dbc` 建记录
- 技能只在 DBC 里（SQL 没有）：仍可编辑，只写 DBC，共享字段跳过 SQL
- 保存前自动备份 `Spell.dbc`；主界面勾选「同步后自动打包 MPQ」时保存后直接重打 MPQ
- 保存后主界面的差异表、搜索索引自动刷新；SQL 改动需**重启 mangos-worldd** 才生效

### 远程 SFTP（Termux 上的 CMaNGOS 1.12 DBC）

工具新增了 **远程 SFTP** 卡片，默认面向本项目的 Termux 服务端：

- 主机/端口/用户/密码：SSH 登录 Termux（示例端口 `8022`；真实密码只写本机 `spell_dbc_tool.json`，不入库）。
- **远程 DBC 目录**：`/data/data/com.termux/files/home/eluna-runtime/data/dbc`。
- **本地 DBC 目录**：建议单独设为工具目录下的 `server_dbc_cache`，作为远程 DBC 的本地工作副本；
  `客户端目录` 仍指向 `F:\wow112`，MPQ 仍打包到客户端的 `Data\patch-3.MPQ`。
- **测试 SFTP**：只读测试连接，确认远程目录可访问、`Spell.dbc` / `SkillLineAbility.dbc` 存在，并报告 `.dbc` 数量。
- **拉取远程 DBC**：把远程目录的全部 `*.dbc` 下载到本地 DBC 目录；内容 SHA-256 相同的文件不重复覆盖，
  有变化的本地旧文件先备份到 `<客户端目录>\dbc_backup\sftp_pull_时间戳\`。
- **上传修改**：把本地工作目录里的 `Spell.dbc` 和 `SkillLineAbility.dbc` 上传到远程目录。覆盖前先在远程同目录生成
  `Spell.dbc.bak.时间戳` / `SkillLineAbility.dbc.bak.时间戳`，再上传 `.uploading` 临时文件并原子改名；
  远程服务器不支持 posix-rename 时回退为删除旧文件后改名。
- 勾选 **启用** 后：可勾选 **启动时拉取**（启动工具自动从服务器取最新 DBC）和 **保存后上传**
  （技能编辑器保存 Spell.dbc、主界面「同步」、SkillLineAbility 保存后自动推送对应文件）。
  自动上传失败只记录日志，不回滚已保存的本地 DBC。
- 仅支持密码登录；SSH 主机密钥沿用首次信任（AutoAddPolicy），这是本机局域网工具，公网使用请自行限制访问。
- 上传服务端 DBC 后，需要重启/重载 `mangosd` 才生效；客户端补丁仍需重新登录并清 `WDB`。
- 远程 SFTP 是独立的 DBC 存储同步，不改变 MySQL `spell_template` 同步逻辑；不要把 `ac_dbc_studio` 的 WotLK 配置用到这里。

本机配置示例（实际密码请填在未入库的 `spell_dbc_tool.json`）：

```json
{
  "dbc_dir": "F:\\wowtools\\dbc\\server_dbc_cache",
  "sftp_enabled": true,
  "sftp_host": "192.0.2.4",
  "sftp_port": "8022",
  "sftp_user": "u0_a553",
  "sftp_password": "CHANGE_ME",
  "sftp_dir": "/data/data/com.termux/files/home/eluna-runtime/data/dbc",
  "sftp_auto_pull": true,
  "sftp_auto_push": true
}
```

公开仓库只提供 `spell_dbc_tool.example.json` 占位模板，真实 `spell_dbc_tool.json`、拉取缓存和密码不入库。

### 枚举下拉与位标志选择

编辑器里 41 个枚举 / 位掩码字段不再需要手查 C++ 头文件：

- **单值枚举**（`School`、`Dispel`、`Mechanic`、`Effect1-3`、`EffectApplyAuraName1-3`、`EffectImplicitTargetA/B1-3`、`PowerType`、`SpellFamilyName`、`DmgClass`、`PreventionType`、`CasterAuraState` / `TargetAuraState`、`EquippedItemClass` 等 25 个字段）是只读**下拉菜单**，每项显示 `值 · 中文名 (C++枚举名)`，例如 `6 · 施加光环 (SPELL_EFFECT_APPLY_AURA)`。不在枚举表里的旧值会显示为「未知值（保留原值）」，不会被改掉。
- **位掩码枚举**（`Attributes` / `AttributesEx` / `Ex2` / `Ex3` / `Ex4`、`AttributesServerside`、`InterruptFlags`、`AuraInterruptFlags` / `ChannelInterruptFlags`、`ProcFlags`、`Stances` / `StancesNot`、`Targets`、`TargetCreatureType`、`EquippedItemSubClassMask`、`EquippedItemInventoryTypeMask` 等 16 个字段）仍是数字输入框，右侧多了「**选择…**」按钮：弹窗里勾选需要的位（中文名 + C++ 名 + 说明），底部实时显示 `当前值 X (0x..)：中文摘要`，确定后回填整数。输入框里未定义的位会以「保留未定义位」单独列出，不会丢失。
  - `EquippedItemSubClassMask` 的勾选列表取决于 `EquippedItemClass`：武器(2) / 护甲(4) / 弹药(6) / 商品(7) / 箭袋(11) / 杂项(15) 各有一套子类；同时支持「任意 / 全部（值 = -1）」。`EquippedItemClass` 为 -1 时点「选择…」会提示先设置装备类型。
- 编辑器顶部的浅蓝**说明栏**：光标进入字段（或下拉选择）时显示该字段的枚举标题、当前选中项的 C++ 名与说明、取值范围；位掩码字段显示当前值的十六进制与中文解码摘要（如 `327680 (0x50000) → 非变形形态、不收武器`）。
- 枚举值全部取自 CMaNGOS Classic 1.12 源码头文件（`DBCEnums.h`、`SharedDefines.h`、`SpellDefines.h`、`SpellTargetDefines.h`、`SpellAuraDefines.h`、`ItemPrototype.h`），与同版本服务端一致。

**维护**：枚举数据都在 `spell_enums.py`。`ENUMS` 定义每个枚举的条目（`值, C++名, 中文名, 说明`），`FIELD_ENUMS` 把编辑器列名映射到枚举 key；服务端版本升级导致枚举增删时，只改这个文件即可，不用碰编辑器代码。

### SkillLineAbility.dbc 编辑器（技能书页签 · 仅 DBC）

主界面新增标签页「**SkillLineAbility（技能书页签 · 仅 DBC）**」，用于编辑客户端 `SkillLineAbility.dbc`（15 字段 × 60 字节）。
这张表决定法术在客户端技能书里的页签 / 技能线归属，**与 SQL `spell_template` 无关**，只写客户端 DBC，不连 MySQL。

- **1.12 页签规则**：客户端按 `SkillLineAbility.dbc` 的 `skillId` 把法术放进对应技能线页签。圣骑士三个页签：`184 · 惩戒`、`267 · 防护`、`594 · 神圣`（名字来自同目录 `SkillLine.dbc`）。`SpellFamilyName` 只表示法术系，不决定页签。
- **界面**：按技能线筛选 + 搜索（记录 ID / 法术 ID / 法术名 / 技能线名）；表格列：记录 ID、技能线、类型（职业页签/其他）、法术 ID、法术名（zhCN，来自 `Spell.dbc`）、职业限制、种族限制、学习方式、需求值、备注（后续法术 / 保留字段非 0）。
- **操作**：`新增记录` / `编辑选中`（双击）/ `复制选中` / `删除选中`；改动先暂存在内存（高亮显示，状态栏统计 新增/修改/删除），点「**保存到 SkillLineAbility.dbc**」才写文件：
  - 写前按勾选备份到 `dbc_backup\SkillLineAbility_YYYYmmdd_HHMMSS.dbc`
  - 勾选「自动打包 MPQ」时保存后直接重打 `patch-3.MPQ`（包含 DBC 目录下全部 `.dbc`）
  - 「撤销全部修改」/「重新加载」从磁盘恢复
- **行编辑弹窗字段**：记录 ID（新增可改，编辑只读）、技能线（下拉，来自 `SkillLine.dbc`）、法术 ID（可点「选择法术…」从 `Spell.dbc` 按 ID/名称搜索）、职业限制 `classmask` / 种族限制 `racemask`（输入框 + 「选择…」勾选弹窗，0 = 不限）、学习方式 `learnOnGetSkill`（下拉：0 不自动 / 1 学会专业技能 / 2 学会种族或职业）、需求技能值 `req_skill_value`、后续法术 `forward_spellid`、技能上限 `max_value`、技能下限 `min_value`、训练点数 `reqtrainpoints`。保存时校验 ID 唯一、技能线/法术不能为 0；法术或技能线不在对应 DBC 里会提示确认。
- **技能编辑器联动**：技能编辑器顶部按钮「**技能书页签…**」直接打开该编辑器并预填当前法术 ID（搜索框），方便给自定义技能加页签行（如把 50000 加入 `184 · 惩戒`，classmask=2 圣骑士）。
- **生效**：客户端改完需重新打包 MPQ、删 `WDB\` 重新登录；服务端 `bin\dbc\SkillLineAbility.dbc` 是另一份副本（`IsSpellFitByClassAndRace()` 用它做职业/训练师过滤），需要时同步同一改动并重启 `mangos-worldd`。

### B. 在 Navicat 里批量改 SQL，再同步

1. 在 Navicat 里改好 `classicmangos.spell_template`
2. 打开工具，点 **扫描差异（只读）**
3. 点 **同步 Spell.dbc 并打包 MPQ** → 进游戏

## 界面与高分屏

- 启动时开启 Windows Per-Monitor DPI 感知，按实际屏幕 DPI 缩放（2K / 4K 下字体和控件清晰不发虚，1080p 保持原尺寸）
- 字体优先 `Microsoft YaHei UI`，日志/等宽内容用 `Consolas`；配色集中在 `ui_theme.py` 的 `COLORS`，想换色只改这一处
- 主窗口逻辑尺寸 1140×880、编辑器 980×840，按 DPI 缩放并居中，超出屏幕时自动收缩
- 界面风格：浅灰背景 + 白色卡片 + 蓝色主按钮（Accent）+ 斑马纹表格 + 深色日志区

## 它做了什么

| 步骤 | 说明 |
|---|---|
| 读 DB | `SELECT * FROM spell_template`，浮点列 `ROUND(col,99)` 防精度丢失 |
| 数值同步 | 152 个共享字段按固定位置写回 `dbc\Spell.dbc`（DB 是唯一数据源） |
| 保留客户端字段 | `Description[8]` / `ToolTip[8]` / 语言标志 / `SpellVisual2` 等 21 个 DB 没有的字段不会被同步覆盖 |
| 新增技能 | DB 有、DBC 没有的 ID 列在「新增技能」标签页：双击「写入」勾选、双击「中文名」编辑；不勾选不会写入 |
| 编辑器保存 | 共享字段 `UPDATE spell_template` 单列 + 改 `Spell.dbc`；仅 DBC 字段只改 DBC；仅 SQL 字段只 `UPDATE` |
| 备份 | 每次写入/同步前复制到 `<客户端>\dbc_backup\Spell_YYYYmmdd_HHMMSS.dbc` |
| 打包 | 把 `<DBC 目录>\*.dbc`（默认 `<客户端目录>\dbc`）打成 `<客户端目录>\Data\patch-3.MPQ`（纯 Python MPQ 写入器） |
| 自检 | 打包后从 MPQ 回读 Spell.dbc，确认记录数正确、新增技能存在 |
| 远程 SFTP | 拉取 Termux 服务器 DBC 到本地工作目录；保存后带远程 `.bak` 备份、`.uploading` 临时文件和原子改名上传 `Spell.dbc` / `SkillLineAbility.dbc` |

## spell_template 结构变化时怎么维护

整个工具里**只有一处**和 CMaNGOS 数据库结构绑定：`spell_dbc_core.py` 顶部的 `DB_FIELDS` 表（159 行）。
客户端 `Spell.dbc` 的 173 字段布局是 1.12 客户端固定的，永远不用动。

`DB_FIELDS` 每行格式：`(spell_template 列名, 类型, [对应 Spell.dbc 字段号...])`

| 类型 | 含义 |
|---|---|
| `'i'` | 整数（tinyint/int/bigint 都行；unsigned、负数按 `SHOW COLUMNS` 实际类型自动处理） |
| `'f'` | 浮点（float/double） |
| `'s'` | 字符串（text/varchar） |
| `'L'` | uint64，拆成两个 32 位写 DBC（目前只有 `SpellFamilyFlags → [161, 162]`） |

第三列：`[]` = 服务端独有、不写 DBC；`[32]` = 写到 DBC 第 32 个字段。

### 已经自动适配、不用改代码的情况

- **数据库列顺序变了**：读写全部按列名 SELECT / UPDATE / INSERT，不看列位置
- **数据库多出列**：工具忽略，其余列正常读写；`--schema-check` / GUI 测试连接会列出多出的列
- **只看兼容性**：`py -3 spell_sync.py --schema-check`（或 GUI 点「测试连接」）

### 结构真的变了怎么改

1. 先跑 `py -3 spell_sync.py --schema-check`（或 GUI 测试连接），会明确列出：缺哪些列（以及映射到哪些 DBC 字段）、哪些列类型不符、多出哪些列。
2. 对照服务端源码 `src/game/Server/SQLStorages.cpp` 的 `SpellEntryfmt`（或 `sql/spell_template.sql`）。
3. 修改 `spell_dbc_core.py` 顶部的 `DB_FIELDS`：
   - 新增服务端列：加一行 `('列名', 'i', []),`（类型按实际；`[]` 表示只存 SQL）。编辑器会自动把它放进「数据库新增 / 未分组字段（仅 SQL）」区，可正常编辑、复制、INSERT。
   - 删除列：删掉对应行。原来映射的 DBC 字段会自动出现在「未映射到 SQL 的 DBC 字段（仅 DBC）」区，不会丢。
   - 改名：改第一项列名。
   - 类型变化：改第二项类型字符（比如 int 变 float 就 `'i'`→`'f'`）。
   - 映射到不同 DBC 字段（极罕见）：改第三列字段号。
4. 再跑 `--schema-check` 显示「通过」即可，GUI / CLI / 编辑器 / 同步 / 打包全部自动生效。

如果结构不匹配又没改 `DB_FIELDS`，工具会**拒绝执行并给出缺列/类型明细**，不会静默写错数据。

## 注意事项

- 说明/提示文本里的 `$s1`、`$d`、`$/87;20187s3` 是客户端占位符，改文案时别弄坏它们。
- 改了技能后如果游戏里没变化：退出游戏删掉 `WDB\` 目录再进（`启动游戏(自动打包).bat` 会自动删）。
- 回滚：用 `dbc_backup\` 里的备份覆盖 `dbc\Spell.dbc` 再点「仅重新打包 MPQ」；或直接删 `Data\patch-3.MPQ`。
- 改完 DB 需要**重启 mangos-worldd** 服务端才会加载新 `spell_template`。

## 文件

```
tools/dbc/
  SpellDbcTool.pyw        图形界面（tkinter，双击运行）
  启动SpellDbcTool.bat     启动器（pyw -3，避免弹控制台）
  editor_dialog.py        技能编辑器窗口（SQL + DBC 同改，含枚举下拉与位标志选择弹窗）
  spell_enums.py          C++ 枚举数据（值/中文名/说明）与列名→枚举映射，供下拉和位标志弹窗使用
  skill_line_ability.py   SkillLineAbility.dbc 编辑器（技能书页签/技能线归属，纯 DBC，不碰 SQL）
  ui_theme.py             界面主题（高 DPI 适配 / 配色 / ttk 样式 / 窗口居中缩放）
  spell_dbc_core.py       核心逻辑（顶部 DB_FIELDS 声明表 / 结构校验 / 对比 / 同步 / 编辑器布局 / 打包）
  spell_sync.py           命令行版（同一套 core，可脚本化）
  sftp_sync.py            远程 SFTP：列目录/测试、拉取全部 .dbc、带备份原子上传
  mpq.py                  纯标准库 MPQ 写入/读取
  vendor/pymysql/         内置 MySQL 驱动，无需 pip install
  spell_dbc_tool.json     本机配置（含密码，不入库；client_dir 客户端目录，dbc_dir 留空=client_dir\dbc）
  spell_dbc_tool.example.json  脱敏配置模板（SFTP 路径/占位密码）
  server_dbc_cache/       SFTP 拉取缓存（不入库；可自行指定其他本地 DBC 目录）
```

## 命令行用法（可选）

```bash
py -3 spell_sync.py --schema-check
py -3 spell_sync.py --check
py -3 spell_sync.py --check --dbc-dir D:\my_dbc     # 指定 Spell.dbc 所在目录（默认 <client>\dbc）
py -3 spell_sync.py --sync
py -3 spell_sync.py --sync --id 20154
py -3 spell_sync.py --sync --add 50000:十字军打击
```
