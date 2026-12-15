---
name: data-viz-output
display_name: 数据分析与可视化输出
display_name_en: Data Analysis & Visualization Output
description: "微盛AI企微管家出品：通用数据分析与可视化 HTML 输出规范，为业务/分析任务产出的报告、看板、数据页套用统一专业观感，内置默认品牌主题并支持多主题切换。覆盖图表选型、事实卡同源、统计严谨性（置信区间/显著性/样本量）、假设显式化、自动洞察生成与交付自检。完全离线、无 CDN。含可选 render.py 快出路径。"
description_zh: "微盛AI企微管家出品：数据分析与可视化专业输出规范，一套设计令牌加可选样式原语，让报告、看板、数据页保持统一专业观感；内置默认品牌主题，支持浅色暗色、换色、舒适紧凑三轴切换，完全离线无 CDN。"
description_en: "Wecom Weisheng brand skill. Professional output spec for data analysis & visualization HTML: a design-token library plus style primitives keeping reports and dashboards visually consistent, with a three-axis theme switch and fully offline rendering."
examples_zh:
  - 把这份分析报告排成统一专业的 HTML
  - 给这个数据页套用看板设计规范
  - 用事实卡同源规范做一版可视化输出
examples_en:
  - Format this analysis report into a professional HTML layout
  - Apply dashboard design specs to this data page
  - Build a visualization output with fact cards tied to the same data
category: development
version: 2.1.0
license: proprietary
author: 微盛AI企微管家
compatibility: 运行期仅需 Python 标准库，完全离线，无网络请求、无外部 CDN、无字体下载；scripts/token_budget.mjs 属维护者回归自检工具，需要 Node 与 gpt-tokenizer，不在产出链路内。
metadata:
  output_format: html
  network: none
  file_write: scripts/render.py 仅写入调用方显式指定的输出路径
---

# 数据分析与可视化输出规范

本技能是**数据分析与可视化产出的专业规范 + 设计令牌库 + 可选样式原语**。业务/分析任务产出 HTML（报告、看板、数据页）时，用来保持跨交付物统一、专业、可信的观感，并强制一套经过验证的分析表达纪律。

**一句话定位：它是「分析表达的纪律 + 统一视觉令牌」，不是内容规划器，也不是图表库。** 展示什么、用什么形式、版式形态、交互操作——全部由上游（分析/业务模型）决定；技能只保证三件事：(1) 套上令牌后观感统一；(2) 图表选型、基准、事实卡、假设、洞察遵循专业判据；(3) 不虚构、不夸大、可追溯。主题采用「一个令牌系统 + 一个默认主题 + 正交三轴叠加」：通过 `data-theme`(浅/暗) × `data-brand`(换色) × `data-density`(舒适/紧凑) 切换，组件与上游代码零改动。架构细节见 `references/theme-architecture.md`。

## 这个技能是什么 / 不是什么

**是**
- 一套专业设计令牌（配色 / 字体 / 间距 / 圆角 / 层级 / 状态色），三层结构 Primitive→Semantic→Component 写在 `theme.css`：原语(`:root`)稳定不变，语义(`:root,[data-theme="wshoto"]`)是主题契约，叠加层(`[data-theme="dark"]` / `[data-brand]` / `[data-density]`)只覆写语义层。
- 一个**默认主题**（wshoto 品牌浅色·舒适），`theme.css` 的 `:root` 即生效、零配置。
- 一组**可选**组件原语（卡片 / 表格 / 指标 / 按钮 / 徽标 / 图表）与**可选**布局·导航原语（侧边栏 / 顶栏 / 锚点导航 / 标签页 / 面板网格 / 折叠）。
- 多主题正交叠加：暗色、换色、紧凑密度，均通过 `data-*` 属性切换，组件零改动（详见 `references/theme-architecture.md`）。
- **图表与内容的通用好规则**（不虚构、缺失断开、离线自包含）。
- **事实卡与同源**：每张图附 `.fact` 事实卡，数字由渲染用的同一份数据当场算出；解读（`.readout`，结论→证据→边界）只能引用事实卡里的数字。图与文各算各的、或凭印象写数，都是硬错误。
- **假设显式化**：交付时列 `.assume`（统计单位、时间口径、去重与否、基准定义 + 样本污染/数据缺口等提醒）；没有就写"无"，不省略。**提醒必须经本批数据验证**，不套模板。
- **选型按数据形态**：时间序列→折线；分类对比→横条；占比→环形/堆叠条；二维强度→热力图；分布→箱线/直方图；双变量关系→散点；多维画像→雷达；流向→桑基；流程递减→漏斗。完整判据见 `references/design.md` §4。
- **统计严谨性**：带比较的图优先给置信区间 / 误差线；报告显著性时同时给效应量与样本量；相关不等于因果；小样本结论须标注不确定度。完整规则见 `references/design.md` §4.9–§4.12。
- **自动洞察生成纪律**：区分「洞察」（超出预期 / 趋势反转 / 异常 / 结构性变化）与「观察」（描述事实）；洞察须可追溯、可标推测、不编造因果。模板与判据见 `references/design.md` §4.13。
- **结论与证据链**：结论须可追溯——每条结论能指出支撑它的事实卡、图表或数据来源；只贴数字不算证据。判据见 §4.7。
- **行动建议可验收**：四列表格（优先级 / 事项 / 具体做法 / 验收口径）；"持续关注""需另行核实"这类无动作、无验收的不算建议。判据见 §4.8。

