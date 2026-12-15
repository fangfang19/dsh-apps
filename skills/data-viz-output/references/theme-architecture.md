# 数据分析与可视化输出 · 主题架构（data-viz-output）

> 本文是 skill 的「主题设计逻辑与架构」参考，定义了 skill 只管什么、如何支持多主题、以及与上游内容/版式/交互的边界。
> 依据：DTCG 令牌三层模型、Ant Design 5 令牌+算法体系、Material 3 参考/系统/组件令牌、css-architecture 企业级换肤管线、fearchitect/maisoncode 语义解耦实践。

---

## 1. 核心结论：一个令牌系统，一个默认主题，架构预留「多主题」

- **不是一个固定皮肤，也不是塞一堆互不相关的主题。**
- 正确模型：**一套稳定的语义令牌（semantic token）是契约；「主题」只是把一组值赋给这套契约。**
- 切换主题 = 改一个属性（`data-theme` / `data-brand` / `data-density`），组件只引用语义变量、不引用具体色值 → 换肤零返工。
- 权威佐证：fearchitect / maisoncode / css-architecture 一致指出——**语义令牌把「意图」与「取值」解耦，换肤只动语义层，原语与组件不变。**

**落地到 skill**：
- ship = 令牌契约（语义层命名）+ 一个默认主题值集（wshoto 品牌浅色·舒适，作为内置默认皮肤）+ 切换机制说明。
- 默认 `:root` 即生效，零配置即可用。
- dark 变体、`data-brand` 客户换色以「几行即可开启」的方式文档化，**不在现在堆多套**，但 CSS 结构必须支持随手加。

---

## 2. 三层令牌模型（DTCG / Ant / Material 3 同源）

| 层 | 名称 | 示例 | 说明 |
|---|---|---|---|
| L0 | 原语 Primitive | `--ws-blue-500:#2D60E0` | 原始调色板/刻度，无语义，组件**禁止直接引用** |
| L1 | 语义 Semantic（**主题契约**） | `--ws-color-bg` `--ws-color-text` `--ws-color-primary` `--ws-space-md` `--ws-radius-md` | 承载意图；**主题切换只改这一层** |
| L2 | 组件 Component | `.card{background:var(--ws-color-surface)}` | 组件级消费语义令牌 |

- 方向性：原语 → 语义 → 组件，**禁止反向依赖**（css-architecture 明确）。
- 语义层是稳定 API：上游/组件永远只写 `var(--ws-color-primary)`，不写 `#2D60E0`。

---

## 3. 主题是正交三轴，不是单一枚举

| 轴 | 属性 | 取值 | 来源/说明 |
|---|---|---|---|
| ① 色彩方案 | `data-theme` | `wshoto`(默认) / `dark` | Ant：`defaultAlgorithm` + `darkAlgorithm` |
| ② 密度 | `data-density` | `comfortable`(默认) / `compact` | Ant：`compactAlgorithm`；行距/间距可收紧 |
| ③ 品牌强调 | `data-brand` | 默认主色 / 客户换色 | Material 3 动态色；css-architecture：`[data-brand]` 叠加层，**绝不 fork 组件样式** |

- 三轴可任意组合（Ant 明确：dark + compact 可叠加）。
- 主题数量开放：契约固定，值集可无限追加，不改动任何组件。

---

## 4. 切换机制与零闪烁（Zero-FOUC）

- **运行时换肤**：`:root` 默认主题；`[data-theme="dark"]` 只覆写语义层；JS 设 `documentElement.dataset.theme` 即瞬切，无 React 重渲染、无类名抖动。
- **零 FOUC 四阶段管线**（css-architecture）：系统偏好(`prefers-color-scheme`) → 手动覆盖(localStorage/cookie) → 令牌交换(`[data-theme]` 重映射 CSS 变量) → 首屏绘制。手动意图优先级最高。
- **主题即数据**：令牌以 JSON/map 表达，可经 Style Dictionary 编译；本 skill 手写 CSS 变量等价实现。

---

## 5. 命名约定

`--[前缀]-[类别]-[角色][-状态]`
- 前缀 = 系统短名（`ws`）；kebab-case 全小写。
- 语义令牌**不带色阶后缀**；原语带刻度（`-500`）。
- 状态后缀限定：`-hover` `-active` `-focus` `-disabled` `-selected` `-error`。
- 例：`--ws-color-text-disabled` `--ws-space-md` `--ws-blue-500`。

---

## 6. Shell 与主题是两件事（承接「不干扰内容规划」边界）

- **外壳（布局/交互）**：侧边栏、顶栏、锚点导航、标签页、查询框、导出按钮、筛选器 → 属于内容与 UX 决策，**不是主题**。
- **主题（视觉令牌）**：仅颜色 / 字体 / 间距 / 圆角 / 阴影 / 层级。
- skill 可提供**可选外壳原语**（`.app-shell` `.sidebar` `.topbar` `.anchor-nav` `.tabs` `.panel-grid` `details.fold`），但它们是**独立层**——主题不约束它、它也不依赖主题契约之外的东西。
- 同一份主题必须能套在任意外壳上（单栏报告 / 侧栏+锚点看板 / 网格墙 / 暗色工作站，AdminLTE 五类）。

