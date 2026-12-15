# 会话查询接口契约

本契约依据微盛 Claw 官方接口目录及对应接口文档整理。全局会话检索必须先从当前 APP KEY 的接口目录动态选择；接口与文档按凭证作用域缓存，不能把一枚 Key 的路径复用于另一枚 Key。

## 已知只读接口

会话查询链路由 **1 个主查询 + 1 个详情 + 3 个对象解析** 组成，全部已封装：

| 业务入口 | CLI action | 实际业务接口 | 关键规则 |
| --- | --- | --- | --- |
| 全局检索消息（主查询） | `search` / `common-query` | `/retrieval/private/pc/chat/search/cursor` | `pageSize` 1~200；按 `seq` 从新到旧；用 `next_cursor` 续页；单次时间不超过 90 天 |
| 消息定位/前后文（详情） | `locate` / `message-context` | `/retrieval/private/pc/chat/message/locate` | 群聊传 `roomid`；单聊传 `from+tolist`；`message-context` 按 msgid 自动反查会话关系并前后各取 20 条 |
| 会话存档可见群（对象解析） | `list-rooms` | `/cvs/private/pc/imschat/list` | 群名模糊搜索；用末条 `chatId` 续页；这里的自建群 ID 才能传给消息检索 `roomIdList` 与定位 `roomid`（CRM 侧三方群 ID 不通用） |
| 搜索员工或部门（对象解析） | `search-staff` | `/bff/user/private/pc/addressBook/v2/searchDeptOrUserByAuth` | `statusMode=2`、`isShowUser=true`；员工取 `userId`，部门取 `deptId` |
| 搜索客户（对象解析） | `search-customers` | `/bff/bizCustomer/private/h5/customer/pageQuery` | `tabEnum=ALL`；按权限使用 `MINE/TEAM`；客户取 `externalUserid`；每页最多 500 |
| 搜索客户标签（对象解析） | `search-tags` | `/bff/customer/private/h5/tag/getList` | `keyValue` 模糊搜标签名；`usage=SEARCH`、`isFilterAuto=false`、`isFilterBusinessTag=false`、`businessTagRange=4`；标签取 `tagId`；按标签筛客户时配合 customers 接口的 `tagIds+labelType`（1 任意/2 全部/3 无标签） |
| 部门内全量员工（对象解析） | `resolve-objects --kind dept-users` | `/openapi/department/user/ids` | `deptIds` 部门ID列表（最多50个）；响应为员工ID数组；产出 `staffList` |
| 群内客户成员（对象解析） | `resolve-objects --kind group-members` | `/bff/customer/private/h5/chat/queryCustomerMembers` | `chatId` 会话存档自建群ID；`keyword` 成员昵称/客户名；`conditionEnum` ALL/RECENT_IN/RECENT_OUT/NOT_FRIEND/CREDIT_HIGH；客户取 `externalUserid`，产出 `customerIds` |
| 客户群标签列表（辅助） | `list-chat-tags` | `/bff/customer/private/h5/chatTag/pageList` | `keyWord` 模糊搜群标签名；用于 CRM 客户群列表（chat/pageQuery）的标签筛选，注意 CRM 群ID与检索用自建 chatId 不同 |

依赖链：`common-query`/`search`（查消息）← `list-rooms`（群名→自建群ID，传给 `roomIdList`/`roomid`）、`search-customers`（客户名→`externalUserid`）、`search-staff`（员工名→`userId`）、`resolve-objects`（客户/群/员工/部门/群成员按任意原生字段解析 ID）；**按标签筛客户**：`search-tags`（标签名→`tagId`）→ `customers.tagIds`（→`externalUserid` 列表）→ `search.customerIds`；**按部门筛员工**：`deptIds` → `dept-users`（→`userId` 列表）→ `search.staffList`；**按群筛客户**：群成员接口（→`externalUserid`）→ `search.customerIds`。命中单条消息后如需上下文用 `message-context --msgid`（详情）。

高频组合入口 `latest-customer-chat` 串联“当前身份缓存 → 客户搜索与当前员工关系消歧 → 90 天窗口内最新单聊”，常见命中只调用客户搜索和消息检索各 1 次。最近 90 天无消息时才按连续 90 天窗口向前查找，默认最多回溯 730 天。

`common-query` 将常见查询分为 `count`、`recent` 和 `export`。`count` 中的 `total_hits` 只代表接口命中记录数；`recent` 最多读取指定的 1~200 条；准确去重会话数和内容分析使用 `export`。缓存同时绑定接口环境、APP KEY 不可逆作用域和当前用户身份，相同条件且仍在有效期时才复用。

这些会话接口通过只读代理同步返回。实际服务名、路径、参数和文档以当前 Key 的接口目录为准。

## 主检索参数

