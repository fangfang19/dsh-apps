# 可执行分析模板

可执行模板用于统计口径重复、需要周期复盘或希望减少模型计算与 Token 消耗的场景。模板不是提示词集合，而是“模板配置 + 确定性统计 + AI 语义字段 + 检查点 + 结果校验”的执行方案。

## 什么时候使用

- 用户希望每天、每周或每月使用相同口径复盘；
- 多次分析需要相同指标、字段和表格结构；
- 用户明确要求用模板或脚本快速统计；
- 请求同时包含确定性统计和聊天语义判断；
- 用户希望创建、修改或复用一种分析方案。

一次性开放问题、最新消息和小范围自由分析不需要套用可执行模板。

## 内置模板

| 模板 | 主维度 | 用途 | 看完必须回答的决策问题 |
| --- | --- | --- | --- |
| `group-business-review` | 群 | 客户群活跃统计、经营事项、状态、待办、风险和机会；含高频话题与客户共性诉求 | 哪些群在活跃/沉默、活跃是否集中？群内哪些事项卡住或有风险？客户关心什么话题、有哪些机会？哪些待办未闭环、谁负责？ |
| `customer-product-interest` | 客户 | 产品兴趣、需求、购买信号、异议和下一步 | 客户关注什么、需求背景？离成交还差什么？下一步谁做、何时完成？ |
| `employee-sales-review` | 员工 | 销售推进、承诺履行、高风险客户和辅导建议 | 沟通覆盖是否正常、谁该跟没跟？承诺兑现了吗、有无客户风险？该辅导谁、优先级？ |
| `service-quality-review` | 员工 | 单聊响应统计（首响/中位/P90/未回复轮次）、问题解决、承诺和服务改进 | 响应速度如何？哪些问题没闭环、客户情绪有无负面原话？改进动作谁负责？ |
| `customer-risk-review` | 客户 | 投诉、退款、差评、竞品、退群等风险信号排查：风险等级、证据链、处理状态、责任人与下一步 | 哪些客户有投诉/退款/流失风险、等级和证据？处理到哪一步、谁负责？下一步动作与时限？ |
| `customer-handover` | 客户 | 换人跟进交接摘要：关键沟通节点、进行中事项、承诺、风险与接手第一步 | 接手必知的关键事项？有哪些进行中/承诺/风险要交接？接手后第一步做什么？ |
| `conversation-workload` | 员工 | 员工会话活跃度；支持正文和专区元数据，不进行语义分析 | 工作量是否均衡、谁偏少/偏多？客户互动比例如何？谁的活跃量级异常？ |

模板的 `decision_questions` 字段就是上表「看完必须回答的决策问题」，输出结论与看板时按这些决策问题组织，不跑题。

使用以下命令查看实际模板，不把列表重新写入主 Skill：

```bash
python3 scripts/template_runner.py list
python3 scripts/template_runner.py describe --template group-business-review
```

## 执行链路

### 1. 完整取数

可执行业务分析默认使用完整模式：

```bash
python3 scripts/conversation_export.py \
  --biz-params '<明确北京时间范围与对象条件>' \
  --output-dir '<取数目录>' \
  --mode full
```

`messages` 模式使用分析包；`metadata` 模式只有 `conversation-workload` 可直接读取导出的 `records.jsonl`。只返回会话 ID 时不能根据 ID 推算消息指标。

### 2. 准备模板

```bash
python3 scripts/template_runner.py prepare \
  --template group-business-review \
  --packets '<取数目录>/conversation-packets.jsonl' \
  --output-dir '<模板运行目录>'
```

专区员工活跃度：

```bash
python3 scripts/template_runner.py prepare \
  --template conversation-workload \
  --metadata-records '<取数目录>/records.jsonl' \
  --output-dir '<模板运行目录>'
```

`prepare` 会：

- 按模板选择群、客户、员工或会话主维度；
- 使用稳定 ID 建立唯一分析单元；
- 去除长会话数据包的重叠消息；
- 计算模板统计指标；
- 生成 `template-units.jsonl` 和 `statistics.json`；
- 生成模型需要填写的 `semantic-input.jsonl`；
- 需要语义分析时自动创建 `analysis-progress.json`。

### 3. 完成语义字段

