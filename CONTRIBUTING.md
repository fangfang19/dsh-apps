# 怎么参与

## 改一个工作台

工作台定义都在 `apps/` 下，目录里每个 `.json` 都算一份清单。

想加自己的工作台，新建一份 `.json`，不用改 `registry.json`。字段写法、会被拦住哪些错误、技能怎么带，见 [docs/publishing.md](docs/publishing.md)。

改完必须重跑构建，否则卡片和预设还是旧的：

```bash
npm run build
```

只刷新网页不会重新加载后端插件，要重启 `dsh web` 或 Desktop。

## 动代码

`lib/index.js` 是 host 半，管清单加载与校验。`lib/client.js` 是浏览器半，管卡片与详情页。`lib/client.js` 里 `@catalog:start` 与 `@catalog:end` 之间是构建脚本写入的区域，不要手改，会被覆盖。

`skills/` 下的技能是单独授权的，见 [skills/README.md](skills/README.md)。往里加技能前先确认授权能覆盖。

## 提交前自查

```bash
node scripts/pack-guard.mjs   # 缓存与凭据是否混进来了
npm run build                 # 清单能否正常构建
npm run test:save             # 表单保存路由的四类分支（不需要 dsh 在跑）
```

`pack-guard` 会在 `npm pack` 时自动跑，混进缓存会直接中止打包。

改表单或保存链路时再跑这两个界面级验证，它们会真起一次 `dsh web`：

```bash
npm run test:form     # 填表 → 保存 → 落盘 → 重名被拒
npm run test:reload   # 保存 → 重启 → 新工作台可用
```

## 报问题

安全问题按 [SECURITY.md](SECURITY.md) 走私密渠道。

其他问题开 issue 时说清三样：`dsh` 版本、你改的是哪份清单、构建或启动时的完整报错。
