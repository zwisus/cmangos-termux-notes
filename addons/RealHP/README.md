# RealHP（客户端 AddOn）

原始来源：`zwisus/Eluna-CMaNGOS-Classic` 分支 `custom-classic-mods` 的 `contrib/addons/RealHP/`。本目录文件与分支及用户本机 `F:\wow112\Interface\AddOns\RealHP` 逐字节一致：

- `RealHP.lua` SHA-256 `7f99a6b2c3ea2dc0603a13809062d32659dab893471587eeba5ba61e1516ee3f`
- `RealHP.toc` SHA-256 `73fd43301a43c2d0bb7bf5f8edd64d26f6257d318d7383263bf176c755bdf02f`

客户端安装：整个 `RealHP/` 目录放到 `Interface\AddOns\RealHP`，登录角色选择界面启用 AddOn。用户本机已存在且一致，无需重复复制。

服务端前提：`mangosd.conf` 中 `Visibility.FogOfWar.Health = 2`。本次已把 live 配置从 0 改为 2 并重启；该设置使服务端下发真实血量/最大血量，AddOn 才能显示 `当前 / 最大 (百分比)`。能力条/怒气/能量来自原本真实的 `UNIT_FIELD_POWER*`。不需要额外 C++ 修改。

命令：`/realhp`、`/realhp pct`、`/realhp hp`、`/realhp mp`、`/realhp dbg`、`/realhp reset`。详见 `RealHP.lua` 顶部注释。
