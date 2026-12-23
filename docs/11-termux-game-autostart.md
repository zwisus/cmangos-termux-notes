# 11 · Termux 手动一键启动游戏服务器与数据库

> 2026-12-21 20:59 用户明确要求：**MariaDB 和 mangos 游戏服务器都不要随 Termux 启动**，由用户自己用脚本启动。此前加入的 `.bashrc` 自动启动已移除；现在只保留手动脚本。

## 当前状态

设备 `$HOME` = `/data/data/com.termux/files/home`：

```text
~/start-cmangos.sh        保留：可执行（0700）的手动一键启动脚本
~/.bashrc                 只保留原有 sshd 自启；没有游戏/数据库自动启动块
~/.termux/bashrc.before-game-autostart.bak            追加自动启动前的备份
~/.termux/bashrc.before-removing-game-autostart.bak    移除自动启动前的备份
~/eluna-runtime/logs/start-cmangos.log                手动启动结果/READY 日志
~/eluna-runtime/run/start-cmangos.lock                flock 防并发启动锁
```

仓库只归档 [`scripts/termux/start-cmangos.sh`](../scripts/termux/start-cmangos.sh)。此前用于 `.bashrc` 的自动启动片段已从仓库删除；`~/.termux/boot` / Termux:Boot 也从未保留，因此 MariaDB、realmd、mangosd 都不会随 Termux 打开或 Android 开机而自动启动。

## 手动用法

在 Termux 输入：

```bash
~/start-cmangos.sh
```

脚本通过 `~/eluna-runtime/gui/ctl.sh start` 一起启动：

1. `termux-wake-lock`；
2. MariaDB / `mariadbd`（3306）如果没运行就启动；
3. tmux 会话 `realmd`（3724）；
4. tmux 会话 `mangosd`（8085）；
5. 最多等 300 秒，在 `mangosd.log` 本次启动新增的内容里看到 `World initialized` 后输出 `READY: MariaDB :3306, realmd :3724, mangosd :8085`，退出码 0。启用了 PlayerBots 后启动日志非常长（首次建缓存约 6 分钟），不能再只看日志最后 500 行；脚本改为记录启动前日志字节数，只搜索本次新增内容。若进程本来就已在运行，则同一 PID 的既有 `World initialized` 也认作 READY。

脚本是幂等的：数据库或游戏进程已经在跑时输出 `already running`，不会重复启动；全部已运行且 World 已就绪时返回 0。若某个服务没起来，脚本返回非 0 并提示查看日志，不会假装成功。

## 防重复启动

脚本用 `flock -n` 锁 `run/start-cmangos.lock`；并发执行第二个启动脚本会直接跳过。启动脚本调用 `ctl.sh` 时关闭了锁文件描述符（`9>&-`），避免 `mariadbd` / tmux server 继承锁导致后续调用一直以为已有启动在进行。这个问题在之前测试中修复并验证：当前锁 inode 的持有者数量为 0，重复手动执行返回 0。

## 移除自动启动后的验证

移除 `.bashrc` 的 `CMANGOS_GAME_AUTOSTART` 块后：

- `.bashrc` 只剩 `sshd` 自启条件；
- 模拟打开交互式 Termux shell（`bash -ic 'exit'`）前后，`autostart.log` 的 mtime 不变，且没有 `start-cmangos.sh` 进程被拉起；
- 手动脚本仍在，当前 MariaDB/realmd/mangosd 是用户手动启动的运行实例；脚本不会因为打开新 shell 而启动或重启它们。

此前自动启动功能测试过的启动耗时/READY/PID 仅作历史记录，不再代表当前启动方式。
