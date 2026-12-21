# mod-aoe-loot 代码验证记录

按用户要求，本轮只验证代码，不进行游戏内测试、不重启或替换正在运行的服务。

## 环境

- 独立源码副本：`~/eluna-mod-work/Eluna-CMaNGOS-Classic`，上游 `ef43bba` 加已有 gSOAP Android 补丁；三个 mod 核心补丁应用后 `git diff --check` 通过。
- 独立构建目录：`~/eluna-mod-work/build-aoe-mod`；独立安装前缀：`~/eluna-mod-work/install-aoe-mod`。
- Termux aarch64、Clang 21.1.8、Ninja、Release、PCH ON、`BUILD_ELUNA=ON`、`BUILD_EXTRACTORS=OFF`。

## 结果

| 步骤 | 结果 |
|---|---|
| 三个核心补丁 `git apply --check` / `git apply` | 全部成功 |
| CMake 模块发现 | `Module discovered: mod-aoe-loot`；`Module mod-aoe-loot: enabled` |
| `-DBUILD_MOD_AOE_LOOT=OFF` 配置 | `Module mod-aoe-loot: disabled`，配置/生成成功（只验证配置分支，未完整编译禁用版二进制） |
| Ninja | 582 步，退出码 0 |
| 模块对象 | `[568/582] Building CXX .../modules/mod-aoe-loot/src/mod-aoe-loot.cpp.o` |
| 链接 | `[577/582] Linking CXX executable src/mangosd/mangosd`；`realmd` 也成功 |
| 安装到独立前缀 | 259 个文件，退出码 0 |
| 符号 | `nm -C` 找到 `ModAoeLoot::OnLootCorpseOpened(Player*, Loot*)` 和 `Loot::AutoLootAll(Player*)`；`HasPendingRoll()` 为内联函数 |
| 新二进制版本输出 | `CMaNGOS/0.18 (...) for Linux_AArch64 (little-endian)`，可运行 |
| 原有运行中服务 | 未停止、未替换、未重启 |
| 公开安装脚本回放 | 在 Termux 拉取 GitHub 上的 notes `7ee06f3`，对一份全新源码副本执行 `scripts/install-aoe-mod.sh`：三个补丁检查/应用成功，模块复制成功，diff 为 +73/-0 |

核心补丁统计（不含已有 gSOAP 平台补丁）：

```text
CMakeLists.txt                 14 additions
src/game/Loot/LootHandler.cpp  12 additions
src/game/Loot/LootMgr.cpp      43 additions
src/game/Loot/LootMgr.h         4 additions
total                          73 additions, 0 deletions
```

## 产物哈希

```text
build-aoe-mod/src/mangosd/mangosd   e0dae9dfbfecc5047f1338036b51b23da9de46350638e07cf49246b36eb83695
install-aoe-mod/bin/mangosd          d29898f866076a43332a68f91b73745775e32baafdfd7d78001ae8d58a39dfac
build-aoe-mod/src/realmd/realmd      72242c7456f66c379548b9315b066c4eb3aac957e7b5f74354341269f80d9240
install-aoe-mod/bin/realmd           2bc9eddc5a4a5c10c844da79e2418519d0e93cf0ba440b64579e67ab70fee682
```

二进制只留在设备独立安装前缀，没有上传仓库。

## 文件

- `configure-aoe.log`：CMake 配置完整输出，含模块发现两行。
- `configure-mod-off.log`：模块关闭时的配置输出。
- `build-aoe.log`：582 步 Ninja 完整输出（含上游既有枚举转换等 warning）。
- `install-aoe.log`：`cmake --install build-aoe-mod` 输出。
- `mangosd-version.log`：新二进制 `--version` 输出和 Termux linker 相对 RUNPATH 警告（与之前原生构建相同）。

## 未验证 / 未执行

- 没有进行游戏内拾取、金币、组队、背包满、roll、客户端闪光等手动行为测试；这些按用户要求留给用户。
- 没有把新二进制部署到正在运行的服务，也没有重启它。
- 没有构建/验证禁用模块的完整二进制；只验证启用路径和 `-DBUILD_MOD_AOE_LOOT=OFF` 配置分支的存在。禁用时钩子受宏保护不参与编译，通用 `AutoLootAll` 方法仍可编译。
