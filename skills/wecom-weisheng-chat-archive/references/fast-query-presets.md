# 快速查询通用策略

查询统一由 `common-query run` 承担：**1 个策略（要什么结果）× N 个过滤维度（接口原生支持，无需取 ID）**。不要按具体场景记忆命令——记住策略矩阵，所有查询都是同一命令的组装。

## 一、策略：先决定要什么结果

| 策略 | 适用问题 | 行为 |
| --- | --- | --- |
| `count` | “这个范围有多少条记录/命中数” | 每段只请求 1 条读服务端 `total_hits`；需明确时间范围 |
| `recent` | “最近 N 条”“最近说了什么” | 从最新向前取满 N 条即止（N=1~200）；不设时间下限，可加 `--within-days` |
| `export` | 完整明细、去重会话数、复盘、风险/需求分析 | 完整分页去重并生成会话分析包；需明确时间范围 |

给条数或时间锚点即视为明确，直接执行不追问；`count`/`export` 缺时间范围时报错（由澄清纪律处理）。

## 二、过滤维度：接口原生支持，直接传参

接口 `search` 原生支持以下过滤字段，**都不需要先取对象 ID**，参数见 `common-query run` 同名选项：

| 过滤维度 | 参数 | 说明 |
| --- | --- | --- |
| 时间窗 | `--within-days N` 或 `--start-ms/--end-ms` | recent 可省略（默认向前取满）；count/export 必填 |
| 会话类型 | `--filter single-chats / group-chats / all-chats / all-customer-chats` | **对象维度**：客户单聊 / 客户群聊 / **全部聊天（单聊+群聊一次查，不限发言方）** / 客户会话（默认叠加发送方=客户，见下方语义映射） |
| 发送方类型 | `--from-type customer / staff / robot` | 客户、员工或机器人发送的消息；显式传入时覆盖过滤器默认发送方 |
| 内容关键词 | `--filter keyword --keyword <词>` | 服务端全文检索会话内容；**单次仅支持一个关键词** |
| 多关键词 | `--keywords "词1,词2"`（与 `--filter keyword` 组合） | 多个关键词时自动**分别检索后合并去重**（接口单次只支持一个关键词；count 为各词命中之和，词间可能有重叠，去重后实际数量 ≤ 该值） |
| 客户标签 | `--tag "标签名1,标签名2"`（与 `--filter all-customer-chats / customer 等组合） | 自动完成「标签名 → 标签ID → 筛出带这些标签的客户 → 查这些客户的聊天记录」（任一标签命中即可）；`--team-role MINE/TEAM` 控制筛客户范围，默认 MINE |
| 消息类型 | `--msgtype text,image,voice,link,...` | 逗号分隔，取值见接口文档消息类型章节 |
| 动作 | `--action send / recall` | 已发送 / 已撤回 |

**语义映射（关键）**：`conversationTypeList`（会话对象）与 `fromTypeList`（发送方）是两个正交维度。业务表达「客户的会话/客户聊天」= **客户发言的消息** = `all-customer-chats`（已默认叠加 `fromTypeList=[1]`）；「客户单聊/客户群聊」是**会话对象维度**（不限谁发言），可再用 `--from-type` 叠加。显式 `--from-type` 会覆盖过滤器的默认发送方口径。

以上维度可任意叠加（如“最近 30 天内客户发的、含‘新中式’的 text 消息”=`--strategy recent --filter keyword --keyword 新中式 --from-type customer --msgtype text --within-days 30`；或“客户会话中员工发言的 link 消息”=`--filter all-customer-chats --from-type staff --msgtype link`）。

## 二·五、团队视角与全量查询（先看身份，别解析部门）

**「我团队 / 团队视角 / 我们团队」的语义由当前身份决定**：先看 `check-identity` 的 `super_user` 与 `team_enum`，**不要默认去解析部门或员工**。

| 身份 | 「我团队」的正确查询方式 |
| --- | --- |
| 团队视角（`team_enum=TEAM`：超管或分管） | **默认查团队视角（TEAM 范围）数据，不解析部门**：直接用会话类型维度查全部存档会话（`--filter single-chats`、`--filter group-chats` 分别取，或按需求取其一）。超管覆盖全企业，分管覆盖其管理范围——都是 TEAM 视角数据。**禁止**先 `search-staff` / 解析部门，除非用户明确点名「查某部门」。 |
| 个人范围（`team_enum=MINE` 或明确「我」） | `--filter staff` 不带 `--ids-json` = 当前操作者参与的会话（我的视角）；`--actor me --from-type staff` = 我发送的。 |

**要点（容易踩的坑）**：
- **「我团队 / 团队 / 分管范围」默认都指团队视角（TEAM）数据**，不解析部门；只有用户明确说「查 XX 部门」时才用 `--resolve-dept`。分管同样适用——分管范围是 TEAM 数据的一部分，不是部门解析出来的。
- `--filter staff` 不带 `--ids-json` **永远是「当前操作者个人视角」，不是团队视角**；团队视角 = 不限定员工（会话类型维度全量）。
- `--team-role MINE/TEAM` **只影响客户筛选**（`--tag` / `--resolve-customers`），**不影响员工/会话范围**，不要拿它当团队聊天入口。
- 查询前先 `check-identity`（或读身份缓存）确认 `team_enum`：TEAM → 团队视角直查；MINE → 我的视角；用户点名部门 → `--resolve-dept`。

```bash
# 「我团队昨天/最近一周的聊天记录」（团队视角 = 全量）：时间窗 + `all-chats` 一次查全部（单聊+群聊）
python3 scripts/chat_archive.py common-query run --strategy recent --filter all-chats --start-ms <昨天0点毫秒> --end-ms <昨天23:59:59毫秒> --limit 200
python3 scripts/chat_archive.py common-query run --strategy recent --filter all-chats --within-days 7 --limit 200
```

## 三、对象筛选：只有这 3 类必须先用 ID

只有按**具体客户、具体群、具体员工**筛选时才需要对象 ID（接口不按名称过滤对象）：

| 目标对象 | 先取 ID 的命令 | 再查消息 |
| --- | --- | --- |
| 指定客户 | `search-customers --keyword <姓名>` | `--filter customer --ids-json '["<customerId>"]'` |
| 指定客户群 | `list-rooms` | `--filter rooms --ids-json '["<roomId>"]'` |
| 指定员工 | `search-staff --keyword <姓名>` | `--filter staff --ids-json '["<userId>"]'` |
| **我（当前操作者）** | 无需查询 | `--filter staff --actor me`（自动用当前操作者 user_id）；叠加 `--from-type staff` = **我发送的消息** |
| 打某标签的客户 | `search-tags --keyword <标签名>` | `--filter customer --tag <标签名> --team-role MINE/TEAM`（自动解析企业/内部/业务标签并按 includeTags 筛客户；业务标签也能命中） |
| 获客渠道的客户 | `conversation_client.get_field_params("accessCustomerChannel")` 拿渠道选项 ID | `search_contacts({"accessCustomerChannel": ["<渠道ID>"]}, role_type=1)`（CRM 联系人列表接口原生按获客渠道筛选；客户列表 pageQuery 的 fieldMap 不支持获客渠道，勿用 fieldMap 传 accessCustomerChannel） |
| **带某标签的客户（批量）** | 无需手动取 ID | `--tag <标签名>` 一步完成「标签名→标签ID→筛客户→查消息」；也可先 `search-tags --keyword <标签名>` 查看标签清单 |

**通用对象解析层（按任意字段筛对象，不只按名称/标签）**：所有“先筛对象、再查消息”的场景统一走 `--resolve-*`，参数直接透传对象接口的原生筛选字段，由脚本自动分页取 ID 再查消息（先 `resolve-objects` 可单独预览解析结果）：

| 对象 | 参数 | 原生筛选字段示例 | 产出 ID → 注入 |
| --- | --- | --- | --- |
| 客户 | `--resolve-customers '<JSON>'` | `keyWord` 姓名、`tagIds+labelType` 标签、`customerStage` 客户阶段、`addTimes` 添加时间、`lossTimes` 流失时间、`followStatus` 跟进状态、`noFollowTimes/followTimes` 跟进时间、`addWayList` 添加方式、`includeTags/excludeTags`、`fieldMap` 自定义字段、`addUserIds/addDeptIds` 负责人 | `externalUserid` → customerIds |
| 客户群 | `--resolve-rooms '<JSON>'` | `roomName` 群名、`ownerIdList` 群主、`userIdList` 群内员工、`roomTypeList` 群类型 | 自建 `chatId` → roomIdList |
| 员工 | `--resolve-staff '<JSON>'` | `searchValue` 姓名/拼音（必填）、`searchCode` 1精确/2模糊/3部门 | `userId` → staffList |
| 部门 | `--resolve-dept '<JSON数组>'` | 部门ID列表（最多50个）→ 部门内全量员工 | `userId` → staffList |
| 群内客户 | `--resolve-group-members '<JSON>'` | `chatId` 群ID（必填）、`keyword` 群成员昵称/客户名、`conditionEnum` ALL/RECENT_IN/RECENT_OUT/NOT_FRIEND/CREDIT_HIGH | `externalUserid` → customerIds |

规则：`--resolve-*` 与 `--tag`/`--ids-json` 互斥；同时只能用一个对象类型；解析结果为空时报错并提示先用 `resolve-objects` 查看。`--tag` 是 `--resolve-customers` 的标签快捷方式。字段取值以对应官方接口文档为准（`capabilities` 输出可查）。

- 个人范围即“我的视角”：`--filter staff --actor me` 一步到位，自动使用身份缓存的当前操作者 `user_id`，无需查询、无需取 ID。
  - `--filter staff --actor me`（不带 `--from-type`）＝ 我参与的会话（staffList 筛选）；
  - `--filter staff --from-type staff --actor me` ＝ **我发送的**（精确到当前操作者本人发送；recent 在客户端按原始 `from` 字段过滤并翻页补齐，export 导出后筛出 `records-mine.jsonl`；接口不支持按具体发送人精确计数，count 会明确报错引导改用 recent/export）。
  - 不带 `--actor me` 时，叠加 `--from-type staff` 只取“员工发送”，仍可能含同会话其他员工（微鸣/晓风等）发言——这正是 `--actor me` 存在的意义。
- 禁止臆造 ID；名称零命中/多命中按澄清纪律一次问清，不得删条件改查全量。
- “全部、历史、完整、每条”是覆盖要求，不等于最近 7 天，需明确时间范围。

## 三·五、按自定义字段筛选客户（通用，不是点对点）

客户/联系人都可以配自定义字段（单选、多选、级联、日期、文本、数字等）。**任何「某自定义字段=某值」的查询都走同一条链路，不需要逐个字段记命令**：

```
字段定位（getShowSetting 按模块列出字段，匹配中文字段名或 fieldKey）
  → 类型判定（按官方 fieldMap 传值规则）
  → 值解析（日期类自动解析「本月/上周/最近30天/2026-09-01~09-30」；选项类自动取选项 id；文本直传）
  → 服务端筛选（客户模块走客户列表 fieldMap / 联系人模块走联系人列表 fieldMap）
  → 得到客户 ID → 查消息
