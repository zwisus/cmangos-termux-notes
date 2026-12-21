# 10 · F:\wowtools\dbc 增加远程 SFTP（CMaNGOS 1.12）

## 目标确认

`F:\wowtools\dbc` 是 **CMaNGOS Classic 1.12** 的 Spell.dbc / spell_template 编辑器；同级的 `ac_dbc_studio` 是另一个 AzerothCore 3.3.5 项目，未混用。用户确认要在 `F:\wowtools\dbc` 中**新增** SFTP 能力，而不是把 WotLK 配置搬过来。

工具原有能力（MySQL 159 列 ↔ 173 字段 × 692 字节 Spell.dbc、SkillLineAbility.dbc 编辑、枚举/位标志、纯 Python MPQ、备份）保持不变。新增的是 Termux 服务器 DBC 的远程存储/同步层。

## 修改内容

工作副本在 `dbc-tool-work/`，实际本机项目 `F:\wowtools\dbc` 已原地更新；公开脱敏源码归档在 [`tools/spell-dbc-editor/`](../tools/spell-dbc-editor/)。

新增 `sftp_sync.py`（仅依赖已有的 paramiko）：

- `test_connection`：密码登录 SFTP，确认远程目录存在，统计 `.dbc` 数量/大小，检查 Spell.dbc 与 SkillLineAbility.dbc。
- `pull_dbc`：下载远程全部 `*.dbc` 到本地工作 DBC 目录；逐个写 `.sftp_downloading` 临时文件，校验大小，SHA-256 相同的文件不覆盖；有变化的本地旧文件先备份到 `<client_dir>\dbc_backup\sftp_pull_<timestamp>\`，再 `os.replace`。
- `push_dbc`：只上传指定的本地已修改文件；覆盖前在远程同目录写 `<name>.bak.<timestamp>`，然后上传 `<name>.uploading`，优先 `sftp.posix_rename` 原子替换，不支持时回退 remove+rename；结束后清理临时文件。
- 密码只在内存使用，不写入日志、错误文本或仓库；远程备份强制开启，不依赖本地备份开关。

`SpellDbcTool.pyw` 修改：

- 连接卡片新增「远程 SFTP」两行：启用、主机、端口、用户、密码、远程 DBC 目录、测试 SFTP、拉取远程 DBC、上传修改、启动时拉取、保存后上传。
- `_sftp_args/_sftp_ready/_pull_sftp/_push_sftp` 等封装；启动后若启用且勾选「启动时拉取」，后台入口自动从服务器取最新 DBC。
- 技能编辑器保存、主界面「同步」、SkillLineAbility 保存后，若启用且勾选「保存后上传」，自动上传对应文件（`Spell.dbc` / `SkillLineAbility.dbc`）；自动上传失败只记录日志，不回滚已保存的本地 DBC。
- `sftp_enabled`、`sftp_host/port/user/password/dir`、`sftp_auto_pull/auto_push` 写入本机 `spell_dbc_tool.json`；源码默认 `sftp_enabled=False`、主机为文档占位 `192.0.2.4`、密码空，避免公开默认泄露任何真实凭据。
- 编辑器窗口和 SkillLineAbility 保存流程只增加自动上传调用与提示，不改原有 SQL/DBC/MPQ 逻辑。

README、`.gitignore` 更新；新增脱敏模板 `spell_dbc_tool.example.json`。本机真实 `spell_dbc_tool.json` 被 `.gitignore` 忽略，未上传；拉取缓存 `server_dbc_cache/` 同样忽略。

## 本机配置（不公开密码）

实际 `F:\wowtools\dbc\spell_dbc_tool.json` 已配置为当前 Termux 服务器：

- MySQL：`<termux-lan-ip>:3306`（文档占位 `192.0.2.4`），用户 `mangos`，库 `classicmangos`（原配置是 `127.0.0.1`，对当前手机服务器不可用，所以一并改为 LAN 地址；密码沿用原本机配置，未输出/未上传）。
- 客户端目录：`F:\wow112`（保留原值）。
- 本地 DBC 工作目录：`F:\wowtools\dbc\server_dbc_cache`（远程 DBC 的本地副本；MPQ 仍输出到客户端 `F:\wow112\Data`）。
- SFTP：主机 `<termux-lan-ip>`（文档占位 `192.0.2.4`）、端口 `8022`、用户 `u0_a553`、远程目录 `/data/data/com.termux/files/home/eluna-runtime/data/dbc`；密码来自本机配置，未写入仓库。
- `sftp_enabled=true`、`sftp_auto_pull=true`、`sftp_auto_push=true`。

## 实际测试

在 Termux 在线时用真实 SFTP 执行：

| 测试 | 结果 |
|---|---|
| `sftp_sync.test_connection` | 成功；远程目录 157 个 `.dbc`、28,000,278 字节，Spell.dbc 与 SkillLineAbility.dbc 均存在，约 0.47 秒 |
| `pull_dbc` 首次 | 下载 157 个、更新 157 个、未变 0；本地 157 文件 / 28,000,278 字节，约 7.61 秒 |
| 第二次 `pull_dbc` | 下载/更新 0、未变 157，约 7.25 秒（幂等，不重复覆盖） |
| 拉取后的 Spell.dbc | 16,271,941 B，SHA-256 `be197208c231129d63854c33943953010c4977481870e88b3fcc58ea6e3ac930` |
| 拉取后的 SkillLineAbility.dbc | 304,341 B，SHA-256 `3c09ed367dfbbc9e249e493ccc4dcd4d27cf1b781bed8f49ee2190dd612e586b` |
| 远程上传测试 | 用隔离目录 `~/eluna-mod-work/sftp-push-test`，seed 旧内容后上传新内容；两个文件内容均为新值，分别生成 `.bak.20261221_141712` 旧备份，无 `.uploading` 残留；测试目录已删除 |
| 数据库结构检查 | 通过：内置声明 159 列，实际 159 列，约 0.26 秒 |
| GUI 冒烟 | 用真实本机配置实例化 App，SFTP 控件/自动拉取开关/`_sftp_args` 正常；以 stub 网络验证启动拉取入口；未在 GUI 中实际点击上传真实服务器 DBC |

真实测试没有覆盖服务器线上 DBC：只拉取到本地缓存、在隔离远程测试目录验证上传；没有向 `~/eluna-runtime/data/dbc` 推送任何修改后的 DBC，也没有改服务器 Spell.dbc。实际使用时点「拉取远程 DBC」→ 本地编辑 →「保存/同步」自动上传即可。

## 使用提醒

- 上传到服务器 `dbc` 目录后，`mangosd` 需重启或重载对应 DBC 才生效；客户端补丁仍要重新打包 MPQ、清 WDB 再登录。
- `F:\wowtools\dbc\server_dbc_cache` 是本地缓存，不是公开仓库内容；公开工具包不包含 `spell_dbc_tool.json`、`server_dbc_cache/`、`__pycache__`。
- 该 SFTP 仅密码登录，首次信任主机密钥（AutoAddPolicy），定位为本机/受控局域网工具；公网使用请用 VPN/端口限制并加主机密钥校验。
- `ac_dbc_studio`（WotLK）未改动。
