# realmd / mangosd 运行配置改动对照

以下值相对安装生成的 `.dist` 模板；`<HOME>` 替换为 Termux 用户主目录，`<DB_PASSWORD>` 替换为数据库 `mangos` 账户口令（不入库本仓库）。

## realmd.conf

| 配置项 | 模板默认 | 运行值 |
|---|---|---|
| `LoginDatabaseInfo` | `127.0.0.1;3306;mangos;<TEMPLATE_PASSWORD>;classicrealmd` | `127.0.0.1;3306;mangos;<DB_PASSWORD>;classicrealmd` |
| `LogsDir` | 空 | `<HOME>/eluna-runtime/logs` |
| `PidFile` | 空 | `<HOME>/eluna-runtime/run/realmd.pid` |
| `LogLevel` | `0` | `1` |
| `LogFile` | `Realmd.log` | `realmd.log` |
| `LogFileLevel` | `0` | `2` |
| `RealmServerPort`（未改） | `3724` | `3724` |
| `BindIP`（未改） | `0.0.0.0` | `0.0.0.0` |

## mangosd.conf

| 配置项 | 模板默认 | 运行值 |
|---|---|---|
| `RealmID`（未改） | `1` | `1` |
| `DataDir` | `.` | `<HOME>/eluna-runtime/data` |
| `LogsDir` | 空 | `<HOME>/eluna-runtime/logs` |
| `LoginDatabaseInfo` | `...;mangos;<TEMPLATE_PASSWORD>;classicrealmd` | `127.0.0.1;3306;mangos;<DB_PASSWORD>;classicrealmd` |
| `WorldDatabaseInfo` | `...;mangos;<TEMPLATE_PASSWORD>;classicmangos` | `127.0.0.1;3306;mangos;<DB_PASSWORD>;classicmangos` |
| `CharacterDatabaseInfo` | `...;mangos;<TEMPLATE_PASSWORD>;classiccharacters` | `127.0.0.1;3306;mangos;<DB_PASSWORD>;classiccharacters` |
| `LogsDatabaseInfo` | `...;mangos;<TEMPLATE_PASSWORD>;classiclogs` | `127.0.0.1;3306;mangos;<DB_PASSWORD>;classiclogs` |
| `WorldServerPort`（未改） | `8085` | `8085` |
| `BindIP`（未改） | `0.0.0.0` | `0.0.0.0` |
| `SD2ErrorLogFile` | `SD2Errors.log` | `<HOME>/eluna-runtime/logs/SD2Errors.log` |
| `PidFile` | 空 | `<HOME>/eluna-runtime/run/mangosd.pid` |
| `LogLevel` | `1` | `2` |
| `LogFile` | `Server.log` | `mangosd.log` |
| `LogFileLevel` | `0` | `2` |
| `Console.Enable` | `1` | `1`（最终）；工程中间阶段曾置 0 无控制台运行，为 GUI 命令输入恢复 1 |
| `Ra.Enable`（未改） | `0` | `0` |
| `SOAP.Enabled`（未改） | `0` | `0` |
| `Eluna.Enabled`（未改） | `1` | `1` |
| `Eluna.ScriptPath` | `lua_scripts` | `<HOME>/eluna-build/install-termux/bin/lua_scripts` |

`anticheat.conf` 从 `anticheat.conf.dist` 复制，未改内容。应用由安装目录 `bin` 启动，使其按编译时 `SYSCONFDIR="../etc/"` 正确找到配置。

## 等价配置检查

```bash
grep -nE '^(BindIP|RealmServerPort|WorldServerPort|DataDir|LogFile|PidFile|Console.Enable)' \
  ~/eluna-build/install-termux/etc/{realmd,mangosd}.conf
```

真实 `mangosd.conf` 在修改 `Console.Enable` 前留有 `mangosd.conf.pre-gui.bak` 于设备本地，权限 600。
