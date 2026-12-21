# 05 · 地图数据部署记录

> 本页只记录地图数据的目录结构、数量、传输与校验。**游戏地图/DBC 提取物不在本仓库内，也不应从本仓库下载。**

## 来源与组成

操作者本地已有 `F:\cmangos\x64_RelWithDebInfo\data`，是 1.12 客户端数据对应的提取结果。

| 子目录 | 文件数 | 原始大小（约） |
|---|---:|---:|
| `dbc` | 157 | 28 MiB |
| `maps` | 2,429 | 150 MiB |
| `mmaps` | 2,009 | 1.8 GiB |
| `vmaps` | 6,077 | 280 MiB |
| **合计** | **10,672** | **约 2.2 GiB** |

## 传输过程

1. 在 Windows 端用 tar/gzip 打包原始 `data` 目录，未改动文件内容、相对路径。
2. 压缩包大小 885,867,580 字节，SHA-256：

   ```text
   4d2583fdf8f859956d9a6c7875b448e9f59a4cc8097e15f64b1dd4ed51110a6e
   ```

3. 经 SSH 传输到设备的 `~/eluna-runtime/transfer/`，在设备重新 `sha256sum`，结果一致。
4. 解压到 `~/eluna-runtime/data/`，设备上再次统计四目录文件数，与源一致：`157 / 2429 / 2009 / 6077`。
5. 解压后删除临时压缩包；数据留在设备供 `mangosd` 读取，不进入 Git。

设备端目录示例：

```text
~/eluna-runtime/data/
├── dbc/
├── maps/
├── mmaps/
└── vmaps/
```

## 服务端如何确认加载

`mangosd.conf` 设置 `DataDir = "<runtime>/data"`。启动日志确认：

```text
Using DataDir <runtime>/data/
WORLD: VMap support included. LineOfSight:1, getHeight:1, indoorCheck:1
WORLD: VMap data directory is: <runtime>/data/vmaps
WORLD: MMap pathfinding enabled
```

地图相关模块随核心成功启动，日志无缺失目录/文件错误。

## 版权与存档说明

这些文件由客户端资源提取/变换而来，可能含受版权保护内容，只适合操作者自己的设备使用。本记录仓库只保存“有哪些目录、多少文件、哈希是什么、如何部署”的说明；没有上传地图、DBC、vmaps、mmaps 或客户端安装包，也没有把它们放进 Git 历史/Release。

对应 `DataDir` 和端口配置见 [`04-runtime-services.md`](04-runtime-services.md)。地图数据的实际磁盘位置在上一阶段本机交付报告中可见，GitHub 仓库不包含这些本地路径或二进制。