**不是**
- 不是强制骨架 / 固定版式：不规定页面结构、章节顺序、卡片数量。
- 不是内容规划者：不决定展示什么、用什么形式（文字 / 图表 / 上游自创的新形式一律放行）。
- 不是交互约束：上游的查询 / 导出 / 筛选 / 下钻 / 锚点 / 菜单，有则保留并套样式，无则不强加。
- 不是图表库：不加载、不限制图表库；内嵌 SVG / HTML 自绘即可。**主题库里没有的图表形态（面积、堆叠柱、桑基、雷达、散点、箱线、直方图…）上游自行实现，令牌照常生效，不要求登记。**

## 边界原则（不干扰上游，明确清单）

1. **内容不裁剪**：原始分析的全部内容（指标、结论、证据链、明细、图表、口径边界）必须保留，不得为套样式而丢失、合并或稀释。
2. **展示形式开放**：新文字排版、新图表类型、混排版式，直接套主题即可；不为迎合任何固定组件清单而改回旧形式或删新形式。
3. **版式开放**：单栏报告、侧边栏+锚点看板、标签页、密集网格墙、暗色工作站……主题须能套在任一种上（参考 AdminLTE 五类看板版式）。外壳(shell)与主题是两个并行令牌系统，侧边栏/锚点/标签页是布局交互，与主题无关。
4. **交互必保留**：查询、导出、筛选、下钻、数据快照、锚点定位、菜单等属于内容；技能不裁剪、不禁止，提供 `.btn` / `.toolbar` / `.search` / `.select` 等样式让其观感统一。
5. **宁多留不多删**：不为「统一观感」牺牲功能——保留上游能力优先于页面简洁。
6. **不虚构**：不得无依据虚构数据、环比、转化率或因果归因；缺失值断开/标注，不补零。

## 研究依据（为何这样设计，不靠猜）

- **设计令牌是语义层、分三层**（W3C DTCG / Ant Design / Material 3 / Atlassian）：Primitive（原色板）→ Semantic（意图色，如 `color-text`）→ Component。主题=令牌，不是布局。
- **外壳与主题并列**（Colony/antd：antd tokens 管组件配色圆角，Colony tokens 管 shell 的布局/间距/层级/字体，两者不嵌套）。故侧边栏、顶栏、锚点、标签页是布局/交互，独立于主题。
- **看板版式是 UX/内容决策，非主题决策**（AdminLTE 五类：经典侧边栏 / 极简顶栏 / 表格优先 / 密集网格墙 / 暗色工作站）。同一主题必须适配所有版式。
- **密度是用户设置而非哲学**（Grafana/Stripe 让行距可收紧）。主题只给响应式兜底，不强制单一版式。
- **多主题 = 正交三轴叠加，而非单一枚举**：色彩方案(`data-theme`) × 品牌强调(`data-brand`) × 密度(`data-density`) 可任意组合（Ant 明说 dark+compact 可叠加）；换主题只改语义层，组件与上游代码零改动。
- **分析表达纪律来自数据新闻与统计严谨性共识**（Tufte 数据墨水比、Few 视觉感知优先级、ASA 统计声明原则）：每图带基准、事实同源、假设显式、相关非因果、效应量随显著性——都是为了降低误读，而非排版偏好。完整架构、命名约定、CSS 骨架见 `references/theme-architecture.md`。

## 两种用法

### 用法 A · 手写 HTML + 主题参考（推荐，用于一切报告/看板）

