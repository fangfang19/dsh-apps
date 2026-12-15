# 独立执行手册

本 Skill 自带会话存档查询执行器，不依赖安装 `wecom-weisheng-scrm`。所有命令从本 Skill 根目录执行：

```bash
SCRM_NON_INTERACTIVE=1 python3 scripts/chat_archive.py <action> [options]
```

在 Windows 上使用 `python`。常规查询直接用 `common-query run`（内部自动完成环境/身份/能力检查，token 缓存 2 小时、接口目录与文档缓存 24 小时）；时间范围明确后如需手动核对可运行 `check-env`，并以其 `python_command` 返回值作为本轮后续命令。

检查或清理本 Skill 的缓存时使用以下命令。默认只清理 7 天前的接口缓存、查询缓存和下载缓存，保留 `config.json` 与日志；先预览再执行更稳妥：

```bash
python3 scripts/chat_archive.py purge-cache --dry-run
python3 scripts/chat_archive.py purge-cache --older-than-days 7
```

需要清理全部缓存时显式增加 `--all`；只有用户同时要求清理日志时才增加 `--include-logs`。命令会跳过活动查询锁、符号链接和无法安全识别的目标。

取数前的时间与对象是否明确，按 SKILL.md「澄清纪律」判定：时间语义唯一确定（如“最新一条、最近一次”）或用户已给时间时直接执行；未给时间或无法确定为单一区间时，读取会话前先问。“全部、所有、完整、历史、每条、不能漏”不能触发最近 7 天默认值，也不能自动扩展为全部历史。可以先执行不读取聊天内容的员工、客户或群名称解析，并把名称消歧和时间范围一次问清；时间确认前不得调用消息查询或导出。

## 能力优先的查询路径

1. 时间范围已经明确后直接执行 `common-query run`（策略与过滤组装见 [快速查询通用策略](fast-query-presets.md)）；首次使用本 Skill、APP KEY 变化或环境变化时才依次执行 `check-env`、`check-identity`、`capabilities` 手动核对。能力报告从当前 Key 的真实接口目录和官方文档生成；缓存有效时复用，不为形式完整重复联网。
2. 仅按具体对象筛选时使用指定入口：员工/部门用 `search-staff`，客户用 `search-customers`，会话存档客户群用 `list-rooms`；**会话类型、关键词、发送方类型、消息类型、动作等原生过滤不需要对象选择器**。名称解析不读取聊天内容，可以在时间确认前执行。参数与 ID 映射见 [会话查询接口契约](query-contract.md)。
3. 普通会话查询执行 `search --biz-params '<JSON>'` 或 `common-query`。批量客户端按能力报告选择实际接口并转换参数；不得跳过能力发现直接绑定密钥模式路径。
4. 先检查顶层 `success`；失败时停止业务判断，成功后读取 `data.response`。

`capabilities` 已封装接口目录与文档读取。出现路径错误时刷新一次能力；同一原因仍失败则停止，不串行尝试多个指定入口。

禁止使用被安装环境中的其他 SCRM Skill 路径、脚本或缓存。需要 Python 批量处理返回结果时，导入本 Skill 的 `scripts/scrm_sdk.py`。

## 授权

- APP KEY 已配置：直接继续。
- 普通 CLI 或 IDE 未配置：引导用户从“企业微信 → 工作台 → 企微管家 → 我的 → 我的 APP KEY”获取，然后通过标准输入执行 `set-app-key --stdin`。不要把完整 KEY 写入命令参数、回答或日志；位置参数仅用于兼容旧用法。
- 企微机器人场景能取得 `sender_id` 时：可按 `get-bot-id` → `setup-context` 自动初始化；失败后再引导手动配置。
- APP KEY、access token、身份缓存和日志保存在用户状态目录（默认 `~/.codex/state/wecom-weisheng-chat-archive`，可用 `SCRM_STATE_DIR` 覆盖），不写入可分发的 Skill 目录、分析报告或输出内容。状态目录权限应为 `0700`，凭证及会话数据文件权限应为 `0600`。
- 原始消息缓存、分析产物、日志脱敏和任务结束后的处置遵循 [隐私与数据生命周期](privacy-and-retention.md)。

## 身份权限

- 超管或分管默认按团队范围查询。
- 普通员工只能查询自己的权限范围，不能指定其他员工，也不能调用组织架构搜索获取他人信息。
- 对用户使用“团队数据”或“个人数据”等业务语言，不输出内部权限枚举。
- 团队/部门范围需要真实员工或部门选择器时，必须先用 `search-staff` 解析出 `userId` / `deptId`；解析结果缺失时向用户澄清，**禁止臆造拼音或占位 ID**（例如把记忆中的姓名转写为 `yunlan` 这类 id）。个人范围的 `staffList` 使用身份缓存中的当前操作者 `user_id`，不替换、不编造。

## 官方文档门禁

