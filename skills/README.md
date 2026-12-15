# 技能的授权范围

本仓库根目录的 MIT 许可覆盖插件代码与配置，即 `lib/`、`scripts/`、`apps/`、`cordis.patch.yml`。

`skills/` 下的六个技能单独授权，不随 MIT 开放：

| 技能 | 授权 | 说明 |
|---|---|---|
| `dashboard-builder` | 专有 | 技能内 `license: proprietary` |
| `data-viz-output` | 专有 | 技能内 `license: proprietary` |
| `private-traffic-marketing` | 专有 | 微盛自有内容 |
| `wecom-weisheng-scrm` | 专有 | 对接微盛企微管家，含接口调用脚本 |
| `wecom-weisheng-chat-archive` | 专有 | 对接会话存档，含接口调用脚本 |
| `weisheng-scrm-follow-add` | 专有 | 对接微盛企微管家，含接口调用脚本 |

这六个技能随本插件分发，供安装本插件的环境运行使用。除此之外不授予复制、修改、再分发或商用的权利。

技能里对微盛企微管家的调用需要单独获取接口凭据并完成授权，凭据不在本仓库内，运行时由使用方自行配置。技能首次调用会把 token 与身份信息写入运行时缓存目录，该目录已在 `.gitignore` 与打包守门脚本中排除，不会进入仓库或分发包。

需要在自己的产品里复用这些技能的，请联系微盛（wshoto）单独取得授权。