1. 读 `references/design.md` 取品牌令牌、图表选型判据与分析表达纪律。
2. 复制 `references/theme.css` 整块 `<style>` 进 HTML（已内联、无外部依赖）。
3. **自由撰写结构与内容**：单栏报告、侧边栏+锚点看板、标签页、网格墙皆可；任意图表用内联 SVG/HTML 自绘；上游的查询/导出/菜单直接保留并套 `.btn`/`.toolbar`/`.sidebar`。
4. **可选开启多主题**：在 `<html>` 上设 `data-theme="dark"`、`data-brand="client-a"`、`data-density="compact"` 即可实时切换（可任意组合），组件与上游代码零改动；默认无属性即 wshoto 浅色·舒适。
5. **按需**参考 `references/example-custom.html`：同一份主题既套单栏报告、也套带侧边栏菜单+锚点导航+标签页的复杂看板，并提供右下角切换器实时演示暗色/换色/紧凑三轴叠加，证明主题不约束结构、也不裁剪交互。

### 加载路径（不为无用内容付费）

**运行时必读**（读了才能产出）：`references/design.md`（规则与选型判据）、`references/theme.css`（整块复制进 HTML）。

**非运行时资料**（仅供人工核对效果与结构，**运行时不必读取**，读完也不会改变你的产出动作）：
- `references/example-custom.html` —— 人工核对用示例；
- `references/theme-architecture.md` —— 多主题架构的设计依据，仅在需要新增主题轴时读；
- `assets/example.json` —— render.py 的输入样例。
- `scripts/validate_package.py`、`scripts/token_budget.mjs` —— **维护者回归自检**（改完本 skill 后跑，非产出环节）：前者查规范与实现是否一致、theme.css 是否泄漏内部措辞、render.py 在注入/空值/畸形输入下是否安全；后者守上下文预算护栏。

> 修改本 skill 后跑：`python3 scripts/validate_package.py`（全量 36 项）与 `NODE_PATH=<node_modules> node scripts/token_budget.mjs`。

> 不要为了"参考样式"去读示例 HTML：它的样式与 `theme.css` 完全一致，读 `theme.css` 即可；示例只在你要确认"复杂看板怎么套壳"时才有必要看。

### 用法 B · render.py 标准快出（可选，仅标准结构化报告）

结构规整、无需自定义版式时，把内容写入 JSON 跑：

```sh
python3 scripts/render.py input.json output.html
```

**注意**：render.py 是固定 schema 的便利工具，每类图表仅单实例、部分字段有上限。若报告内容丰富（多图、自定义版式、长明细、交互操作），请用**用法 A**，勿为适配 B 而裁剪内容。输入见 `assets/example.json`，字段约束见 `references/design.md` 第六节。

## 离线自包含要求（两条路径共用）

- CSS、SVG 内嵌；无 CDN、无字体下载、无远程脚本。适用于本地工作区预览。
- 文本自动转义，不把业务内容作为 HTML 执行。
- 模拟/演示数据保留标记（`.demo`）。
- 客户数据只来自当前任务授权来源，不自动发送、发布或接入账号。

## 权限与依赖

- **运行期零依赖**：只用 Python 标准库，完全离线，不发起网络请求，不加载外部 CDN、远程脚本或在线字体。
- **文件读写范围**：`scripts/render.py` 只写入调用方显式给出的输出路径；不扫描工作区、不读取也未指定的文件。
- **无密钥**：技能不含、也不需要任何 API 密钥或账号凭证；凭证一律由用户环境或外部连接器提供。
- **维护者工具与产出链路分离**：`scripts/validate_package.py`（规范与实现一致性、注入与空值健壮性）和 `scripts/token_budget.mjs`（上下文预算护栏）供维护者回归用；后者需要 Node 与 gpt-tokenizer，**不属于运行时依赖**，不参与产出。
- **数据边界**：套用到 HTML 的数据只来自当前任务已授权来源，不自动发送、发布或接入账号。

## 交付检查

- 手机窄屏可读；图表标签完整；数字与明细与输入一致；缺失值未当 0；模拟标记存在。
- 结论与推测分开，来源/口径/时间范围写入 `.source`。删除 ≠ 流失，互动 ≠ 成交，相关 ≠ 因果。
- 有浏览器时抽查实际版式；无浏览器时确认结构完整、无外部依赖。

## 关于

微盛AI企微管家 SCRM 应用来自企业微信官方应用市场（`open.work.weixin.qq.com/appStore`），由企业管理员统一配置。分析所需的企业微信客户数据由微盛 SCRM 连接器在授权范围内提供。

官方主页：https://www.wshoto.com