- 参数、枚举、时间跨度、分页和前置数据来源以有效期内缓存的官方文档为准；缓存缺失或过期时自动刷新。
- `call-api` 只允许绑定已读取且缓存有效的会话存档 `doc_url`。
- 文档读取失败时停止，不用网页搜索、旧参数认知或其他接口代替。
- 不要求用户判断密钥模式或专区模式。客户端根据当前 Key 的接口目录和官方文档自动选择接口，并按实际字段输出 `messages`、`metadata`、`conversation_ids` 或 `unavailable`。

## 错误与空结果

- `success=false`、鉴权失败、参数校验失败、网络错误、缺少响应结构都属于查询失败，不等于没有数据。
- 前置对象选择器零命中属于“对象未找到”，不得删除筛选条件后改查全量。
- 只有查询明确成功、对象已解析且所需范围检查完成后，才可说明没有命中消息。
- 读操作可在修复文档缓存或可恢复网络问题后合理重试；同一原因连续失败时说明现状和下一步。

## 分页与大数据

- 查询特定内容可在命中后停止，但必须标注已查看范围；未读完时不能做全称否定。
- 小范围定向查询可直接翻页完成。批量汇总与看板使用 `conversation_export.py` 将分页、去重和会话分组放在本地完成，禁止把每页完整 JSON 逐页塞进模型上下文。
- 首次查询使用接口允许的最大每页条数，并读取总量或继续游标。
- 用户已经明确时间、对象和分析或统计目标时，默认连续翻页到游标结束；接口不返回总量不是再次确认的理由。首屏用于选择串行/分片方式并展示进度。只有预计规模异常、触及明确资源上限、继续执行需要扩大用户授权范围，或用户要求快速结果时，才协商缩小范围或抽样。
- 使用：`python3 scripts/conversation_export.py --biz-params '<JSON>' --output-dir '<系统临时私有目录/本次任务>' --mode quick|full`。默认不要把原始聊天记录写入项目目录；确需跨轮次复用时，应选择项目外、权限受限且按租户和任务隔离的私有目录。批量查询必须传明确的 `startTime/endTime`，避免服务端滚动默认时间导致缓存范围变化。`full` 按时间分片并行取数，用 `segments/` 状态续查；`quick` 用 `progress.json` 续查。需要时可调整快速模式参数。
- 同一凭证和用户身份作用域、日期、范围、策略及筛选条件复查时，优先复用仍在有效期且文件完整的查询结果；分片未完成时续查。APP KEY、服务环境、用户身份、权限作用域或查询条件变化时使用新的输出目录；执行器不会保存或输出明文凭证。
- 风险、机会、需求、产品兴趣和服务质量均使用 `conversation_export.py --mode full`，对全部 `conversation-packets.jsonl` 分批语义分析；脚本不得先用关键词或正则筛掉会话。
- 模板统计、周期复盘或用户指定可执行模板时，读取 [可执行分析模板](executable-analysis-templates.md)，用 `template_runner.py prepare` 计算指标并自动初始化语义分析检查点，不再重复执行下面的手工初始化。
- 没有使用可执行模板的开放式分析，完整导出后按主分析维度初始化语义分析检查点：

```bash
python3 scripts/analysis_checkpoint.py init \
  --packets '<输出目录>/conversation-packets.jsonl' \
  --output-dir '<输出目录>' \
  --dimension group|customer|employee|conversation
```

开放式分析结果必须符合 [开放式分析结果契约](analysis-result-schema.md)。模板运行会自动使用模板结果模式，不需要手工设置 `--result-schema`。

  每批模型结果保存为包含 `unit_id` 的 JSON 对象数组或 JSONL，再用 `put-batch` 写入检查点。续跑前使用 `status` 获取未完成单元；全部完成后使用 `finalize` 合并为 `analysis-results.jsonl`。不得把未完成检查点包装成全量分析；只有用户明确要求部分交付时才可使用 `finalize --allow-partial`，并披露未完成单元数。
- 先读 `manifest.json` 的 `data_mode`：`messages` 才能分批读取 `conversation-packets.jsonl` 做语义分析；`metadata` 只读取 `metadata-summary.json` 做确定性统计；`conversation_ids` 只能读取 `records.jsonl` 中的 ID 和已有字段；`empty` 按空结果处理。
- 完整模式默认不设置消息条数上限，并按时间自动拆分；如运行环境明确需要资源上限，可显式设置 `--max-records`。执行器会先核验范围总量，超出上限时停止并要求缩短时间范围，不生成貌似完整的截断分析。不要因为批次多重新编写临时拉取程序。
- 快速扫描必须分别说明拉取记录数、观察到的会话数、进入分析的消息数和会话数；可获得总量时再给覆盖比例。不能把快速扫描结论外推为全部客户结论。

## 用户沟通

- 对用户先说正在查询什么、查询结果和下一步，不主动展示接口名、文档地址、参数、JSON 或代理调用细节。
- 回显北京时间范围、单聊或客户群聊范围、人员或对象范围和实际数据覆盖。
- 进度使用“已完成多少批/多少条”等业务语言，不使用缓存、进程、超时、断点续传等实现术语。