---

## 7. skill 该 ship 什么（边界总表）

| 项 | 是否 ship | 说明 |
|---|---|---|
| 令牌契约（语义层命名） | ✅ 必 ship | 稳定 API，全局唯一 |
| 默认 wshoto 值集（浅色·舒适） | ✅ 必 ship | `:root` 即生效，零配置 |
| 切换机制说明 + 零 FOUC 片段 | ✅ 必 ship | 让上游能开暗色/换色 |
| dark 变体 snippet | 🔶 文档化预留 | 几行即可开启，不强制堆多套 |
| `data-brand` 客户换色 snippet | 🔶 文档化预留 | 叠加层，不 fork |
| 外壳原语（sidebar/anchor/tabs…） | 🔶 可选 | 上游按需取用，不取不影响主题 |
| 内容 / 图表形式 / 版式 / 查询导出 | ❌ 不碰 | 上游决定，skill 只套皮肤 |

---

## 8. CSS 骨架（落地参考，与 `theme.css` 实际命名一致）

```css
/* L0 原语（稳定不变） */
:root{
  --c-brand:#2D60E0; --c-positive:#19B98C; --c-risk:#EB7954; --c-neutral:#8593A8;
  --c-brand-soft:#EAF0FF; --c-brand-hover:#244FB8;
  --g-0:#FFFFFF; --g-50:#F4F7FC; --g-200:#E4EAF3; --g-300:#DDE5F2; --g-500:#66758C;
  --g-700:#3A4A66; --g-900:#172033; --g-950:#0F1622; --g-900s:#18202E;
  /* 模块化字号阶梯（仅 7 档，组件一律引用，禁止散写 font-size） */
  --fs-caption:12px; --fs-body:14px; --fs-md:16px; --fs-lg:18px;
  --fs-xl:22px; --fs-2xl:28px; --fs-display:30px;
  --lh-tight:1.3; --lh-body:1.6;
  --sp-3:16px; --radius:12px; --control-h:38px; /* 间距/圆角/控件高度：部分可被 data-density 覆写 */
}
/* L1 语义 = 默认主题 wshoto 浅色（零配置即生效） */
:root, [data-theme="wshoto"]{
  --bg:var(--g-50); --card:var(--g-0); --text:var(--g-900); --muted:var(--g-500);
  --border:var(--g-200); --source-bg:var(--c-brand-soft);
  --surface-2:#F5F7FB; --hover:#F9FBFF; --line:var(--g-300); --text-soft:var(--g-700);
  --on-accent:#FFFFFF;
}
/* 叠加层 A：暗色（仅覆写语义层，组件零改动） */
[data-theme="dark"]{
  --bg:var(--g-950); --card:var(--g-900s); --text:#E6EAF0; --muted:#9AA7BC;
  --border:#2A3548; --source-bg:#1B2740; --surface-2:#1E2738; --hover:#222C40;
  --line:#2A3548; --text-soft:#A9B4C6;
}
/* 叠加层 B：品牌强调（叠加层，绝不 fork 组件） */
[data-brand="client-a"]{ --c-brand:#7A5CFF; --c-brand-soft:#EFEAFF; --c-brand-hover:#6648E0; }
/* 叠加层 C：密度（正交轴，可与暗色组合） */
[data-density="compact"]{ --sp-3:12px; --radius:10px; --control-h:32px; --fs-body:13px; --lh-body:1.5; }
/* L2 组件：只引用语义变量；控件统一高度避免大小不一 */
.card{ background:var(--card); border:1px solid var(--border); border-radius:var(--radius); padding:var(--sp-3); }
.search{ display:inline-flex; align-items:center; gap:8px; height:var(--control-h);
  border:1px solid var(--border); border-radius:8px; }
.search:focus-within{ border-color:var(--c-brand); box-shadow:0 0 0 3px var(--c-brand-soft); }
.select select{ appearance:none; height:var(--control-h); padding:0 34px 0 12px;
  border:1px solid var(--border); border-radius:8px; } /* 自定义 SVG 箭头，消除系统箭头贴边 */
```
```

---

## 9. 一句话定位（写入 SKILL.md）

> data-viz-output 是**分析表达纪律 + 设计令牌库**：定义一套稳定的语义令牌契约，ship 一个默认主题值集（wshoto 品牌浅色·舒适，作为内置默认皮肤），并支持通过 `data-theme`/`data-brand`/`data-density` 正交叠加多主题。它只管视觉令牌与分析纪律，不预设内容、不约束版式（含菜单/锚点等外壳）、不裁剪查询/导出等交互。
