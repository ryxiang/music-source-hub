# music-source-hub

洛雪音乐源聚合 · 内容源于网络，仅供个人使用 · 每日自动同步上游

## 在线导入

> [!TIP]
> 下面每种音源包含两个链接，第一个是 GitHub 原始链接，第二个是加速链接（供访问 GitHub 受限的用户使用）。
> 在洛雪音乐（或兼容 LX 协议的播放器）中：**设置 → 音源管理 → 自定义源 → 导入**，选择「在线导入」粘贴链接即可。

### 六源合一

QQ音乐 / 网易云 / 酷狗 / 酷我 / 咪咕 / 汽水 六源合一的洛雪 LX 自定义源（汽水为改版独立源 qs）。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/hebijunge/lx.plugin.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/hebijunge/lx.plugin.js
```

### 墨澜音乐源（最新版）

QQ / 网易 / 酷我 / 酷狗 / 咪咕 五平台 90+ 后端聚合，多后端轮询、音质自动降级；链接始终指向最新版。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/molan/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/molan/latest.js
```

### 拾光音源（Lumen）

聚合五平台、汽水音乐与 MF 转 LX 上游的自定义音源（同仓库另有 MusicFree / 澜音版本，本仓库同步的是 LX 版 `lumen.js`）。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/lumen/lumen.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/lumen/lumen.js
```

### 宇宙音源

六平台聚合拼好源，作者 Toskysun（通过 QQ 群 1064805856 分发，无公开仓库；本仓库从 xzh767 收录池同步，上游文件名带版本号，自动挑最新）。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/cosmos/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/cosmos/latest.js
```

### 野花音源 🌷

网络流传的匿名闭源音源（依赖私有 API 后端，可用性以实际为准）。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/flower/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/flower/latest.js
```

### 野草音源 🌾

网络流传的匿名闭源音源（依赖私有 API 后端，可用性以实际为准）。已知更早的原始直链：`https://tt.tenmeng.com/moonue/js/yecao202412.js`（2024 年 12 月版，与本仓库同步内容一致）。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/grass/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/grass/latest.js
```

### 星海音乐源

GDAPI/ChKSz API 聚合，全平台支持 24bit FLAC。原作者万去了了/科学大魔王，官网已不可访问（HTTP 451），GitHub 上的星海仓库均为第三方转载且版本较旧，故经 pdone 收录池同步。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/xinghai/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/xinghai/latest.js
```

### 非常刀音源

多 API 聚合音源，作者「群主要进去」，通过 Telegram 群（t.me/gydjlfk）分发，无公开仓库，经 pdone 收录池同步。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/feichangdao/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/feichangdao/latest.js
```

### fish_music

聚合音源，作者「大鱼吃小鱼」，官方站点 [m-api.ceseet.me](https://m-api.ceseet.me/)（脚本内置更新接口实锤，官方已领先 pdone 多个版本），本仓库从官方直链同步；作者另有 Telegram 群（t.me/yus_share）。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/fish/latest.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/fish/latest.js
```

### hub 聚合音源（本仓库自研）

> 把本仓库收录的全部子音源动态聚合成一个：装一个就行，不用再装一堆逐个试。
>
> 工作方式：首次播放时自动拉取仓库内全部子源并沙盒加载，播放时并发对冲逐个尝试取链，谁先给出可用链接就用哪个；单个子源连续失败会自动冷却跳过，返回前还会做链接有效性校验。子源清单由仓库每日同步自动维护，新增音源自动进入聚合，无需重新导入就能用上（子源内容每日自动更新）。
>
> 与子音源清单的区别：清单是一次性导入 9 个独立音源；这个是把 9 个源合并成一个自动兑底的整体。代价是首次播放需拉取约 1.7MB 子源（约 8-20 秒，之后进程内缓存不再重复拉取）。
>
> 平台说明：聚合器支持汽水（qs，已声明 MUSIC_QUALITY 并透传给墨澜/拾光/非常刀等支持汽水的子源）；但部分播放器/测试工具只按洛雪标准五平台（wy/tx/kw/kg/mg）识别和测试，看不到 qs 不是不支持，是工具不测它。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/allinone/hub-allinone.js
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/allinone/hub-allinone.js
```

### 聚合订阅清单

仓库收录的全部音源合成的订阅清单（`lx-list.json`），供支持音源订阅的播放器一键导入；具体包含哪些音源以清单内容为准（每日同步时自动更新）。

```
https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx-list.json
```

```
https://gh-proxy.org/raw.githubusercontent.com/ryxiang/music-source-hub/main/lx-list.json
```

> [!NOTE]
> **自动同步**：本仓库每天北京时间 05:20 自动检查上游更新（也可在 [Actions](https://github.com/ryxiang/music-source-hub/actions) 页面手动触发），有更新才提交。上游发布新版本后，上面的 `latest.js` 等链接保持不变，重新导入一次即可用上新版。

<!-- SYNC:BEGIN -->
**最近同步**：2027-01-02 09:59（UTC+8）

- **六源合一** v1.7.7 · 上游 [hebijunge/musicfree-plugins](https://github.com/hebijunge/musicfree-plugins) `dbe75904`（2027-01-02T00:46:52Z）
- **墨澜音乐源** v2.4.0 · 上游 [baiji6/molanyinyueyuan](https://github.com/baiji6/molanyinyueyuan) `aeeedc2e`（2026-11-29T07:59:24Z）
- **拾光音源** v夏·小满 · 上游 [Miao-moe/Lumen-Music-Source](https://github.com/Miao-moe/Lumen-Music-Source) `de9fe923`（2026-12-26T19:31:46Z）
- **宇宙音源** v1.0.3 · 上游 [xzh767/lxmusic-source-all](https://github.com/xzh767/lxmusic-source-all) `6da0f815`（2027-01-01T15:00:43Z）
- **野花音源** v1 · 上游 [pdone/lx-music-source](https://github.com/pdone/lx-music-source) `d078706c`（2026-12-26T09:26:34Z）
- **野草音源** v1 · 上游 [pdone/lx-music-source](https://github.com/pdone/lx-music-source) `d078706c`（2026-12-26T09:26:34Z）
- **星海音乐源** v3.2.23 · 上游 [pdone/lx-music-source](https://github.com/pdone/lx-music-source) `d078706c`（2026-12-26T09:26:34Z）
- **非常刀音源** v5 · 上游 [pdone/lx-music-source](https://github.com/pdone/lx-music-source) `d078706c`（2026-12-26T09:26:34Z）
- **fish_music** v1.10.11 · 上游 [m-api.ceseet.me](https://m-api.ceseet.me/) `1.10.11`（2027-01-01T09:11:59.002Z）
- 墨澜历史版本共 12 个文件，见 `lx/molan/`
<!-- SYNC:END -->

## 其他加速站点

当以上加速链接无法访问时，可将链接开头的 `https://gh-proxy.org/` 替换为下面任一地址后重试：

