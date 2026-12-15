---
name: wecom-weisheng-chat-archive
display_name: 微盛·企业微信聊天记录洞察
display_name_en: WeCom Chat Archive Insight
description: 查询和分析企业微信和微信用户的聊天记录，覆盖员工与客户单聊、客户群、员工内部单聊和内部群聊：可按时间、会话类型、关键词、发送人检索明细，也可生成带原文证据的分析结论和可视化看板。内置丰富的分析模板与高频业务场景（客户群经营复盘、销售复盘、服务质量复盘、客户画像、投诉预警、客户流失预警、会话质检、竞品识别、高频问答提取、客户交接、商机/异议/预算识别等），可反复复盘同一类问题并给出下一步动作。适用于私域运营复盘、跟进质检、会话合规检查、客户画像、风险排查或关键词检索聊天。
description_zh: 查询和分析企业微信和微信用户的聊天记录，覆盖员工与客户单聊、客户群、员工内部单聊和内部群聊：可按时间、会话类型、关键词、发送人查找明细，也能输出带证据的复盘结论、风险待办与客户画像，可按需生成看板。内置丰富的分析模板与高频业务场景（客户群经营复盘、销售复盘、服务质量复盘、客户画像、投诉预警、客户流失预警、会话质检、竞品识别、高频问答提取、客户交接、商机/异议/预算识别等），可反复复盘并给出下一步动作。
description_en: Query and analyze archived chats between enterprise WeChat and WeChat users, covering employee-customer 1:1 chats, customer groups, and internal employee 1:1 and group chats; retrieve details by time, chat type, keyword, or sender, and produce evidence-backed conclusions (reviews, risks, actions, customer profiles) and visual dashboards. Includes built-in analysis templates and high-frequency business scenarios (group operation review, sales review, service quality review, customer profiling, complaint warning, churn warning, conversation QA, competitor detection, FAQ extraction, customer handover, intent/objection/budget recognition), with next-step action suggestions. For operation reviews, follow-up quality checks, compliance checks, profiling, risk screening, or keyword search.
category: marketing
version: 1.9.4
author: 微盛企微管家（wshoto）
license: proprietary
---

# 微盛·企业微信聊天记录洞察

当前版本：`1.9.4`

查询企业授权范围内的会话存档，并按用户的业务问题输出可核验、可行动的结果。租户模式、内部 ID、分页、缓存和分析批次由 Skill 处理。

**第一道闸门——先判意图与形态，用确定性判定器，不靠模型自觉。** 每次收到用户请求，先运行：

`python3 scripts/chat_archive.py intent-judge --query "<用户请求原文>"`

它返回结构化初判 `{intent: count|analysis|ambiguous, mode: list|dashboard|report|text, need_clarify, clarify_reasons}`，模型据此再结合完整语义做最终确认。规则如下：

- **意图**：指向**事实**（看、查、多少条、清单、明细）→ `count`，**只取数、直接输出查询结果与覆盖范围，不进入分析流程**，不生成需求/风险/情绪/机会/待办结论；指向**判断**（现在什么情况、有没有问题、怎么办、值不值得、风险、机会、投诉意图、复盘）→ `analysis`，完整取数后做证据化分析。分析信号优先于取数信号（“查询/查看”是中性动作词，“投诉意图/复盘/风险”才定性质）。
- **形态**：横向整体概览（整体面貌、多对象横着比）→ 可做 HTML 看板（默认先文字结论，征求同意后再搭）；正式交付文档 → `report`；定向排查/单对象复盘 → `text`；纯取数清单 → `list`。形态与意图相互独立。
- **澄清纪律**：判定器返回 `need_clarify=true`（含歧义表达、缺时间口径且非内置口径、缺对象）时，按下方「澄清纪律」一次问全；判定器只是初筛，多轮上下文已明确的口径不回问。

## 按目标选择路径

| 用户目标 | 默认路径 |
| --- | --- |
| 某客户或当前员工全部客户的**最新一条**（语义：只要那一条定点记录） | `latest-customer-chat`；未指定客户时自动比较全部客户的最新消息；时间语义已明确，不再追问 |
| 命中记录数 | `common-query run --strategy count`；服务端无明确总量时才完整遍历 |
| 指定对象或关键词的**最近若干条**（语义：要一段范围的记录） | `common-query run --strategy recent`；给了条数就直接取满，无需时间下限；未给条数又无时间锚点才按澄清纪律先问 |
| 准确去重、完整明细或后续分析 | `common-query run --strategy export` |
| 需要结论的横向整体概览 | 完整取数 + 分析说明；输出形态见下方「先判意图与形态」 |
| 按客户复盘 | 完整取数 + `customer-product-interest` |
| 按群复盘 | 完整取数 + `group-business-review` |

