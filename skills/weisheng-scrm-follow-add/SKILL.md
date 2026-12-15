---
name: weisheng-scrm-follow-add
display_name: 微盛SCRM写客户跟进
display_name_en: Weisheng SCRM Follow-up Add
description: "微盛企微管家 SCRM 写客户跟进：给客户添加一条跟进记录，可填跟进方式、跟进内容、拜访定位、附件，以及该租户跟进模块下的自定义字段（字段与选项每次实时读取，不预设）。当用户要给客户写跟进、记一条跟进、添加跟进记录、记录拜访/电话/线上会议沟通情况时使用。触发词：写跟进、添加跟进记录、跟进记录、记拜访、记跟进。"
description_zh: "微盛企微管家 SCRM 写客户跟进：定位客户→实时获取跟进模块自定义字段配置→组装提交→写后校验。自定义字段因租户因人而异，只固化流程与方法，不固化任何一次的配置快照。"
description_en: "Adds a follow-up record to a customer via the Weisheng WeCom SCRM connector: locate the customer, fetch the follow module's custom-field config live, assemble fieldMap (including cascade fields), submit and verify. Process-only by design — field configs differ per tenant and are never baked in."
category: 商业运营
version: 1.0.6
author: 微盛企微AI管家
license: proprietary
---

# 微盛·写客户跟进

顺序只有一条：先定位客户，再实时取字段配置，最后提交校验。跳过字段配置直接拼 fieldMap，是写废跟进的第一原因——字段人人不同、随时可改。

## 范围

只做「客户」对象的跟进新增：一条跟进的定位、组装、提交、校验。不查跟进列表（仅写后校验时顺带用）、不写联系人/商机/企业跟进、不批量群写。

## 调用纪律

接口通过 `mcp__weisheng-scrm` 连接器工具调用，调用链路由连接器自身强制：**首次涉及 API 调用前必须先 `fetch-url` 读取接口总览（https://open.wshoto.com/doc/pages/claw/CLAW_SUMMARY.md），再 `list-apis` 定位接口，`fetch-api-doc` 阅读文档后方可 `call-api`**。不得跳步，不得凭记忆直接拼参数。

## 澄清纪律

信息不足时先问清再动手，一次问全，不反复追问。缺以下任一项时必须先问：

- **跟进对象不唯一**：用户没说给哪个客户写，或按名称匹配到多个客户。
- **跟进内容缺失**：没有本次跟进的实质内容。
- **跟进方式不明**：内容里无法判断是企微联系/拜访/电话/线上会议/其他，且影响位置字段等提交参数。

以下情况不重问：用户已明确对象和内容，仅个别可选自定义字段没提（那些字段留空即可，不必逐个追问）；用户明确要求「先写一条」用于验证。

## 操作流程

### Step 1 定位客户，取 externalUserId

- 用户提供客户名/关键词时，先走客户列表分页查询定位唯一客户，取 `externalUserId`。
- 匹配到多个客户时列出候选让用户选，不要自行猜测。
- 用户直接给了 externalUserId 则跳过查询。

### Step 2 获取跟进模块自定义字段配置

- 调用「获取模块自定义字段展示配置」，`moduleKey=follow`。
- 这是确定 fieldMap 可填字段与级联选项的唯一可信来源，**不得凭记忆或历史快照拼 fieldMap**——自定义字段可被管理员随时增删改，每次写跟进都应实时获取。
- 字段结构判断、级联选项取值、value 格式详见 `references/custom-fields.md`。

### Step 3 收集与组装参数

- 必填四项：`externalUserId`、`followContent`（跟进正文）、`contactType`（跟进方式，传中文枚举）、`dealType`（固定传 1）。
- 跟进方式为「拜访」时需 `locationName` + `lat` + `lng`；其他方式不传位置。
- fieldMap 只填有值的字段，没有值的字段不要传空字符串。
- 完整字段清单、attachment 子结构、请求示例、成功判定见 `references/field-spec.md`。

### Step 4 提交

- 选项类字段（单选/多选/级联/标签）value 统一为「选项对象数组的 JSON 字符串」，格式已定型，无需试错；写成数组本身会失败，提交前核对类型。
- 只在遇到界面新增的字段类型、或接口文档未收录的枚举值时，先单条验证再批量。
- 成功判定：外层 `success=true` 且业务返回 `data.response` 为 `true`。`success=false` 时按 error/message 排查后原样告知用户，不擅自重试写操作。

### Step 5 写后校验

- 提交成功后，走「跟进记录分页查询」按该客户拉最近一条，确认内容与 fieldMap 落库正确，再向用户汇报结果。
- 含选项类字段（单选/多选/级联/标签）的跟进有异步转换：**立即回查只是中间态，必须等约 3–5 分钟复查**，看该字段是选项数组还是空数组 `[]`。只查一次就报“写入成功”会误判。
- 校验发现字段缺失或值不对时，如实说明差异，不要声称写入成功。

## 边界

- 只写「客户」对象的跟进。联系人、商机、企业等其他对象的跟进不在本技能范围。
- 跟进记录、客户动态、会话存档是三类不同数据，不互相替代；用户要聊天记录或客户动态时不走本流程。
- 目录中存在带 🔖 标记的「新增跟进记录」多对象接口：仅当用户明确点名该接口名时才考虑，其余一律走「添加客户跟进记录」。
- 附件需先上传 COS 获取 URL 才能提交；COS 上传前置链路未经验证时，告知用户附件暂不可写，不要伪造 URL。
- 自定义字段因租户、因人而易：不把任何一次获取到的字段清单写进交付物或示例当通用答案；字段值含个人信息时按脱敏规则处理。

## Resources

### references/field-spec.md
「添加客户跟进记录」完整字段定义：顶层参数、fieldMap、attachment 子结构、请求示例、返回层级说明。组装参数时参照。

### references/custom-fields.md
自定义字段配置接口的调用方式、返回结构（field/group 两种模式）、字段类型与取值方法、级联 params 树定位、通用性红线与待实测项。Step 2 与组装 fieldMap 时参照。
