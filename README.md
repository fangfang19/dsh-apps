# 工作台：DeepSeek Harness 的业务工作台生态

> 把提示词、技能、连接器、知识和引导提问打包成一个能直接用的工作台。装上之后左侧导航出现「工作台」，点开卡片就能开工，不用先接数据源、再拼提示词。

`dsh-apps` 给每个业务场景一份独立的会话环境：自己的人设、自己的工具集、自己的提问清单，互不干扰。全部定义放在一份 JSON 里，加一条就多一张卡片，同时生成对应的会话预设。

![工作台列表](screenshots/01-app-market.png)

## 一个工作台由什么组成

| 组成 | 字段 | 作用 |
|---|---|---|
| 提示词 | `prompt` | 定人设与口径，包括先给结论还是先给名单、缺数据时怎么讲 |
| 技能 | `skills` / `skillIds` | 这个工作台会用到哪些现成技能 |
| 连接器 | `connectors` | 依赖哪些数据源，需自行安装并授权，没有就留空 |
| 引导提问 | `modes` / `starters` | 进来第一句该问什么，按场景分组 |

`skillIds` 决定从本包 `skills/` 里放行哪几个，没写的不会被加载。技能本身随包分发，装完即用。

运行环境自带的技能目录不受 `skillIds` 约束：项目下的 `.dsh/skills`、`.agents/skills`，以及用户目录下的 `~/.dsh/skills`、`~/.agents/skills`，只要存在就一并可见。想控制这部分，用这几个目录本身增删，不是在工作台定义里写。

想固定用某个技能，在 `prompt` 里写明什么场景下用它，会话里也可以打斜杠指定。连接器在插件管理界面装好并完成授权后，对应工具才会出现。

## 界面与交互

| 工作台列表 | 工作台详情 |
|---|---|
| ![工作台列表](screenshots/01-app-market.png) | ![工作台详情](screenshots/02-app-detail.png) |
| **点入口直接进入会话** | **新增工作台** |
| ![新建会话](screenshots/03-app-start-session.png) | ![新增工作台](screenshots/04-app-create.png) |
| **默认态：一排业务场景** | **展开态：整行换成该场景的提问** |
| ![场景胶囊](screenshots/05-app-dock.png) | ![场景提问](screenshots/06-app-questions.png) |

### 会话里的单行入口条

进入工作台会话后，输入框上方出现一条入口，只有一行：

- **默认态**：一排业务场景，点哪个进哪个场景。
- **展开态**：左边是「← 场景名」返回键，右边整行换成该场景下的提问。点一条把完整提示词填进输入框，改完直接发。

一行放不下时横向滚动，右端渐隐提示后面还有内容。一个场景无论配 5 条还是 25 条提问，占用高度都一样。这条入口只在该会话属于某个工作台时出现。

### 详情页

按业务分标签，切到哪个就显示该业务下的所有场景与提问。标题旁写清规模：`5 类业务 · 28 个场景 · 115 条提问`。下方依次是「配置」（提示词、技能、连接器）、「能做什么」、「边界说明」。

点任意提问会新建会话，把完整提示词填进输入框，并以该工作台对应的 Agent 预设启动。

## 内置工作台

| 工作台 | 分类 | 替谁解决什么问题 | 场景 | 引导提问 | 工具 |
|---|---|---|---:|---:|---|
| 微盛AI企微管家 | 私域运营 | 企业微信里的获客、转化、洞察、分析与日常操作 | 28 | 115 | fs + skill |
| AI 创作工作台 | 内容生产 | 从选题到文案到配图，一次把内容做成能下发的样子 | 7 | 25 | fs + skill |
| 会话复盘 | 销售管理 | 从聊天记录里看真实发生了什么，找成交信号、异议和风险 | 8 | 30 | fs + skill |
| 运营看板 | 数据分析 | 把散在几个系统里的数字拼成一张能看的图 | 6 | 22 | fs + skill + bash |

### 微盛AI企微管家

**业务 → 场景 → 提问**三层结构，5 类业务、28 个场景、115 条提问，默认停在「运营分析」。