- https://gh.llkk.cc/
- https://github.moeyy.xyz/
- https://ghproxy.cn/
- https://gh.api.99988866.xyz/
- https://ghp.ci/
- https://ghproxy.net/

## 数据来源（版权归原作者所有）

| 音源 | 上游仓库 | 作者 | 说明 |
| --- | --- | --- | --- |
| 六源合一 | [hebijunge/musicfree-plugins](https://github.com/hebijunge/musicfree-plugins) | hebijunge | QQ/网易/酷狗/酷我/咪咕/汽水 六源合一 |
| 墨澜音乐源 | [baiji6/molanyinyueyuan](https://github.com/baiji6/molanyinyueyuan) | 白姬9527 | 五平台 90+ 后端聚合，MIT 许可 |
| 拾光音源 | [Miao-moe/Lumen-Music-Source](https://github.com/Miao-moe/Lumen-Music-Source) | 栀夏 | 五平台 + 汽水聚合，GPL-3.0 许可 |
| 宇宙音源 | [xzh767/lxmusic-source-all](https://github.com/xzh767/lxmusic-source-all) | Toskysun | 六平台拼好源，QQ 群分发经收录池同步 |
| 野花音源 🌷 | [pdone/lx-music-source](https://github.com/pdone/lx-music-source) | 佚名（作者不明） | 网络流传闭源音源，私有 API 后端 |
| 野草音源 🌾 | [pdone/lx-music-source](https://github.com/pdone/lx-music-source) | 佚名（作者不明） | 网络流传闭源音源，私有 API 后端 |
| 星海音乐源 | [pdone/lx-music-source](https://github.com/pdone/lx-music-source) | 万去了了 / 科学大魔王 | GDAPI/ChKSz 聚合；作者官网已 451 不可访问 |
| 非常刀音源 | [pdone/lx-music-source](https://github.com/pdone/lx-music-source) | 群主要进去 | 多 API 聚合，Telegram 群分发无公开仓库 |
| fish_music | [m-api.ceseet.me](https://m-api.ceseet.me/)（官方站点） | 大鱼吃小鱼 | 全五源聚合，官方直链同步 |

本仓库只做集中同步与分发，不修改上游脚本内容；墨澜遵循其 MIT 许可（见 `lx/molan/LICENSE`），拾光遵循其 GPL-3.0 许可。

## 目录结构

```
music-source-hub/
├── lx-list.json            # 聚合订阅清单（脚本自动生成，指向本仓库）
├── lx/
│   ├── hebijunge/          # 六源合一（lx.plugin.js + 上游订阅清单镜像）
│   ├── molan/              # 墨澜音乐源（latest.js 始终指向最新版 + 全部历史版本 + LICENSE）
│   ├── lumen/              # 拾光音源（lumen.js，上游同文件名原地更新）
│   ├── cosmos/             # 宇宙音源（latest.js，从 xzh767 收录池按版本号挑最新）
│   ├── xinghai/            # 星海音乐源（latest.js，原作者官网已 451，经 pdone 同步）
│   ├── feichangdao/        # 非常刀音源（latest.js，TG 群分发，经 pdone 同步）
│   ├── fish/               # fish_music（latest.js，官方站点 m-api.ceseet.me 直链同步）
│   ├── flower/             # 野花音源（latest.js，匿名闭源，作者不明）
│   ├── grass/              # 野草音源（latest.js，匿名闭源，作者不明）
│   └── allinone/           # hub 聚合音源（自研调度器，动态加载上述全部子源自动兑底）
├── sources.json            # 同步元数据（上游 commit、版本）
├── scripts/
│   └── sync_upstream.py    # 同步脚本（本地与 Actions 通用）
└── .github/workflows/
    └── sync-upstream.yml   # 每日定时同步工作流
```

## 项目地址

- [lx-music-desktop](https://github.com/lyswhut/lx-music-desktop) - 洛雪音乐桌面版（Windows / macOS / Linux）
- [lx-music-mobile](https://github.com/lyswhut/lx-music-mobile) - 洛雪音乐移动版（Android / iOS）

## 致谢

感谢 [hebijunge](https://github.com/hebijunge)、[白姬9527](https://github.com/baiji6)、[栀夏](https://github.com/Miao-moe)、[pdone](https://github.com/pdone)、[xzh767](https://github.com/xzh767)、Toskysun、万去了了、群主要进去、大鱼吃小鱼及各位匿名作者的开源与分享，音源可用性取决于上游后端，遇到无法播放请优先到上游仓库提 Issue。
