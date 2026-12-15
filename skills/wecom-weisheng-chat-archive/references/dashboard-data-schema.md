# 看板数据契约与渲染

**本文件是可选能力参考，不是强制约束。** 看板输出以 @references/dashboard-blueprint.md 的内容蓝图为准：先定业务目标、必答业务问题与内容模块，再决定表达形式；**样式、主题、组件与布局均不强制**，输出结构由当次内容推导，禁止复用上一次的布局。本文件的组件清单仅说明「常见表达形式通常怎么呈现」，是能力速查，不是规划来源；`scripts/render_dashboard.py` 只是可用的确定性渲染通道之一，不要求必须使用——直接输出 HTML 亦可，唯一硬约束是数字必须来自真实导出与确定性统计、原文引用必须真实可核验。

## 调用方式

```bash
python3 scripts/render_dashboard.py <看板数据.json> <输出.html>
```

- 入参为下方契约的 JSON 文件，出参为独立 HTML（可离线打开、可转发）。
- 带 `snapshots` 时自动启用周期/范围筛选交互（同一份文件内切换快照，不查询实时数据）。

## 数据契约（对齐微盛统一看板）

顶层字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `mode` | `"dashboard"` / `"report"` | 看板用 `dashboard`：先指标图表再解读；报告用 `report`。 |
| `demo` | bool | **虚拟/示例数据必须为 `true`**；真实数据置 `false`。 |
| `title` / `subtitle` | string | 看板标题与副标（纯中文，不附英文）。 |
| `period` | string | 统计周期（北京时间）。 |
| `source` | string | 数据来源与口径说明；真实数据必须写清授权范围与覆盖，不得留空。 |
| `highlights` | `[{label,title,text}]` | 首屏重点观察，最多 3 项。**每条须是业务发现**：一句结论 + 一个支撑数字（`title` 内须含数字）；`text` 补充口径或结构。**不得**用「仅作提示不作判定」「需人工复核确认」这类边界声明占位——边界集中到 `source` 或末尾「口径与边界」段，全篇边界声明只出现一处。 |
| `metrics` | `[{label,value,unit,note}]` | 顶部指标卡；`value` 缺失用 `null`（显示「暂无数据」），不补零。 |
| `pie` | `{title,note,items:[{label,value,tone}]}` | 互斥占比，1–4 类；合计为零不绘假占比。 |
| `structure` | `{title,items:[{label,value,tone}]}` | 总量+占比结构，最多 4 类（如群健康分布）。 |
| `heatmap` | `{title,note,unit,x_labels,y_labels,values}` | 二维分布（星期×0–23 时或员工×日期）；`null` 为缺数。 |
| `wordcloud` | `{title,note,unit,items:[{label,value}]}` | 关键词频次，最多 40，零权重不展示。 |
| `trend` | `{title,labels,series:[{name,tone,values}],expected_total?}` | 折线趋势，≤4 序列；缺失值断开、不补零。**可选 `expected_total`**：当该趋势是某个总量的逐日/逐期拆分时，填总量值，渲染器会自动校验「所有序列合计 == expected_total」，防止分项之和与宣称总量对不上。 |
| `comparison` | `{title,items:[{label,value}],expected_total?}` | 分类横条（如各群/员工对比），不自动解释质量。**可选 `expected_total`**：当横条是某个总量的逐类拆分时，填总量值，渲染器自动校验「分类合计 == expected_total」。 |
| `funnel` | `{title,note,items:[{label,value}]}` | 同口径递减阶段人数，不得把互动视为成交。 |
| `execution` | `{title,items:[{label,done,target}]}` | 实际执行量/目标，须 0≤done≤target。 |
| `sections` | `[{title,text}]` | 纯文本解读段落。 |
| `table` | `{title,columns,rows}` | 明细表；行列长度须一致。 |
| `actions` | `[string]` | 下一步建议，≤5 条，按「影响面 × 可执行性」排出先后。每条须是**可执行动作**（谁做、做什么、看哪个指标）；`核实口径`、`需另行确认`、`不作推断`、`接入后再分析` 属边界内容，写进边界段，不占行动建议条目。须可追溯到分析。 |
| `snapshots` | `[{period,scope,report}]` | 可选完整报告快照，用于筛选切换。 |

