# 02 · Termux 原生编译 Eluna-CMaNGOS-Classic

## 环境

| 项目 | 实测值 |
|---|---|
| 设备 | Xiaomi 25079RPDCC，Android 17 |
| 架构 / 内核 | aarch64 / Linux 6.6.118-android15 |
| 可见 CPU、内存 | 4 核；约 15 GiB RAM，另有 swap |
| Termux | 0.118.3，普通应用用户，无 root |
| 编译器 | Clang 21.1.8（Termux aarch64，Android target） |
| 构建工具 | CMake 4.5.2、Ninja 1.13.2、ccache 4.14.4 |
| 依赖版本 | Boost 1.92.0、OpenSSL 4.1.1、MariaDB 13.1.2、Lua 5.2.4、zlib 1.3.2 |

## 安装依赖

```bash
pkg update -y
pkg install -y git build-essential cmake ninja ccache \
  boost boost-headers boost-static mariadb mariadb-static \
  readline zlib-static perl
```

Termux 的 MariaDB 开发库放在 `$PREFIX/lib/aarch64-linux-android`，`mysql_config` 会报告正确 include/lib 参数；CMake 的 `FindMySQL.cmake` 实际能识别它。

## 拉取源码

```bash
mkdir -p ~/eluna-build && cd ~/eluna-build
git clone --depth 1 --branch master --recurse-submodules --shallow-submodules \
  https://github.com/Eluna-Ports/Eluna-CMaNGOS-Classic.git Eluna-CMaNGOS-Classic
```

本次固定的版本见根目录 [`README.md`](../README.md)。子模块 `src/game/LuaEngine` 按 `.gitmodules` 指向 Eluna 并成功检出。

## 配置

```bash
cmake -S Eluna-CMaNGOS-Classic -B build-termux -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$HOME/eluna-build/install-termux" \
  -DBUILD_ELUNA=ON -DPCH=ON -DBUILD_EXTRACTORS=OFF
```

配置一次成功，生成 580 个 Ninja 步骤。关键检测结果：

- 编译器识别为 Clang 21.1.8，64 位平台（`CMAKE_SIZEOF_VOID_P=8`）。
- `FindMySQL` 找到 `libmariadb.so` 和 `mariadb/mysql.h`。
- OpenSSL 4.1.1 找到；zlib 依赖通过 FetchContent 下载并静态编译；lua52 作为动态库编译。
- 未启用地图提取器及可选模块。

## 首次编译失败

直接执行 `ninja -C build-termux -j4`，在 `[136/580]` 停止，两个失败对象是 `gsoap/stdsoap2.cpp` 和 `mangosd/MaNGOSsoap.cpp`，同一个根因：

```text
dep/include/gsoap/stdsoap2.h:816:14: fatal error: 'sys/timeb.h' file not found
```

gSOAP 的默认 Unix 假设启用了 `HAVE_SYS_TIMEB_H`、`HAVE_FTIME`，但 Android Bionic 不提供这个旧 BSD 头和 `ftime()`。它已经自带 `gettimeofday()` / `localtime_r()` 分支。

## 最小补丁

只在包含 `<sys/timeb.h>` 之前为 `__ANDROID__` 选择已有的现代分支：

```c
#if defined(__ANDROID__)
/* Bionic has gettimeofday() and localtime_r(), but no <sys/timeb.h>/ftime(). */
#   undef HAVE_SYS_TIMEB_H
#   undef HAVE_FTIME
#   ifndef WITH_NOZONE
#    define HAVE_GETTIMEOFDAY
#   endif
#endif
```

完整补丁：[`patches/eluna-cmangos/0001-gsoap-android-time.patch`](../patches/eluna-cmangos/0001-gsoap-android-time.patch)。只改了 `dep/include/gsoap/stdsoap2.h` 一个文件 8 行；没有改 gSOAP 源码逻辑、CMaNGOS 业务代码或构建选项。

## 应用补丁与续建

```bash
git -C ~/eluna-build/Eluna-CMaNGOS-Classic apply \
  /path/to/0001-gsoap-android-time.patch
ninja -C ~/eluna-build/build-termux -j4
cmake --install ~/eluna-build/build-termux
```

结果：续建剩余 446 步全部完成，退出码 0；`mangosd`、`realmd` 成功链接并安装。首次与续建覆盖计划的 580 步。

## 产物

安装前缀 `~/eluna-build/install-termux`，约 26 MiB；构建树约 325 MiB。主要 ELF 均为 64 位 AArch64：

| 文件 | 大小 | 说明 |
|---|---:|---|
| `bin/mangosd` | 18,014,888 B | 世界服；依赖 `liblua52.so`、OpenSSL、MariaDB、readline、libc++ 等 |
| `bin/realmd` | 1,271,648 B | 登录服；主要依赖 OpenSSL、MariaDB、Boost 等静态库 |
| `lib/liblua52.so` | 253,584 B | Eluna 使用的 Lua 5.2 动态库 |

安装后 ELF 的软硬件属性、哈希和安装日志摘录保存在 [`verification/`](../verification/)。二进制本身是构建结果，不随本仓库提交。

## 运行冒烟

安装时 CMake 写入了相对 RUNPATH `../lib`；Android linker 对相对路径给出警告，并且 MariaDB 的 `.so` 位于 arch 子目录。设置以下库路径后可直接运行：

```bash
export LD_LIBRARY_PATH="$HOME/eluna-build/install-termux/lib:$PREFIX/lib/aarch64-linux-android:$PREFIX/lib"
~/eluna-build/install-termux/bin/mangosd --version
~/eluna-build/install-termux/bin/mangosd --help
```

输出版本行包含 `ef43bba...` 对应上游提交，架构为 `Linux_AArch64 (little-endian)`。`realmd` 的 `--version` 在启动早期不生效（上游实现声明了选项但先读取配置），因此运行性验证采用真实数据库启动和端口测试，记录在运行文档中。

## 结论

原生 Termux 编译链可行，不需要 proot/容器；关键是 gSOAP 对 Android libc 的一个头文件假设。后续真正困难的是数据库初始化、运行配置和 Android 后台进程管理，而不是 C++ 编译本身。