| 业务 | 场景 | 提问数 |
|---|---|---:|
| 企微获客 | 活码拉新 · 找企业 · 找联系人 · 线上获客 · 拉新周报 | 21 |
| 营销转化 | 新客培育 · 老客复购 · 客户分层运营 · 客户群运营 · 营销任务规划 · 营销内容创作 | 25 |
| 客户洞察 | 客户画像 · 客户需求 · 兴趣偏好 · 客户机会 · 客群洞察 · 客户跟进 | 24 |
| 运营分析 | 运营总览 · 聊天记录分析 · 渠道效果 · 客户流失 · 群发与朋友圈 · 客户群数据 | 25 |
| 快捷操作 | 查客户 · 查客户群 · 查聊天记录 · 群发管理 · 跟进记录管理 | 20 |

边界：客户群聊天内容需要会话存档授权，授权后可读群内消息，未授权时显示群资料与成员信息。订单与成交金额取决于订单系统是否打通。流失拆成两处问：「客户流失」看谁删了好友，「老客复购」看谁很久没再买。

### 其余四款

同样按三层结构组织，业务面比微盛窄一些。

| 工作台 | 业务 | 场景 |
|---|---|---|
| AI 创作工作台 | 文案起稿 · 素材与配图 · 交付前检查 | 朋友圈 · 群发与私信 · 长文与公众号 · 配图画面 · 内容计划 · 合规与事实 · 投放前确认 |
| 会话复盘 | 复盘一个客户 · 看团队 · 找机会与风险 | 沟通全貌 · 需求与判断 · 产出跟进 · 整体沟通 · 话术质检 · 意向识别 · 风险预警 · 主题洞察 |
| 运营看板 | 经营总览 · 异常排查 · 数据交付 | 日报与周报 · 周期对比 · 异常发现 · 口径核对 · 表格整理 · 看板呈现 |

## 安装

要求 DeepSeek Harness Desktop 或 `web` profile，`dsh` 为本仓库声明的版本范围：`>=0.2.2-rc.5 <0.3.0`。低于这个范围时 `dsh plugin add` 会拒绝加载，宿主版本对不上时报错会出现在启动日志里。

```bash
# Desktop 配套 CLI
dsh plugin --profile desktop add dsh-apps

# 默认 Web
dsh plugin --profile web add dsh-apps
```

本地开发用软链：

```bash
ln -sfn /path/to/dsh-apps ~/.dsh/plugins/dsh-apps
```

并在 profile 的 `package.json` 里登记 `dsh.profile.bundles` 与 `dependencies`：

```json
{
  "dsh": { "profile": { "bundles": ["...", "dsh-apps"] } },
  "dependencies": { "dsh-apps": "file:plugins/dsh-apps" }
}
```

安装或升级后完全重启 `dsh web` 或 Desktop，只刷新网页不会重新加载后端插件。

### 技能依赖

技能随包分发，装在包的 `skills/` 目录里，装完就能用，不需要另外准备。`skillIds` 决定从本包放行哪几个。

下面是本包技能，与前面对应工作台的实际声明一致：

| 工作台 | 随包技能 | 需另装 |
|---|---|---|
| 微盛AI企微管家 | `wecom-weisheng-scrm`、`weisheng-scrm-follow-add`、`wecom-weisheng-chat-archive` | — |
| AI 创作工作台 | `private-traffic-marketing` | `weisheng-help-center-docs` |
| 会话复盘 | `wecom-weisheng-chat-archive` | — |
| 运营看板 | `data-viz-output`、`dashboard-builder` | — |

装齐了工作台能力完整。没装的技能会被跳过，工作台照常能开、能提问，只是那部分能力用不了；启动日志会列出缺了哪几个，不会静默失效。

本包只能管住自己 `skills/` 里的技能。运行时还会加载项目目录和用户目录下的技能目录（`.dsh/skills`、`.agents/skills`、`~/.dsh/skills`、`~/.agents/skills`），这部分由宿主统一提供，工作台定义管不到。要让某个工作台完全干净，得在宿主的技能层做裁剪，或让这些目录为空。

## 使用

1. 点左侧「工作台」，看到全部卡片。
2. 用顶栏搜索或右上分类标签缩小范围。
3. 点卡片进详情页，切换业务看场景与提问。
4. 点任意提问，进入新会话，提示词已填好，改完直接发。
5. 会话里继续换角度：输入框上方那一行点场景 → 整行换成该场景的提问 → 再点一条。
6. 想加自己的：点「+ 创建」。

## 新增工作台

「+ 创建」里有三个入口：

- **填写表单**：填标识、名称、分组、一句话说明、人设，勾要用的能力，写一两条引导提问。点保存即写入 `~/.dsh/dsh-apps/custom-<id>.json` 并自动重跑构建，重启 dsh 后出现在列表里。表单只收做出一个能用的工作台真正必要的字段，技能、连接器、图标这些等要用时再补。