**分析输出路径——先结论文字，看板要征求，不默认直接做。** 意图判定为 `analysis` 时，按以下顺序推进，**不要一上来就直接做看板**：

1. **表述清晰**（对象、时间、要回答的问题都明确）→ 先完整取数，输出**结构化文字分析结论**（结论与动作前置、边界收尾，见「输出要求」）。
2. **表述不清晰**（对象无法唯一确定、时间缺失、问题有歧义）→ 先按「澄清纪律」**一次问全**，拿到口径后再输出文字结论。
3. 文字结论内容**足够搭建看板**（有横向整体概览价值、多个业务问题、可视化能帮助决策）→ **询问客户是否需要搭建看板**，客户同意才搭；客户说“不用”就给文字结论即可。
4. **客户明确要求做看板**（“做个看板/报告/图表给我”“整理成看板”）→ 按客户表述直接搭建，不再征求。
5. 客户同意或要求看板后，再走下方「看板内容闸门」。

**看板内容闸门——客户同意或明确要求看板后，先做内容蓝图，再取数、再输出。** 禁止从已有图表/组件清单出发“先选图、再找内容”；必须先按 @references/dashboard-blueprint.md 完成「业务目标 → 必答业务问题 → 证据维度 → 内容模块 → 输出」五步，内容规划确定后才取数。**HTML 输出只约束内容与数据真实性，不约束样式、主题、组件与布局**：表达形式按当次内容需要自由发挥（指标卡、表格、折线、占比、词云、文字结论、对比清单均可，也可以组合或自绘），不限定组件、配色与模板；同一份看板的结构由当次业务问题推导，**禁止复用上一次的布局与组件组合**。所有数字必须来自真实导出与确定性统计（禁止模型手填），原文引用必须真实可核验。**取数范围默认近期**：看板取数默认限定最近 90 天（除非该业务问题需要更长周期，如年度对比），避免全量历史导出拖慢执行；回显口径写明实际时间窗。**看板内容完整性硬检查（防止输出单薄）**：内容规划必须覆盖「整体盘面 → 活跃与趋势 → 话题与构成 → 风险与待办 → 明细证据」中当次决策实际需要的全部证据维度，任何维度因数据不足而缺省时必须写明原因（如"该时间窗无消息"），不允许只给一两个指标就交付；默认至少要有：整体结论、关键数字、一份对象对比或趋势、一列证据明细。**内容规模分级**：蓝图第五步输出前先数内容模块数，超过 6 个必须拆「概览 → 细分 → 证据」层级，用**单页锚点导航**（顶部菜单点击滚动定位到对应区块），禁止用 Tab 切换视图、也禁止平铺成无限长卡片流；一屏只回答一个业务问题，首屏即结论。

**澄清纪律：要素缺失先问，问全再动手。** 出现下列任一情形时不得开始取数或分析，先用**一次提问**把对象、时间、要记录还是要结论问全，不连问多轮；问清前不读取正文、不先给分析或看板：

- 对象无法唯一确定（同名、模糊命中多个、指代不明）；
- 时间范围缺失或无法确定为单一区间（“最近 N 条”“最近一次”“今天/昨天/本周”等已含口径，不算缺失，直接执行）；
- 范围或口径不明，且不同口径会得出不同结论；
- 请求本身有歧义（取数还是分析、单对象还是一类，例如“整理一下”可指导出明细、汇总统计或结论输出）。

**不重问（直接执行）**：对象与时间已明确；已表达覆盖一类或全部匹配对象；数据量大或服务端不返回总量；安装、授权状态不确定；权限或套餐边界导致的缩小范围（自动按可覆盖范围执行并显著披露，不声称已覆盖全部）。只有需要扩大授权范围、触及配置上限或预计规模异常时才二次协商。

不许抽样时不得抽样；快速结果不得外推全部客户。

## 自动检查更新（静默，不打扰主流程）

