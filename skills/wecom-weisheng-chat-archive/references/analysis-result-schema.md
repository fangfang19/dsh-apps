# 开放式分析结果契约

开放式批量分析使用 `analysis_checkpoint.py` 的默认 `generic` 结果格式。每个分析单元必须输出一个对象：

```json
{
  "unit_id": "稳定分析单元 ID",
  "findings": [
    {
      "type": "risk|opportunity|need|objection|commitment|todo|summary|其他明确类型",
      "title": "简短结论",
      "summary": "事实、状态及影响",
      "status": "open|in_progress|closed|unknown|not_applicable",
      "confidence": "high|medium|low",
      "fact_or_inference": "fact|inference",
      "evidence": [
        {
          "quote": "最短必要原文",
          "time_bjt": "YYYY-MM-DD HH:MM:SS",
          "conversation_id": "会话 ID",
          "message_id": "可获得时填写",
          "speaker_role": "customer|employee|robot|unknown",
          "speaker_name": "可获得时填写"
        }
      ],
      "owner": "明确约定时填写，否则为 null",
      "deadline": "明确约定时填写，否则为 null",
      "suggested_action": "具体、可执行且不冒充已约定的建议"
    }
  ]
}
```

## 约束

- 没有发现时使用空 `findings`，不为凑数编造结论。
- 每条 finding 必须有证据；`quote` 不得使用概括性转述冒充原文。
- `fact_or_inference=inference` 时，`summary` 要说明推断依据；置信度按证据直接性和上下文完整性判断。
- 同一事项跨消息合并，状态变化写进同一 finding；不同事项分开。
- `owner`、`deadline` 只记录会话中明确约定的内容，建议动作放入 `suggested_action`。
- `analysis_checkpoint.py put-batch` 会拒绝缺少必需字段、证据或定位信息的开放式分析结果。

可执行模板使用模板自己的字段集合，并在 `template_runner.py merge` 阶段验证所需证据；两种格式不得混用。