```

| 请求 | 命令 |
| --- | --- |
| 保险到期时间在本月的客户 | `--filter customer --resolve-field "保险到期时间=本月" --team-role TEAM` |
| 租房合约时间在上月到期的客户 | `--filter customer --resolve-field "租房合约时间=上月" --team-role TEAM` |
| 客户意向房型为"三居室"的客户（选项类，自动解析选项ID） | `--filter customer --resolve-field "客户意向房型=三居室" --team-role TEAM` |
| 多个自定义字段叠加（AND） | `--resolve-field "长龙会员等级=金卡&&剩余消费积分=1000~5000"` |
| 直接传字段标识（跳过名称匹配） | `--resolve-field "mf_customer_101=本月"` |
| 限定字段所在模块（默认 auto 自动找客户→联系人→企业） | `--resolve-field-module customer` |

配套查看命令：`get-module-fields <customer|contact|company>`（列模块字段及类型）、`get-field-params <fieldKey>`（列选项，含级联子项）。日期值支持：本月/上月/本周/上周/今天/昨天/最近N天/未来N个月/具体日期或区间。

## 四、命令模板（组装，不是背场景）

**通用组装法**：任何业务问题都翻译成「时间窗 + 会话类型 + 内容关键词/多关键词 + 发送方 + 对象」，按需取维度，其余省略。业务时间表达（如"5月份""本月""上周"）由模型换算为 `--start-ms/--end-ms` 或 `--within-days` 传入，不臆造。

```bash
# 最近 10 条客户会话
python3 scripts/chat_archive.py common-query run --strategy recent --filter all-customer-chats --limit 10
# 最近 7 天客户发的、含"报价"的消息
python3 scripts/chat_archive.py common-query run --strategy recent --filter keyword --keyword 报价 --from-type customer --within-days 7 --limit 20
# 本季度客户聊天记录总数
python3 scripts/chat_archive.py common-query run --strategy count --filter all-customer-chats --within-days 90
# 指定客户最近 30 天全部记录
python3 scripts/chat_archive.py common-query run --strategy export --filter customer --ids-json '["<customerId>"]' --within-days 30
# 全部撤回消息
python3 scripts/chat_archive.py common-query run --strategy recent --filter all-customer-chats --action recall --limit 20
# 我参与的会话（最近 50 条）
python3 scripts/chat_archive.py common-query run --strategy recent --filter staff --actor me --limit 50
# 我发送的（精确：当前操作者本人发送，最近 20 条）
python3 scripts/chat_archive.py common-query run --strategy recent --filter staff --from-type staff --actor me --limit 20
# 客户会话（客户发言）最近 20 条
python3 scripts/chat_archive.py common-query run --strategy recent --filter all-customer-chats --limit 20
# 查看某条消息的前后文（默认前后各 20 条）
python3 scripts/chat_archive.py message-context --msgid "<消息ID>"
# 只取某条消息更早的 10 条
python3 scripts/chat_archive.py message-context --msgid "<消息ID>" --direction before --size 10