模型根据 `semantic-input.jsonl` 中的单元、来源会话和字段要求读取对应完整会话包，只填写模板要求的语义字段。每批结果必须包含 `unit_id`，保存为 JSON 数组、JSON 对象或 JSONL 后写入检查点：

内置语义模板使用字段级证据。每个字段包含自己的 `value` 与 `evidence`，不能用一组公共证据支持所有结论。每条证据至少包含 `quote`、`time_bjt` 和 `conversation_id`；可获得时同时包含 `message_id`、`speaker_role` 和 `speaker_name`。例如：

```json
{
  "unit_id": "customer-123",
  "needs": {
    "value": ["希望下周完成试用环境部署"],
    "evidence": [{
      "quote": "最好下周能让我们先试起来",
      "time_bjt": "2026-09-03 14:20:00",
      "conversation_id": "conversation-456",
      "message_id": "message-789",
      "speaker_role": "customer",
      "speaker_name": "客户名称"
    }]
  }
}
```

不得把概括性转述写进 `quote` 冒充原文；原消息没有时间或会话定位时，应先回查分析包，不得编造。

```bash
python3 scripts/analysis_checkpoint.py put-batch \
  --progress '<模板运行目录>/analysis-progress.json' \
  --results-file '<本批结果.json>'

python3 scripts/analysis_checkpoint.py status \
  --progress '<模板运行目录>/analysis-progress.json'
```

统计模板的 `semantic_fields` 为空时跳过这一步，直接合并结果。

### 4. 合并与校验

```bash
python3 scripts/template_runner.py merge \
  --run-dir '<模板运行目录>'
```

输出：

- `final-results.jsonl`：一行一个群、客户、员工或会话，可直接转换为智能表格记录；
- `validation.json`：对象数、唯一主键、缺失字段和是否部分完成；
- `statistics.json`：模板整体统计。

默认不允许缺少分析单元或模板字段。只有用户明确接受部分结果时才使用 `--allow-partial`，并披露未完成数量。

## 用户指定字段

模板默认字段不是强制字段。用户指定统计指标或语义字段时，在准备阶段覆盖：

```bash
python3 scripts/template_runner.py prepare \
  --template customer-product-interest \
  --packets '<conversation-packets.jsonl>' \
  --output-dir '<模板运行目录>' \
  --metrics-json '["message_count","conversation_count","last_active_time"]' \
  --semantic-fields-json '[
    {"name":"interested_products","description":"客户明确关注的产品","evidence_required":true},
    {"name":"budget","description":"客户明确表达的预算信息","evidence_required":true}
  ]'
```

支持覆盖主维度，但优先选择语义相符的模板；不要为了复用而把客户模板机械改成员工模板。

## 确定性统计与 AI 分工

脚本可直接计算：消息数、单聊/群聊会话数、参与人数、客户/员工发言数、员工活跃天数、首末活跃时间、员工消息类型分布和单聊轮次响应间隔（`single_chat_reply_metrics`，含**首响/中位/平均/最大/P90 回复秒数**与「范围内未回复轮次数」）。

单聊响应指标只表示“当前时间范围内，客户消息轮次到下一条员工消息的间隔”，不能直接等同于服务质量、超时或最终未回复。

AI 负责：总结、需求、产品兴趣、购买意向、异议、销售阶段、情绪、风险、未闭环事项、待办和证据选择。禁止用脚本关键词、正则或词表替代这些语义判断；用户要"记录本身"还是要"结论判断"，以及输出结构化文本还是看板，同样由模型按语义判断（见 SKILL.md「先判意图与形态」），不由词表决定。

## 新增模板

新模板放在 `templates/<name>.json`，至少包含：

```json
{
  "schema_version": 1,
  "name": "template-name",
  "display_name": "用户可理解的名称",
  "description": "适用问题和输出",
  "decision_questions": ["看完这个模板必须能回答的业务决策问题（2~4 条）"],
  "dimension": "group|customer|employee|conversation",
  "data_modes": ["messages"],
  "evidence_mode": "per_field",
  "conversation_types": ["single", "group"],
  "metrics": ["message_count"],
  "semantic_fields": [
    {"name": "summary", "description": "字段业务定义", "evidence_required": true}
  ]
}
```

新增后运行 `template_runner.py list/describe` 和自动化测试。不要把一次客户的临时字段直接固化成通用模板；只有统计方式、业务定义和输出会重复使用时才新增。
