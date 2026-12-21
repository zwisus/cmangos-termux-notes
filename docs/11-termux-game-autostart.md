# 11 · Termux 一键启动游戏服务器（含数据库）

## 需求

设备重启/重新打开 Termux 后，MariaDB、`realmd`、`mangosd` 原本都是停止状态。需要一个放在 Termux 家目录的启动脚本，打开 Termux 就能启动整套游戏服务，包括数据库和两个游戏进程。

## 已安装内容

设备 `$HOME` = `/data/data/com.termux/files/home`：

```text
~/start-cmangos.sh        可执行（0700）的一键启动脚本
~/.bashrc                 追加 CMANGOS_GAME_AUTOSTART 块（仍保留原 sshd 自启）
~/.termux/bashrc.before-game-autostart.bak   修改前的 .bashrc 备份
~/eluna-runtime/logs/start-cmangos.log       启动结果/READY 日志
~/eluna-runtime/logs/autostart.log           打开 Termux 自动触发时的输出
~/eluna-runtime/run/start-cmangos.lock       flock 防并发启动锁
```

归档脚本：[`scripts/termux/start-cmangos.sh`](../scripts/termux/start-cmangos.sh)。`.bashrc` 追加内容在 [`scripts/termux/bashrc-game-autostart-snippet.sh`](../scripts/termux/bashrc-game-autostart-snippet.sh)。

## 工作流程

1. 打开 Termux，进入交互式 shell；`.bashrc` 先按原逻辑确保 `sshd` 在跑。
2. `.bashrc` 用 `nohup ... --auto >> autostart.log 2>&1 </dev/null &` 在后台调用 `~/start-cmangos.sh`，不阻塞终端输入。
3. 启动脚本用 `flock -n` 对 `run/start-cmangos.lock` 加非阻塞锁；已有另一个启动流程时直接跳过，不会并发启动两次。
4. 调 `~/eluna-runtime/gui/ctl.sh start`：
   - `termux-wake-lock`；
   - MariaDB 未运行时 `mariadbd`（3306）；
   - tmux 会话 `realmd`（3724）与 `mangosd`（8085）。
5. 脚本继续轮询 `ctl.sh status` 和 `mangosd.log`，最多 45 秒，看到 `CMANGOS: World initialized` 后打印/记录 `READY: MariaDB :3306, realmd :3724, mangosd :8085` 并退出 0；若进程起来但未确认初始化，记录 WARNING 并退出 1，不假装成功。

已经运行时再执行脚本：`ctl.sh start` 输出 `already running`，脚本仍确认 World 已初始化并正常返回 0；不会重启、不会重复开进程。需要手动启动/查看时也可在 Termux 输入 `~/start-cmangos.sh`。

## 实现中修过的一个锁问题

第一次冷启动测试后发现：启动脚本退出后，`mariadbd` 和 tmux server 仍继承着 fd 9，导致锁一直被占用，后续手动调用误报 “another start-cmangos is already running; skip”。已在调用 `termux-wake-lock` 与 `ctl.sh` 时关闭该描述符（`9>&-`），只让短生命周期的启动脚本自己持锁；旧守护进程持有的旧 inode 锁文件已 unlink，新锁文件重新创建。修复后冷启动验证：当前锁 inode 的持有者数量为 0，手动再次执行返回 0 并正确输出 `already running` + `READY`。

## 实际测试

测试时设备已重启/服务全停，`ctl.sh status` 为 `mysql=inactive`、realmd/mangosd PID 空。通过模拟打开交互式 Termux shell（`bash -ic 'exit'` 读取 `.bashrc`）触发：

```text
===== 2026-12-21 15:01:46 start-cmangos --auto =====
Starting MariaDB, realmd and mangosd...
starting: mariadb
started: mariadb pid=11247
started: realmd pid=11343
started: mangosd pid=11375
[15:01:52] READY: MariaDB :3306, realmd :3724, mangosd :8085
```

全冷启动约 6 秒到 READY，日志中 `CMANGOS: World initialized`。修复锁后再次通过交互式 shell 启动已停止的 realmd/mangosd（MariaDB 保持）：

```text
===== 2026-12-21 15:03:42 start-cmangos --auto =====
already running: mariadb
started: realmd pid=13223
started: mangosd pid=13270
[15:03:47] READY: MariaDB :3306, realmd :3724, mangosd :8085
```

最终手动 `~/start-cmangos.sh` 返回 0，输出 already running 和 READY；`ctl.sh status` 三服务 active，Eluna 仍加载 22 个脚本，未出现 Lua 错误或 kick。游戏内行为由用户手动验证。