> 自建工作台存在**包外**的 `~/.dsh/dsh-apps/`，不在 `node_modules` 里。升级插件、`pnpm --force`、清缓存重装都会把包目录整个换掉，写在那里面的东西会被静默清空。想改位置用 `DSH_HOME` 或配置项 `userDir`。
- **对话创建**：新开会话，提示词已写好在输入框，助手先问清替谁解决什么问题、第一句最想问什么、需要读哪些目录或技能，再按字段约束产出完整定义。
- **粘贴 JSON**：面板里是完整模板，复制后存成 `apps/` 下一个新的 `.json`，或追加到已有清单的 `apps` 数组。

表单这条路保存时已经跑过构建。另外两条路最后一步手做：跑 `npm run build`，重启 dsh。

## 配置

Bundle 默认配置在 `cordis.patch.yml`：

```yaml
- id: dsh-apps
  name: dsh-apps
  config:
    registry: apps
```

`registry` 指向清单目录，目录下每个 `.json` 都会被读进来合并，所以接入自己的清单不用改别人的文件。每个工作台的预设由构建脚本按同一份清单生成，改清单后必须重跑 `npm run build`。

自定义清单的写法、会拦住哪些错误、技能怎么带，见 [docs/publishing.md](docs/publishing.md)。字段契约见 [apps/schema/app.v1.json](apps/schema/app.v1.json)。

### 工作台定义字段

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 唯一标识，预设 id 由它派生为 `app-<id>` |
| `name` | 是 | 卡片标题 |
| `tag` | 是 | 卡片上的小标签，比 `category` 更具体 |
| `summary` | 是 | 一句话简介，卡片上最多显示两行 |
| `category` | 否 | 分类，决定顶部分类标签，缺省归入「其他」 |
| `order` | 否 | 排序，同时决定预设顺序（`100 + order`） |
| `featured` | 否 | 是否标为常用 |
| `icon` | 否 | lucide 图标名（见 `lib/icons.mjs`），缺省 `sparkle` |
| `avatar` | 否 | 圆形头像图片路径，缺省 `assets/avatars-72/<id>.png` |
| `accent` | 否 | 主题色，六位十六进制，缺省 `#2468e8` |
| `publisher` | 否 | 维护者标识，对应清单顶层 `publisher.id`；一份清单里混了多个来源时逐条标明 |
| `persona` | 是 | 人设前缀，写进预设的 `@deepseek-ai/dsh-persona` |
| `prompt` | 否 | 提示词，详情页「配置」里展示的那段，不填则回落到 `persona` |
| `skills` | 否 | 技能名数组，写业务名 |
| `skillIds` | 否 | 本工作台用哪几个技能，取值来自包内 `skills/`；空数组表示不带技能 |
| `connectors` | 否 | 连接器名数组，声明依赖关系；安装与授权在插件管理界面完成 |
| `cardTags` | 否 | 卡片上那两颗短标签，建议四字以内，不填则从 `capabilities` 取冒号前那段 |
| `knowledge` | 否 | 额外挂载的技能目录，用于本包没有、又需要随工作台额外的资料 |
| `tools` | 否 | 工具集，可选 `fs` / `skill` / `bash`，缺省 `fs+skill` |
| `modes` | 否 | 三层结构：业务 → 场景 → 提问，配了就用它 |
| `starters` | 否 | 扁平入口数组，每条含 `group` / `label` / `prompt` |
| `faqs` | 否 | 常见问题数组，每条含 `label` / `prompt` |
| `capabilities` | 否 | 「能做什么」列表 |
| `limits` | 否 | 「边界说明」列表 |

`modes` 与 `starters` 二选一。配了 `modes` 时，构建会把三层拍平成带 `mode` / `scene` 标识的 `starters`，两种写法在界面上表现一致。

```json
{
  "modes": [
    {
      "id": "ops",
      "title": "运营分析",
      "icon": "chart-no-axes-column-increasing",
      "default": true,
      "scenes": [
        {
          "id": "scene_ops_1",
          "title": "运营总览",
          "questions": [
            { "label": "出一份今天的运营日报", "prompt": "完整的提示词……" }
          ]
        }
      ]
    }
  ]
}
```

