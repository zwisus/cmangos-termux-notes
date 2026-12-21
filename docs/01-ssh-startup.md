# 01 · Termux 启动时自动启动 sshd

## 需求

这里要的是：**每次重新打开 Termux、进入交互式 shell 时，如果 sshd 没在运行就启动它**。这不是 Android 开机启动。

## 最终做法

Termux 的默认交互式 bash 是登录 shell，它会读取 `$PREFIX/etc/profile`；该 profile 会为交互式 bash 再 source `$HOME/.bashrc`。原环境没有 `~/.bashrc`，因此新建后写入：

```bash
# ~/.bashrc
# Start the Termux SSH daemon when an interactive Termux shell starts.
# If sshd is already running (for example, after opening another session), do nothing.
if [ -x /data/data/com.termux/files/usr/bin/sshd ] && ! pgrep -f '(^|/)sshd( |$)' >/dev/null 2>&1; then
    /data/data/com.termux/files/usr/bin/sshd >>"$HOME/.termux/sshd-start.log" 2>&1
fi
```

原文：[`patches/termux/sshd-on-termux-open.bashrc`](../patches/termux/sshd-on-termux-open.bashrc)。

细节：

- 用绝对路径避免 `.bashrc` 被非登录环境读取时 PATH 不完整。
- `pgrep -f '(^|/)sshd( |$)'` 同时匹配 `sshd` 和 `/data/data/com.termux/files/usr/bin/sshd` 形式的主进程，不会把 `sshd-session` 子进程误判为主监听进程。最初尝试的 `pgrep -x sshd` 在实机上没有匹配到全路径 argv 的守护进程，已弃用。
- 条件取反后只负责“没有就启动”，已有 sshd 时是空操作，重复打开会话不会重复拉起。
- 日志为空通常表示正常；启动错误会追加到 `~/.termux/sshd-start.log`。
- 登录用户的 Termux SSH 默认端口为 `8022`，不要与文件里 `sshd` 自身的 8022 监听或 SFTP 子系统混淆。

## 验证

在保持现有 SSH 连接之外，通过设备 ADB 强制结束 Termux 并冷启动活动：

```text
adb shell am force-stop com.termux
adb shell am start -W -n com.termux/.app.TermuxActivity
```

确认 `com.termux` 和旧 `sshd` 全部退出，新 Termux PID 出现；不执行任何手工 `sshd` 命令，等待几秒后 SSH 登录成功。再开一个交互式 shell，sshd 主进程 PID 不变。

## 走过的一个弯路

最初把“开机启动”理解成 Android 开机自启，曾临时安装 Termux:Boot 并创建 `~/.termux/boot/start-sshd`。澄清后已完整回滚：卸载 `com.termux.boot`、删除 `~/.termux/boot` 和下载的 APK。最终仓库与设备均不包含 `BOOT_COMPLETED` 自启动。

## 文件位置

- `~/.bashrc`：本次新建，权限 `0600`。
- 原始环境提供的 `$PREFIX/etc/profile` 本身未修改，上面利用的是它已有的 `~/.bashrc` 加载逻辑。
- 实际部署路径以设备 `$PREFIX` 为准；仓库只记录片段，不包含账号密码。
