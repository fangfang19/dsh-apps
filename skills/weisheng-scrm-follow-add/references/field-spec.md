# 添加客户跟进记录·字段规范

> 来源：Claw 接口文档（follow-customer-add.md）。顶层参数为平台通用定义；fieldMap 内的具体字段因租户而异，见 custom-fields.md。
> 服务名 `wshoto-crm-bff-service`，经 `/claw/proxy/forward` 代理转发。
> 实际参数以当次 `fetch-api-doc` 返回为准，本文是组装参照，不是替代。

## 一、顶层参数

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| externalUserId | String | ✅ | 客户企微外部联系人 ID |
| followContent | String | ✅ | 跟进内容正文（富文本；服务端按 followContent > content > reason 优先级只取一个，统一用本字段，content/reason 为接口预留不填） |
| contactType | String | ✅ | 跟进方式，**传中文名称**，不传数字枚举。可选值以当次字段配置为准（后台可增删选项，接口文档枚举可能滞后） |
| dealType | Integer | ✅ | 固定传 `1`（主动跟进） |
| locationName | String | — | 拜访位置名称，仅 contactType=拜访 时有意义 |
| lat / lng | String | — | 拜访位置纬度/经度，同上 |
| attachment | List\<Object\> | — | 附件，最多 9 个，需先上传 COS 拿 URL |
| encodeFollowContent | String | — | 富文本编码形式，与 followContent 二选一，纯文本场景不用 |
| fieldMap | Map | — | 自定义字段键值对，key 为 fieldKey |

租户 ID 与员工 ID 由服务端从登录令牌自动注入，不传。

## 二、fieldMap 组装规则

1. key 必须来自「获取模块自定义字段展示配置」（moduleKey=follow）当次返回的字段 fieldKey，不得凭记忆拼。
2. 有顶层参数对应的字段（跟进内容、跟进方式、附件、添加位置）走顶层参数，不重复塞进 fieldMap。
3. 只填有值的字段；值未收集到的字段直接省略，不传空字符串/null。
4. 选项类字段（单选 / 多选 / 级联 / 标签）的 value 统一为「选项对象数组的 JSON 字符串」：`[{"id":"选项ID","name":"选项名"}]`，多选放多个对象，级联按父→子放逐级节点。必须是字符串，不能直接传数组。组装细则见 custom-fields.md。

## 三、attachment 子结构

| 参数 | 类型 | 说明 |
|---|---|---|
| name | String | 文件名 |
| type | String | `web` 网页 / `file` 文件 / `video` 视频 / `image` 图片 |
| cosUrl | String | COS 上传后的文件 URL |
| fileExtension | String | 后缀：pdf / xls / xlsx / doc / docx / ppt / pptx 等 |
| webUrl / shortLink | String | 网页链接 / 短链接 |
| size | String | 文件大小 |
| abstractInfo | String | 内容摘要 |
| imageBase / imageBaseUrl | String | 图片 Base64 / 图片 URL |
| isMaterial | String | 是否素材：1 是 / 0 否 |
| materialId | String | 关联素材 ID |
| associatedId | Long | 关联业务 ID |

## 四、请求示例

```json
{
  "service_name": "wshoto-crm-bff-service",
  "uri": "/bff/crm/private/h5/follow/customer/add",
  "method": "POST",
  "biz_params": {
    "externalUserId": "wmxxxxxxxx",
    "followContent": "今日拜访客户，确认合作意向，预计下周签约",
    "contactType": "拜访",
    "dealType": 1,
    "locationName": "XX科技大厦",
    "lat": "31.230416",
    "lng": "121.473701",
    "fieldMap": {
      "<跟进类型fieldKey>": "<选项值>",
      "<是否有风险fieldKey>": "<是|否>",
      "<工时fieldKey>": "2",
      "<下一步计划fieldKey>": "下周输出方案初稿",
      "<获客渠道fieldKey>": "<选项值>"
    }
  }
}
```

> 示例中 fieldMap 的 key 一律用 `<字段名fieldKey>` 占位：真实 fieldKey 与 value 格式以当次字段配置为准，本文不固化任何租户的具体字段。

## 五、返回判定

call-api 响应层级：业务数据在 `data.response` 路径下。

- 外层 `success=true` 才表示调用成功；业务返回 `data.response` 为 `true` 表示添加成功，`false` 表示添加失败。
- 外层 `success=false` 时查看 `error` / `message` / `details` 排查，写操作失败不自动重试，向用户说明原因。