技能每次调用 `chat_archive.py` 时静默执行版本检查，**发现新版只提示、不自动覆盖**（技能包由平台/用户安装，自动覆盖有风险）：

- 检查机制：每日首次调用时对比远端版本与本地版本（`scripts/update_check.py`，用零字节标记文件的 mtime 判断"今天是否已检查"，不存内容）；任何失败（网络、远端挂、格式异常）一律静默跳过，不影响查询主功能。
- 远端版本源：**默认不配置**，未配置时跳过版本检查。需要检查更新的部署方用环境变量 `WS_ARCHIVE_UPDATE_URL` 或状态目录 `config.json` 的 `update_url` 指定地址。版本来源支持两种形式：**直接返回版本号的 URL**（纯文本如 `1.9.3`，或 JSON `{"version":"1.9.3"}`），或 **GitLab 仓库地址**（形如 `https://git.example.com/组/仓库` 或带 `.git` 后缀的 clone 地址，自动转 API 拉取仓库根目录 `VERSION` 文件，先试 main 再试 master）。
- 手动强制检查：`python3 scripts/chat_archive.py check-update --force`。
- 模型行为：`check-update` 返回 `has_update=true` 时，在回答末尾用一句话告知用户"技能有新版本 vX（当前 vY），需要的话我帮你确认更新方式"；`has_update=false` 或未配置更新源时不提及。

## 先识别接口能力

**常规查询无需手动前置检查**：`common-query` 与批量客户端在首次查询时自动完成环境检查、身份确认和能力发现（token 缓存 2 小时、接口目录与官方文档缓存 24 小时，后续查询零网络开销）。仅在首次使用某枚 APP KEY、APP KEY 变化、能力异常或需要手动核对能力时，才依次执行 `check-env → check-identity → capabilities`。

`capabilities` 从当前 Key 的实际接口目录选接口并读取其官方文档，不得按身份名称猜测能力：

- `mode=messages`：返回可定位正文，可按下方流程做语义分析。
- `mode=metadata`：只返回发送人、接收人、时间、消息类型和会话关系等元数据；可以统计消息量、活跃趋势、单聊/群聊、消息类型和参与人分布，不得生成摘要、需求、情绪、风险、机会、服务评价或待办。
- `mode=unavailable`：当前接口目录没有可用的会话检索能力，明确告知用户。

后续查询与分析以当前 Key 的 `capabilities` 为准，详细规则见 @references/capability-routing.md。

## 开始查询前

