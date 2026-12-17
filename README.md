# AdBlock Filters（精简自维护版）

基于 [217heidai/adblockfilters](https://github.com/217heidai/adblockfilters) 的精简自动合并仓库：
- 每 8 小时自动同步上游最新规则（错开 30 分钟运行，免手动 Sync fork、无代码冲突）；
- 自动合并 `custom/` 下的个人规则与白名单（**同时生效于完整版与 Lite 版**），修改 `custom/` 后 push 即触发重建；
- 仅构建 5 个目标客户端规则，通过 `dist` 分支和 `rule` Release 分发，不污染 `main` 分支提交记录。

## 订阅链接

> 带 `Lite` 的规则仅针对国内域名拦截（**同时包含你的全部自定义规则**），体积更小。  
> AdGuard 浏览器插件建议使用 `adblockdns` + `adblockfilters`。

| 客户端 | 版本 | 原始链接 | 加速链接1 | 加速链接2 | 加速链接3 |
|:-|:-|:-|:-|:-|:-|
| AdGuardHome / AdGuard DNS | 完整版 | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockdns.txt) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockdns.txt) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockdns.txt) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockdns.txt) |
| AdGuardHome / AdGuard DNS | Lite | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockdnslite.txt) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockdnslite.txt) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockdnslite.txt) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockdnslite.txt) |
| AdGuard（浏览器补充） | 完整版 | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockfilters.txt) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockfilters.txt) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockfilters.txt) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockfilters.txt) |
| AdGuard（浏览器补充） | Lite | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockfilterslite.txt) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockfilterslite.txt) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockfilterslite.txt) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockfilterslite.txt) |
| Surge | 完整版 | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblocksurge.list) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblocksurge.list) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblocksurge.list) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblocksurge.list) |
| Surge | Lite | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblocksurgelite.list) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblocksurgelite.list) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblocksurgelite.list) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblocksurgelite.list) |
| Mihomo (yaml) | 完整版 | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomo.yaml) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomo.yaml) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomo.yaml) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomo.yaml) |
| Mihomo (yaml) | Lite | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomolite.yaml) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomolite.yaml) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomolite.yaml) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomolite.yaml) |
| Mihomo (mrs) | 完整版 | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomo.mrs) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomo.mrs) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomo.mrs) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomo.mrs) |
| Mihomo (mrs) | Lite | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomolite.mrs) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomolite.mrs) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomolite.mrs) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmihomolite.mrs) |
| MosDNS | 完整版 | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmosdns.txt) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmosdns.txt) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmosdns.txt) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmosdns.txt) |
| MosDNS | Lite | [原始链接](https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmosdnslite.txt) | [加速链接1](https://gh-proxy.com/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmosdnslite.txt) | [加速链接2](https://ghfast.top/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmosdnslite.txt) | [加速链接3](https://github.boki.moe/https://raw.githubusercontent.com/v2raye/adblockfilters/dist/adblockmosdnslite.txt) |

## 如何维护自己的规则

只需编辑 `custom/` 目录下的 3 个文件，推送到 `main` 分支即会自动触发重建并发布：

- `custom/block.txt`：本地自定义拦截/放行规则，支持混写 `||ad.example.com^`、`@@||ok.example.com^`、纯域名、`0.0.0.0 ad.example.com`、`.ad.example.com`、`DOMAIN-SUFFIX,ad.example.com`、`'+.ad.example.com'`、以及 `##` 网页元素隐藏等格式。
- `custom/sources.txt`：外部自定义规则 URL（每行一个 `https://...` 直链），构建时自动拉取并合并。
- `custom/white.txt`：防误杀白名单（每行一个纯域名或完整 filter 规则行），会从所有产物中彻底移除。

## 首次使用

1. 推送本仓库后，进入 GitHub 仓库的 `Actions` 页面启用工作流；
2. 确认 `Settings` → `Actions` → `General` → `Workflow permissions` 为 `Read and write permissions`；
3. 手动运行一次 `Update Filters` 即可生成 `dist` 分支和 `rule` Release。