`value` 一律为有限数字或 `null`；`tone` 取 `growth`(蓝/新增) / `positive`(绿) / `risk`(橙) / `neutral`(灰)。完整视觉规则见 `references/dashboard-style.md`（渲染器已内置，仅在需要调整视觉时读取）。

## 组件能力参考（不是规划来源）

**使用顺序**：先按内容蓝图确定「每个模块要回答什么、需要什么证据」，再查下表确认渲染器能否直接支撑；下表只是常见映射的速查，缺的组件按蓝图第四步扩展。

| 分析来源（常见场景） | 渲染器可直接支撑的组件 |
| --- | --- |
| `mode=messages` + 内置模板（`group-business-review`/`employee-sales-review`/`service-quality-review`/`customer-product-interest`） | `metrics` 取自模板 `metrics`；`semantic_fields`（summary/status/todo/risk/opportunity 等）归纳进 `highlights` 与 `table`（对象×字段）；`suggested_action` 进 `actions`。 |
| 开放式分析（`analysis-result-schema` 逐单元 `findings`） | 按 `type`（risk/opportunity/commitment/todo…）做 `structure` 分布；`table` 列对象/类型/标题/状态/证据数；`suggested_action` 进 `actions`。 |
| `mode=metadata`（`conversation-workload` 活跃度） | `metrics`（消息量、活跃员工、群数）+ `heatmap`（星期×24h）+ `trend`（按日）+ `comparison`（按员工/群）；**不得**生成需求/情绪/风险等语义结论。 |

- 结构化统计来自 `template_runner.py merge` 的 `final-results.jsonl` / `statistics.json`；语义结论与证据来自 `analysis_checkpoint.py` 逐单元结果。
- AI 负责归纳组装 JSON 与叙述；脚本只渲染，不替你下结论。

## 输入校验与失败处理（仅在使用 render_dashboard.py 渲染时适用）

渲染器只接受「能安全展示」的数据，异常输入一律**明确拒绝**而不是静默错渲染：

| 输入 | 行为 |
| --- | --- |
| 正文含 HTML 标签、脚本或 `{{}}` 占位符（聊天内容里完全可能出现） | 全部按纯文本转义显示，不会被当作标记执行 |
| `value` 为 `NaN` / `Infinity` / `null` | 统一显示「暂无数据」，不会显示 `nan`/`inf` |
| 布尔值 | 显示「是/否」，不出现英文 `True`/`False` |
| 文本字段收到对象或数组 | 报错：文本字段必须是标量（属于组装错误，不静默输出 Python 结构） |
| 缺 `title`、`table` 行列不齐、`columns` 为空、快照缺 `source` 或周期范围重复 | 报错并指出具体原因 |
| 单序列趋势合计与「总/合计/全量/总量」类指标冲突；或 `expected_total` 与分项合计不符 | 报错「看板数据内部数字不自洽」并指出冲突项（防趋势合计与总量、横条合计与声明总数互相矛盾） |
| JSON 语法错误 | 报错并给出出错行列 |

失败时进程以非零码退出，stderr 只输出**一行可读原因**（不含 Python 异常栈）；据此可判断是数据组装问题还是脚本问题，并按 SKILL.md 的边界条款回退为结构化文本结论。需要完整栈排查时设 `DASHBOARD_DEBUG=1`。

## 约束

- 所有时间按北京时间；结论只覆盖当前权限、筛选条件与实际读取范围。
- 示例/演示数据一律 `demo: true` 并虚拟脱敏，**不得写入真实客户、员工、群名称或电话**；`wordcloud` 关键词须先脱敏，不展示姓名等敏感信息，且不把词频推断为需求强度或成交意向。
- 缺失值显示「暂无数据」或断线，**禁止补零、禁止无依据环比或因果归因**。
- 真实数据 `demo: false` 且 `source` 写清授权范围与统计口径。
- 洞察按「现象 → 推测 → 验证 → 动作」四步组织，不省略推测与验证；动作域与首屏组织见 @references/insight-and-action-playbook.md。

## 示例

示例与样式参考文件不随技能分发；输出以内容蓝图为准，不参考示例结构。