# —— 通用组装示例（业务表达 → 命令）——
# 「查询 5 月份乒乒乓乓这个客户的聊天记录」→ 客户名先解析 ID，时间窗=5月1日~5月31日
python3 scripts/chat_archive.py search-customers --biz-params '{"currentIndex":1,"pageSize":10,"tabEnum":"ALL","teamEnum":"MINE","keyWord":"乒乒乓乓"}'
python3 scripts/chat_archive.py common-query run --strategy export --filter customer --ids-json '["<customerId>"]' --start-ms <5月1日毫秒> --end-ms <5月31日毫秒>
# 「查询有白银标签的客户的聊天记录」→ 标签名一步直达（自动标签ID+筛客户+查消息）
python3 scripts/chat_archive.py common-query run --strategy recent --filter all-customer-chats --tag "白银" --within-days 90 --limit 50
# 查看有哪些标签（可选，先确认标签名）
python3 scripts/chat_archive.py search-tags --keyword 白银
# 敏感词合规抽查：30 天内含「价格」「退款」「竞品」任一关键词的全部消息
python3 scripts/chat_archive.py common-query run --strategy recent --filter keyword --keywords "价格,退款,竞品" --within-days 30 --limit 100

# —— 通用对象解析示例 ——
# 「查询5月份乒乒乓乓这个客户的聊天记录」→ 客户名解析 ID + 时间窗
python3 scripts/chat_archive.py resolve-objects --kind customers --params '{"keyWord":"乒乒乓乓"}'
python3 scripts/chat_archive.py common-query run --strategy export --filter customer --resolve-customers '{"keyWord":"乒乒乓乓"}' --start-ms <5月1日毫秒> --end-ms <5月31日毫秒>
# 「查询有白银标签的客户的聊天记录」→ 标签名一步直达（内部走 resolve-customers）
python3 scripts/chat_archive.py common-query run --strategy recent --filter customer --tag "白银" --within-days 90 --limit 50
# 「查询客户阶段=1（线索）的客户最近消息」
python3 scripts/chat_archive.py common-query run --strategy recent --filter customer --resolve-customers '{"customerStage":1}' --within-days 30 --limit 50
# 「查询最近 7 天新添加的客户聊天」
python3 scripts/chat_archive.py common-query run --strategy recent --filter customer --resolve-customers '{"addTimes":["<start>","<end>"]}' --within-days 7 --limit 50
# 「查询 224 部门员工的聊天记录」
python3 scripts/chat_archive.py common-query run --strategy recent --filter staff --resolve-dept '["224"]' --within-days 30 --limit 50
# 「查询营销群内客户的聊天记录」
python3 scripts/chat_archive.py resolve-objects --kind rooms --params '{"roomName":"营销"}'
python3 scripts/chat_archive.py common-query run --strategy recent --filter customer --resolve-group-members '{"chatId":"<群ID>"}' --within-days 30 --limit 50
```

`common-query list` 可随时查看全部策略与过滤维度；具体取值以接口文档为准（`capabilities` 输出）。

## 五、缓存与性能

- 首次查询自动完成环境检查、身份、能力发现（token 缓存 2 小时、API 目录与官方文档缓存 24 小时），**无需手动前置步骤**；命中缓存时零网络往返。
- 缓存键含环境、APP KEY 作用域、身份、策略、过滤、时间、条数等；近 48 小时数据缓存 1 小时、更早历史缓存 7 天，`--refresh` 强制新建版本。
- 相同条件并发查询经锁串行化；每次成功后自动清理过期缓存。
- 完整导出结果保留 `conversation-index.sqlite3` 供核验与安全复用；导出目录默认在用户状态目录，不写入项目目录。