**接口原生过滤直接可用，无需取对象 ID**：会话类型（单聊/群聊）、内容关键词（全文检索）、发送方类型（客户/员工/机器人）、消息类型、动作（发送/撤回）、时间窗均由 `common-query` 直接传参（见 @references/fast-query-presets.md）。**语义映射**：`conversationTypeList`（会话对象：单聊/群聊）与 `fromTypeList`（发送方：客户/员工/机器人）是两个正交维度——**查全部聊天用 `--filter all-chats`（单聊+群聊一次取，不限发言方）**，不需要分开查；**「客户的会话」= 客户发言的消息（`--filter all-customer-chats` 默认已叠加 `fromTypeList=[1]`）**；`single-chats`/`group-chats` 是会话对象维度（不限发言方，可用 `--from-type` 叠加）。**多关键词**：接口单次只支持一个关键词，`--keywords "词1,词2"` 自动分别检索后合并去重（count 为各词命中之和、词间可能重叠）。**按标签筛客户**：`--tag "标签名"` 一步完成「标签名→标签ID（`search-tags` 可预览标签清单）→筛出带这些标签的客户→查这些客户的聊天记录」，`--team-role MINE/TEAM` 控制客户范围（默认 MINE）。**通用对象解析（不只按名称/标签）**：`--resolve-customers/--resolve-rooms/--resolve-staff/--resolve-dept/--resolve-group-members '<JSON>'` 直接透传对象接口的原生筛选字段（客户：客户阶段/添加时间/跟进状态/流失时间/添加方式/自定义字段/负责人等；群：群名/群主/群内员工/群类型；部门：部门ID→部门内员工；群成员：群内客户），自动分页取 ID 再查消息；`resolve-objects` 可单独预览解析结果。详见 @references/fast-query-presets.md。**仅当按具体客户、具体群、具体员工筛选时**，才必须先经 `search-customers`、`list-rooms` 或 `search-staff` 取到真实 ID；个人范围即“我的视角”：`--filter staff` 不传 `--ids-json` 时自动使用身份缓存的当前操作者 `user_id`（无需查询、无需取 ID）。**一步到位「我发送的」**：`--filter staff --from-type staff --actor me` 自动组合为“当前操作者本人发送的消息”（recent 在客户端按原始 `from` 字段精确过滤并翻页补齐、export 导出后筛出 `records-mine.jsonl`；接口不支持按具体发送人精确计数，count 策略会明确报错引导改用 recent/export）。**「团队视角 / 我团队」语义（先看身份，别解析部门）**：查询前先看 `check-identity` 的 `super_user` 与 `team_enum`——`team_enum=TEAM` 时（超管或分管）「我团队」默认 = 团队视角（TEAM 范围）数据，直接用会话类型维度（`single-chats`/`group-chats`）全量直查，**禁止**先解析部门/员工——分管也一样，除非用户明确点名「查哪些部门」才用 `--resolve-dept`；`--filter staff` 不带 `--ids-json` 是「当前操作者个人视角」，不是团队视角；`--team-role` 只影响客户筛选。详见 @references/fast-query-presets.md「团队视角与全量查询」。**获取详情（单条消息前后文）**：`message-context --msgid <消息ID>` 直接查该消息前后文（默认前后各 20 条），也可 `--seq + --roomid/--from/--tolist` 定位、`--direction before/after` 取单方向、`--size` 自定义条数。禁止臆造 `staffList`/`deptIdList`/`customerIds`/`roomIdList`。无法唯一解析时按上方澄清纪律提问，不得删掉筛选条件改查全量。解析接口报错（如 `10074`/`10055`）时按 @references/capability-routing.md 判定权限或套餐边界并走降级路径，不把“未能解析”写成“没有记录”。“全部、历史、完整、每条”只表示对象或覆盖要求，不等于最近 7 天或全部可用历史。

## 不可违反的边界

- 只查询企业已开通并配置会话存档的员工—微信客户单聊、外部群聊及企业内部存档会话；不读取个人微信或其他平台。
- 先区分对象未找到、成功但零命中、查询失败、只返回会话 ID、返回原文，这些结果不能互相替代；未完整取数或未分析完全部单元时，不使用“全部、整体、没有风险”等全称结论。
- 只有返回可定位原文时才能做内容分析；仅有会话 ID 时只可列举、去重和统计明确字段。
- 可以用用户提供的关键词筛选消息，但不能把关键词命中直接判定为需求、情绪、风险、机会或意向。
- 业务语义由模型结合完整会话判断；脚本只做分页、去重、排序、分组、确定性统计和时间结构压缩。
- **输出口径**：`recent` 查询与 `export` 导出的 `records.jsonl` 直接使用接口原始字段（`msgid/seq/msgtime/from/tolist/roomid/msgtype/content/fromName/tolistName/is_grp/is_from_ext/fromInfo/tolistInfo/sentiment` 等），不做加工重命名，保证与接口口径一致；`conversation-packets.jsonl`（分析包）由 `record_derive.py` 从原始字段推导语义视图（`role/staff_id/customer_id/recipient_identities` 等）供分析使用，推导仅用于分析，不改变导出原文。
- 无名称群聊统一展示为「群聊·ID尾」（record_derive 的推导处理，conversation_id 保持原始 room:xxx），便于区分多个匿名群；
- 结论只覆盖当前权限、筛选条件和实际读取范围；时间一律按北京时间解释和展示，口径只来自返回的真实 `msgtime`，禁止假设月份或用记忆中的日期。
- 原始消息、分析产物和日志遵循 @references/privacy-and-retention.md，默认最少读取、最少留存、最少展示。
- 取数与渲染必须优雅降级：连接器未授权或 `check-env` 失败时按 @references/authorization-guide.md 引导授权并停止取数，不抛异常栈、不输出半成品或虚构数据；看板渲染失败回退为结构化文本结论。

## 执行流程

