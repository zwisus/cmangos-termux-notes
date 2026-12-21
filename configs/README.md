# 配置示例说明

这里的示例只展示**与原模板相比需要调整的字段**，所有 `<...>` 占位符必须替换为本机值；真实密码、私钥、主机密钥不在仓库。

- [`mariadb-eluna.cnf.example`](mariadb-eluna.cnf.example)：MariaDB 监听/日志/包大小配置。
- [`mangos-runtime-changes.md`](mangos-runtime-changes.md)：realmd、mangosd 的改动对照。

完整配置由 `cmake --install` 生成于 `~/eluna-build/install-termux/etc/*.conf.dist`，复制为 `.conf` 后修改并限制权限为 600。
