# 补丁索引

| 路径 | 对象 | 是否上游源码改动 | 说明 |
|---|---|---|---|
| `eluna-cmangos/0001-gsoap-android-time.patch` | Eluna-CMaNGOS-Classic `dep/include/gsoap/stdsoap2.h` | 是，唯一补丁 | Android Bionic 无 `<sys/timeb.h>/ftime`，启用已有 gettimeofday 分支 |
| `classic-db/0001-installer-quote-empty-password.patch` | classic-db `InstallFullDB.sh` | 仅运行副本 | `-InstallAll` 自动路径参数加引号，使空密码保持参数位置 |
| `termux/sshd-on-termux-open.bashrc` | Termux `~/.bashrc` | 否，环境片段 | Termux 打开/交互式 shell 时按需启动 sshd |

应用 gSOAP 补丁（在干净的上游源码根目录）：

```bash
git apply /path/to/0001-gsoap-android-time.patch
git diff --stat
```

classic-db 的修复仅在下载后的仓库副本上把 `InstallFullDB.sh` 复制为 `InstallFullDB.termux.sh` 后应用；没有向上游提交，也不影响数据库数据版本。原始源码完整地址见根目录 README。
