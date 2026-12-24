# 配置示例说明

这里的示例只展示**与原模板相比需要调整的字段**，所有 `<...>` 占位符必须替换为本机值；真实密码、私钥、主机密钥不在仓库。

- [`mariadb-eluna.cnf.example`](mariadb-eluna.cnf.example)：MariaDB 监听/日志/包大小配置。
- [`mangos-runtime-changes.md`](mangos-runtime-changes.md)：realmd、mangosd 的改动对照。
- [`aiplayerbot.termux.overrides.conf`](aiplayerbot.termux.overrides.conf)：PlayerBots Termux 配置覆盖，当前 `MinRandomBots=MaxRandomBots=50`（初始10稳定后按用户要求提升到50）。
- [`aoe_attack_switch.state`](aoe_attack_switch.state)：AoE 攻击脚本默认状态文件样本：`enabled=0`（总开关默认关闭），`melee=1`、`spell=1`、`ranged=1` 是三个分类预备开关；总开关为关时三者都不生效。部署位置 `~/eluna-build/install-termux/bin/lua_scripts/combat/aoe_attack_switch.state`。

完整配置由 `cmake --install` 生成于 `~/eluna-build/install-termux/etc/*.conf.dist`，复制为 `.conf` 后修改并限制权限为 600。