`icon` 填 lucide 图标名，取自 `lib/icons.mjs` 的路径表。要用表里没有的图标，补一条即可。

## 兼容性

| 项目 | 说明 |
|---|---|
| 宿主 | DSH Desktop 或 `web` profile，需支持 `dsh.bundle.patch` |
| 插件形态 | 双面插件，host 半 `lib/index.js`，client 半经 `window.__ModuleLoader__` 加载 |
| 槽位 | `sidebar.panellist`（导航入口）、`main` 键控槽位（主面板）、`conversation.input.dock`（会话入口条） |
| 会话创建 | 依赖宿主 `uiWorkspace.startSession`，不可用时入口按钮只告警不动作 |
| 会话入口条 | 靠会话投影里的 `agentPreset` 判断归属，读不到 `app-` 前缀的会话不显示该栏 |
| 预设 | Agent 预设必须静态声明，构建期生成到 `cordis.patch.yml` |
| 数据源 | 取数走对应连接器（如微盛 SCRM / 启信慧眼），装好并完成授权后即可用 |
| 连接器授权 | 在插件管理界面完成。未授权时该连接器的工具不出现，模型会说明拿不到数据 |
| 新增工作台 | 表单保存会自动跑构建；手改清单后要自己跑 `npm run build` 并重启宿主 |

插件负责工作台清单、卡片界面、预设行生成与入口按钮。会话创建、工具执行、权限与审批由 DSH Host 负责。

## 开发

改清单之后必须重跑构建，卡片和预设才会更新。`build.mjs` 随包分发，装完即可运行：

```bash
npm run build     # 内联清单与头像到 client，生成 cordis.patch.yml
```

`avatars`、`shots` 与两个界面验证脚本只在源码仓库里可用，依赖 Python 与 Playwright，没有随包发。它们会自己找 `dsh`，也可以用 `DSH_BIN` 指定：

```bash
npm run avatars      # 重新生成四张头像（256px + 72px）
npm run shots        # 生成头像并启动 dsh web，截界面图
npm run test:form    # 填表 → 保存 → 落盘 → 重名被拒
npm run test:reload  # 保存 → 重启 → 新工作台可用
```

只在改清单时不必碰这几个。头像已经是产物，换头像直接替换 `assets/avatars-72/<id>.png` 更快。

```
dsh-apps/
├── apps/                  工作台清单，目录下每个 .json 都算一份
│   ├── registry.json      自带四个工作台
│   └── schema/            app.v1.json，清单字段契约
├── docs/publishing.md     接入自己工作台的规范
├── skills/                随包分发的技能
├── sources/               内部导出，不进仓库（.gitignore 已排除）
├── assets/avatars/        头像原图 256px
├── assets/avatars-72/     头像小图 72px，构建时内联
├── lib/index.js           host 半：加载与校验清单
├── lib/client.js          client 半：卡片 / 详情 / 搜索 / 新建面板 / 会话入口条
├── lib/icons.mjs          lucide 图标路径表
├── cordis.patch.yml       构建产物：1 个插件行 + 每工作台 1 个预设行
├── scripts/               构建、头像、截图与验收脚本（仅 build.mjs 随包）
└── screenshots/           界面截图
```

`lib/client.js` 里 `@catalog:start` 与 `@catalog:end` 之间是构建脚本写入的区域，手改会被覆盖。换头像替换 `assets/avatars-72/<id>.png`，或在清单里把 `avatar` 指向别的图片。

## 安全与限制

- 插件不读取、不存储任何凭据，工作台定义里没有 token、密钥或连接串字段。
- 工作台清单是纯静态数据，`persona` 与 `prompt` 只是文本。
- 入口按钮只调用宿主的 `startSession`，把提示词写进输入框，不代替你发送，也不会自动执行任何工具。
- 会话入口条的胶囊只替换输入框里的草稿，不触发发送。
- `tools` 能裁工具但不能越权：声明 `fs+skill` 的工作台拿不到 `bash`，最终执行仍受 DSH Host 权限链约束。
- 「+ 创建」只写 `~/.dsh/dsh-apps/` 下的 `custom-<id>.json`，不动随包发的 `registry.json`，也不会热加载：卡片是构建期内联进客户端的，保存时顺手跑了构建，但页面要重启才换成新包。
- 表单保存走宿主的本地路由 `POST /dsh-apps/save`，只有同源请求能写；没有 Web 环境时该路由不注册，插件其余功能照常可用。

## License

MIT