1. 入口 `python3 scripts/chat_archive.py`；常规查询直接执行 `common-query run`（内部自动完成环境/身份/能力检查并带缓存），无需手动前置步骤。首次使用、Key 变化或环境变化时读 @references/execution-runbook.md，可依次运行 `check-env`、`check-identity`、`capabilities` 核对。
2. 按用户目标选择策略与过滤维度（见 @references/fast-query-presets.md 的策略矩阵）；`common-query` 与批量客户端会自动把统一筛选转换为当前接口的真实参数。
3. 意图与要素确认后默认自动翻页至游标结束，不因服务端缺少总量再次询问；完整遍历时实时披露进度（已读/预计总量/已用时间），不让用户空白等待。
4. `mode=messages` 时，批量分析运行 `conversation_export.py --mode full`，读取 `manifest.json` 和 `conversation-packets.jsonl`；模板化复盘用 `template_runner.py prepare`，开放式分析用 `analysis_checkpoint.py`。**覆盖度硬校验**：`analysis_checkpoint.py finalize` 默认拒绝未完成的单元（`--allow-partial` 才放行），并强制落盘 `analysis-coverage.json`（completed/total/coverage_pct/coverage_ok）。结论与看板必须引用该覆盖度：`coverage_ok=false` 时不得使用“全部、整体、没有风险”等全称表述，必须显式标注「已分析 X/Y 单元」。全部单元完成后才汇总。
5. `mode=metadata` 时用 `conversation-workload` 读取 `records.jsonl`，按员工输出确定性活跃度；其他内置模板需要正文，不把元数据包装成语义分析。
6. `data_mode=conversation_ids` 只列举、去重和统计；`empty` 只表示本次真实条件下未命中；失败不能改写为空结果。
7. 用户明确要求快速预览，或已按协商缩小范围时才用 `--mode quick`，并说明拉取、准备和实际分析覆盖。
8. 写入企微智能表格、文档、待办或日程前必须读取 @references/wecom-capability-install-routing.md；除非用户明确接受手工导入，否则不得用生成 xlsx 代替自动同步。
9. 形态判定为看板时，**先按 @references/dashboard-blueprint.md 完成内容蓝图**（业务目标 → 必答业务问题 → 证据维度 → 内容模块），再按蓝图反推取数需求并取数；取数只取蓝图需要的维度，默认限定最近 90 天（除非业务问题需要更长周期）。**禁止先枚举图表组件再找内容**。蓝图确定后**直接按规划输出 HTML**：表达形式、配色、布局由当次内容决定，不受组件或主题约束；所有数字必须来自真实导出与确定性统计（可用 `scripts/aggregate.py` 产出的 stats 作数字来源，也可直接引用导出明细的原始字段），原文引用必须真实；数字口径不自洽或无法核验时，回退为结构化文本结论。`references/dashboard-style.md` 与 `dashboard-example*.json/html` 仅供了解一种可选排版，**不得复制其结构**。
10. **任何任务完成后都要做「下一步动作检查」——查询与分析一视同仁，不看意图**：
    a) **动作推荐**（按 @references/analysis-ideas.md「动作推荐」与 @references/action-capability.md，从本次真实结果里判断是否有可行动信号——意向/预算/风险/待办/承诺，须有原文证据）：
    - **有信号** → 推荐最贴合的 **1~2 个**可选动作（批量同质信号可批量执行）；推荐前核实动作可用性，打标签必须先 `search-tags` 查标签库（同名分散多组时列候选请用户确认）；推荐后**等客户确认再执行**，不默认直接做。
    - **无信号** → 说明"暂无合适动作"即可，不硬凑；硬推无信号对象属于骚扰，同样错误。
    - **有信号却没推荐 = 遗漏**，和无信号硬推一样都是执行错误。
    b) **产物沉淀推荐**（同样可选、不硬凑、等确认）：本次产出了**明细/清单/表格** → 推荐同步到企业微信智能表格（便于后续筛选留档）；本次产出了**文字分析结论/报告** → 推荐同步到企业微信文档。写入前仍须读 @references/wecom-capability-install-routing.md。

## 按需读取 Reference