- `content`：全文关键词。
- `startTime/endTime`：北京时间语义换算后的毫秒时间戳。服务端在缺省时会使用最近 7 天，但这只是接口行为，不是用户查询的业务默认值；除“最新一条”等时间语义唯一的专用入口外，时间未明确时按 SKILL.md「澄清纪律」先问，不能省略参数后静默接受 7 天范围。
- `conversationTypeList`：`1` 内部联系人、`2` 外部联系人、`3` 群聊。本 Skill 的客户单聊使用 `2`，客户群聊使用 `3`；不查询员工内部聊天。
- `fromTypeList`：`0` 全部、`1` 客户、`2` 员工、`3` 机器人。
- `staffList/deptIdList/customerIds/roomIdList`：必须来自上表对应选择器，不猜测 ID，不混用 CRM 客户群的三方 `chatId`。
- `msgtypeList`：文本、图片、语音、视频、文件、链接、小程序等官方枚举。
- `cursor/pageSize`：首页不传 `cursor`；后续原样回传 `next_cursor`；首页的 `total_hits` 是当前条件总命中数。

## 响应与租户模式

- 外层只有 `success=true` 才表示调用成功；业务数据位于 `data.response`。
- 密钥模式通常返回消息原文记录，包括 `msgid/seq/msgtime/from/tolist/roomid/msgtype/content` 等字段。
- 专区模式的当前接口返回 `chatList` 元数据，包括 `msgId/sendTime/msgType/sender/receiver/relationId/chatType`，执行器标记 `data_mode=metadata`，只做确定性统计，不进入正文语义分析。
- 其他接口若只提供会话 ID，则标记 `data_mode=conversation_ids`，只列举、去重和统计。
- `from/tolist` 是会话存档自建 ID，只用于消息定位；跨业务接口的员工取 `fromInfo.userId`，客户取 `fromInfo.sassCustomerId` 或对应接收方字段。
- **导出口径（格式版本 3）**：`records.jsonl` 每条直接保存接口原始字段（`msgid/seq/msgtime/from/tolist/roomid/msgtype/content/fromName/tolistName/is_grp/is_from_ext/fromInfo/tolistInfo/sentiment` 等），不做加工重命名。`conversation-packets.jsonl`（分析包）由 `scripts/record_derive.py` 从原始字段推导语义视图（`role/staff_id/staff_name/customer_id/customer_name/recipient_identities`），并提供 `participants`、当前时间范围内客户与员工参与者数量及 `group_scope_status`。按客户或员工聚合必须优先使用稳定 ID，不用显示名称合并同名对象。
- 角色判定依据接口原始字段：发送方 `is_rb`→机器人、`is_from_ext` 或 `fromInfo.sassCustomerId/externalUserid`→客户、否则员工；单聊接收人按会话方向修正（发送方是员工则接收人必为客户），不因客户未绑定 `sassCustomerId` 误判为员工。
- `group_scope_status=confirmed_customer_activity` 只表示当前时间范围内确认存在客户发言；`unconfirmed_no_customer_activity_in_range` 表示当前范围无法仅凭消息确认群性质，不能据此断言为内部群或静默排除。

## 延迟预算与调用策略

- 无名称筛选：不调用员工、客户或群选择器。
- 有一个名称筛选：通常增加 1 次选择器调用；群列表或客户列表只有在结果超过一页且任务需要全部匹配项时才继续翻页。
- 小范围定向查询：主检索首页 1 次，按用户问题决定是否继续游标。
- 用户明确要求快速预览：先用 `pageSize=1` 预检总量；总量不超过 1,000 条时仍完整取数，超过时默认拆为 8 个时间层、每层最多 200 条。该模式只代表实际覆盖样本，不能用于默认的经营看板、风险或产品兴趣分析。
- 完整分析：密钥模式可按时间层并行遍历；专区在短时间范围内优先单层游标翻页，空首屏立即结束。资源协商边界见 SKILL.md「不重问」段：数量本身不重问，只有需要扩大授权范围、触及配置上限或预计规模异常时才协商缩小范围或抽样。
- 查看某条消息前后文：两个方向并行调用，墙钟时间接近一次接口请求。

批量查询必须使用 `scripts/conversation_export.py` 的单进程会话客户端，不得为每页重复启动 `chat_archive.py` 子进程。

## 官方文档

- `https://open.wshoto.com/doc/pages/claw/conversation/retrieval-chat-search-cursor.md`
- `https://open.wshoto.com/doc/pages/claw/conversation/zone-retrieval-chat-search.md`
- `https://open.wshoto.com/doc/pages/claw/conversation/retrieval-chat-message-locate.md`
- `https://open.wshoto.com/doc/pages/claw/conversation/cvs-imschat-authorized-list.md`
- `https://open.wshoto.com/doc/pages/claw/user/open-user-address-book-search-dept-or-user.md`
- `https://open.wshoto.com/doc/pages/claw/customer/biz-customer-page-query.md`