- 名称零命中、多命中或范围判断：@references/service-contract.md
- Key 变化、专区接口或可分析能力：@references/capability-routing.md
- 原文、ID、空结果、失败或审计覆盖：@references/result-and-coverage.md
- 数量、最近记录、完整导出和缓存复用：@references/fast-query-presets.md
- 模板统计、模板创建或重复复盘：@references/executable-analysis-templates.md
- 长期、实时或自动化落地：@references/weisheng-product-ai.md
- 看板内容规划（业务目标→内容→输出，看板必读）：@references/dashboard-blueprint.md
- 场景指标与表达对齐（高频场景的指标口径、图表表达建议、明细规范，看板必读；先命中场景再参考，非固定模板）：@references/scene-metrics-guide.md
- 看板数据契约与渲染器（**可选参考**：组件清单不强制，输出形式由内容决定）：@references/dashboard-data-schema.md
- 洞察与行动建议的组织方式：@references/insight-and-action-playbook.md

- 分析思路库（开放式分析先按业务目标检索分析思路，不是场景清单）：@references/analysis-ideas.md
- 动作可用性说明（推荐执行动作前核实可用性、前置条件与使用方式）：@references/action-capability.md

只读取最匹配的一份分析说明；综合请求优先选择覆盖面最接近的一份，不机械叠加：

- 经营概览与跨客户共性：references/portfolio-insights.md
- 按客户、群或员工复盘：references/structured-conversation-review.md
- 单客户、单聊或群聊总结：references/summary.md
- 需求、产品兴趣、异议、销售阶段或客户画像：references/customer-business-analysis.md
- 项目、成交、投诉、流失风险、承诺或待办：references/risk-and-actions.md
- 响应与问题解决质量：references/service-quality.md

形态判定为看板时，强加载 `dashboard-blueprint.md`（内容规划，先行）+ `scene-metrics-guide.md`（场景指标与表达对齐，命中高频场景时参考对应口径与明细规范）；`dashboard-data-schema.md` 仅作可选参考（组件清单不强制，输出形式由内容决定）。

示例与样式参考文件（dashboard-style、dashboard-example）**不随技能分发**；看板输出一律以内容蓝图为准，按当次内容组织，不参考任何示例结构。

## 输出要求

- 开头直接回答业务问题；查询类只给结果，不套看板，也不附带未要求的分析。
- **任务完成后的下一步动作推荐（查询与分析都适用，不区分意图）**：任务执行完成、结果输出后，按 @references/analysis-ideas.md「动作推荐」挑**最贴合结果的下一步动作**（按实际数量，通常 1~2 个；**没有合适的就不推荐，不为了做而做**）。推荐目的是帮助客户更快使用。**推荐不局限于已核实动作清单**：只要是合理、可执行、对客户有实际价值的下一步引导都可以推荐——沉淀为文档/表格/周报、安排回访或提醒、推送内部群、同步企业微信智能表格/文档（见 @references/action-capability.md 第 8 节）、创建跟进任务、给客户/群打标签等；@references/action-capability.md 是已核实可靠的业务动作选项，推荐清单内动作时按其核实可用性与前置条件（需授权/开通/预配置的如实说明）。**批量场景可推荐批量动作**（多个客户/群命中同一结论 → 推荐逐个给客户打上对应标签或批量创建任务，说明批量范围与对象数量）。每个动作说明对象与理由、询问客户是否执行。
- 区分原文事实和分析推断，推断说明依据与置信度。
- 每项关键结论提供最短必要原文、对象、北京时间和会话定位；客户判断必须包含客户原话，员工服务或承诺判断包含对应员工原话。
- 风险、机会和待办必须有对象、事件、状态和证据；责任人或期限未约定时明确写“未约定”。
- 同一事项跨消息合并并保留状态变化；消息数、事件数、客户数分别统计；非文本内容没有可靠描述或转写时不猜测。
- 回显时间、会话类型、对象范围、已读取和已分析覆盖；失败或部分完成时说明可执行的下一步。
- 输出形态只在「先判意图与形态」判定一次；判定为看板才输出 HTML，其余给结构化文本结论。
- **任务完成后做下一步动作检查**：有可行动信号（意向/风险/待办/承诺，须原文证据）就推荐 1~2 个最贴合的可选动作（先核实可用性、打标签先查标签库、等客户确认再执行、批量场景可批量）；产出了明细/清单/表格就推荐同步到企业微信智能表格，产出了文字分析结论/报告就推荐同步到企业微信文档（同样可选、等确认）；没有合适的就明说不推荐，不硬凑。有信号漏推与无信号硬推都是错误。
- 结论与动作前置、边界集中：先给结论与可执行的下一步，口径与边界说明集中放在末尾一处；每条洞察补齐「现象 → 推测 → 验证 → 动作」，行动建议不超过 5 条且排出先后，只落在本次真实得到的指标上，「核实口径」「需另行确认」归入边界段而不是行动建议。方法见 @references/insight-and-action-playbook.md。
- **完成分析后必须引导下一步动作，并推荐可执行动作（按实际推荐，不硬凑）**：分析类输出（复盘、风险排查、经营概览、看板、报告）结尾给出「下一步动作」引导段——每条动作写明**谁做、做什么、时限或验证指标**（责任人或期限未约定时写「未约定」）；同时按 @references/analysis-ideas.md「动作推荐」从**结论类型 × 分析维度**匹配表里挑**最合适的 1~2 个可执行动作**（按实际数量，没有合适的就不推荐）。**动作不局限于清单**：只要是合理、可执行的下一步引导都可以（沉淀文档/表格/周报、安排回访、推送内部群、同步企业微信载体、创建跟进任务、打标签等）；推荐具体业务动作时优先从 @references/action-capability.md 已核实清单选择并核实可用性与前置条件（需开通模块、需授权、需预配置的如实说明），说明作用对象与匹配理由，并**询问客户是否执行**，不默认直接做。**推荐打标签类动作时，必须先查企业标签库确认标签存在**（标签只能从已有标签中选择，不能新建；标签不存在则改推其他动作，同名标签分散多组时列出候选请客户确认），不得凭空推荐一个标签名。纯查询类输出（只要记录、明细、条数）不进入分析、不附分析动作，但同样按上方「任务完成后的下一步动作推荐」推荐落地动作。
- 结果简洁：只写结论、依据与下一步，不复述看板明细与上文已述内容。
- **向用户介绍技能能力时，分析部分要点出核心亮点模板场景**（投诉预警、意向/预算识别、流失预警与挽回、高频问答沉淀知识库、会话质检、晒单激励识别等，让用户知道"还能这么用"），不逐条全列 22 个模板；其余用"还有竞品识别、重点问题归类等"带过。
- 只有用户询问长期落地，或结果明确暴露可减少的重复人工步骤时，才在主结果后提供一项可选产品建议；普通查询、失败、空结果和单条原文不推荐产品。

覆盖口径、进度披露与缓存复用见 @references/result-and-coverage.md 与 @references/fast-query-presets.md。

高效用法：**常规查询直接执行，参数以本节为准，不读 `scripts/*.py` 源码核对**：
`python3 scripts/chat_archive.py common-query run --strategy recent --filter all-customer-chats --limit 10`
`recent` 无时间下限、取满即止，不必自算时间戳；要限定窗口加 `--within-days N`，确有精确区间才用 `--start-ms/--end-ms`；`count`/`export` 需明确时间范围。通用过滤（关键词、发送方类型、消息类型、动作、会话类型）与对象筛选的组装见 @references/fast-query-presets.md。**按自定义字段筛客户**（如「保险到期时间=本月」「客户意向房型=三居室」）：`--filter customer --resolve-field "字段名=值" --team-role TEAM`，自动完成字段定位→类型判定→值解析→服务端筛选→查消息，客户/联系人模块、单选/多选/级联/日期/文本/数字字段通用，见 fast-query-presets.md「按自定义字段筛选客户」节。**recent 与 export 的输出为接口原始字段**，可直接回显 `fromName/tolistName/msgtime/msgtype/content` 等；需要角色/客户归属等语义字段时用分析包（conversation-packets.jsonl）。**查看某条消息的前后文**：`python3 scripts/chat_archive.py message-context --msgid <消息ID>`（默认前后各 20 条；`--size` 自定义、`--direction before/after` 取单方向）。**通用组装**：任何业务问题翻译成「时间窗 + 会话类型 + 关键词/多关键词 + 发送方 + 对象」即可组装，示例见 @references/fast-query-presets.md——多关键词用 `--keywords "价格,退款"`，标签客户用 `--tag "白银"`（含标签名预览 `search-tags`）。统计与看板数字由 `aggregate.py` 确定性产出，LLM 只据其 `stats` 叙述、不现算百分比；拉取走 `common_query.py`（自带指纹缓存/TTL/隐私护栏）。脚本需有效微盛 APP KEY、存档权限与网络。
