#!/usr/bin/env python3
"""会话存档只读接口客户端（进程内同步快速路径）。

接口契约来自微盛官方 Claw 文档。固定封装避免批量翻页时为每一页重复启动
Python 进程、读取接口目录和解析文档；身份与租户仍由 access_token 在服务端判定。

与 `claw_client.py` 的关系：两者最终都打到 `/openapi/claw/proxy/forward`，
但分工不同，请勿合并或删除其一：
- 本模块（`ConversationClient`）是**进程内同步**客户端，专供批量导出
  （`conversation_export.py`、`common_query.py`）和 `latest_customer_chat.py` 复用同一
  鉴权与会话，逐页翻查时不再重启进程；返回统一信封 `{"write_operation": False, "response": ...}`。
- `claw_client.py` 是**文档驱动**的通用转发层（含 AGGREGATION 类型的 submit+poll 异步流程），
  由 `scrm.py` 的 `call-api` 在需要文档门禁与字段校验时使用。

两套实现各自承担同步批量与文档驱动两种场景，并非冗余。
"""
from __future__ import annotations

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Optional

from api_client import SCRMClient
from conversation_capabilities import resolve_conversation_capabilities
from environment import run_check_env
from get_access_token import TokenManager
from utils import ValidationError, normalize_datetimes


PROXY_PATH = "/openapi/claw/proxy/forward"
CONTRACTS = {
    "search": {
        "service_name": "wshoto-open",
        "uri": "/retrieval/private/pc/chat/search/cursor",
        "fields": {"content", "customerName", "startTime", "endTime", "customerIds", "staffList", "deptIdList", "roomIdList", "conversationTypeList", "fromTypeList", "action", "msgtypeList", "cursor", "pageSize"},
    },
    "locate": {
        "service_name": "wshoto-open-aggregation",
        "uri": "/retrieval/private/pc/chat/message/locate",
        "fields": {"msgid", "seq", "roomid", "from", "tolist", "flipFlag", "size"},
    },
    "rooms": {
        "service_name": "wshoto-open-aggregation",
        "uri": "/cvs/private/pc/imschat/list",
        "fields": {"roomIdList", "roomName", "ownerIdList", "userIdList", "roomTypeList", "cursor", "pageSize", "needOwnerInfo"},
    },
    "staff": {
        "service_name": "wshoto-open",
        "uri": "/bff/user/private/pc/addressBook/v2/searchDeptOrUserByAuth",
        "fields": {"statusMode", "searchValue", "searchCode", "isShowUser", "parentGroupId", "upgradeService", "controlLimit", "tagId"},
    },
    "customers": {
        "service_name": "wshoto-basebiz-service",
        "uri": "/bff/bizCustomer/private/h5/customer/pageQuery",
        "fields": {"currentIndex", "pageSize", "tabEnum", "teamEnum", "keyWord", "addUserIds", "addDeptIds", "addTimes", "lossTimes", "followStatus", "noFollowTimes", "followTimes", "labelType", "tagIds", "businessTagIds", "includeTags", "excludeTags", "fieldMap", "customerStage", "addWayList"},
    },
    "preload": {
        "service_name": "wshoto-basebiz-service",
        "uri": "/bff/bizCustomer/private/h5/customer/agg/preCustomerPage",
        "fields": {"moduleKey", "templateId"},
    },
    "field-params": {
        "service_name": "wshoto-crm-bff-service",
        "uri": "/bff/customfield/private/pc/field/param/getByFieldKey",
        "method": "GET",
        "fields": {"fieldKey", "source"},
    },
    "module-fields": {
        "service_name": "wshoto-crm-bff-service",
        "uri": "/bff/customfield/private/h5/module/field/getShowSetting",
        "method": "GET",
        "fields": {"moduleKey"},
    },
    "contact-preload": {
        "service_name": "wshoto-crm-bff-service",
        "uri": "/bff/crm/private/h5/contact/queryContactListFilter",
        "fields": set(),
    },
    "contacts": {
        "service_name": "wshoto-crm-bff-service",
        "uri": "/bff/crm/private/h5/contact/queryContactList",
        "fields": {"pageNum", "pageSize", "tabType", "roleType", "searchCondition", "contactName", "customerName", "companyName", "mobilePhone", "email", "queryScene", "ownerIdList", "ownerDepartIdList", "cooperIdList", "cooperDepartIdList", "creatorList", "creatorDepartIdList", "filterCompanyId", "includeTags", "excludeTags", "corpTagIds", "businessTagIds", "tagIdList", "tagIds", "labelType", "createTime", "lastFollowTime", "relateCustomerTime", "ownerChangeTime", "opportunityPhaseChangeTime", "opportunityCreateTime", "orderCreateTime", "followStatus", "followType", "noFollowTimes", "addFriendStatus", "joinGroupChatStatus", "groupChatIds", "accessCustomerChannel", "opportunityPhaseId", "sortField", "sortType", "allFlag", "contactIdList", "customerIds", "mappingId", "groupId", "relatedCompanyStatus", "openSeaStatus", "downId", "checkRepeatScene", "fieldMap"},
    },
    "tags": {
        "service_name": "wshoto-basebiz-service",
        "uri": "/bff/customer/private/h5/tag/getList",
        "fields": {"keyValue", "isFilterAuto", "isToppingAuto", "isFilterBusinessTag", "businessTagRange", "userId", "usage", "isFilterInteriorTag"},
    },
    "dept-users": {
        "service_name": "wshoto-open",
        "uri": "/openapi/department/user/ids",
        "fields": {"deptIds"},
    },
    "group-members": {
        "service_name": "wshoto-basebiz-service",
        "uri": "/bff/customer/private/h5/chat/queryCustomerMembers",
        "fields": {"chatId", "keyword", "conditionEnum", "currentIndex", "pageSize"},
    },
    "chat-tags": {
        "service_name": "wshoto-basebiz-service",
        "uri": "/bff/customer/private/h5/chatTag/pageList",
        "fields": {"currentIndex", "pageSize", "keyWord"},
    },
}


def credential_scope(base_url: str, app_key: str, user_id: str | None = None) -> str:
    """生成不可逆缓存作用域；不保存或输出明文 APP KEY。"""
    material = base_url.rstrip("/") + "\0" + app_key + "\0" + str(user_id or "")
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


class ConversationClient:
    """在一个进程内复用鉴权与 HTTP 客户端的只读会话查询器。"""

    def __init__(self, *, app_key: Optional[str] = None, base_url: Optional[str] = None, timeout: int = 30) -> None:
        if app_key:
            os.environ["SCRM_APP_KEY"] = app_key
        if base_url:
            os.environ["SCRM_BASE_URL"] = base_url
        run_check_env()
        resolved_key = os.getenv("SCRM_APP_KEY", "").strip()
        resolved_url = os.getenv("SCRM_BASE_URL", "https://open.wshoto.com").rstrip("/")
        token_manager = TokenManager(resolved_key, base_url=resolved_url)
        token = token_manager.get_token()
        user_id = token_manager.get_user_id()
        self.cache_scope = credential_scope(resolved_url, resolved_key, user_id)
        self.client = SCRMClient(
            token,
            base_url=resolved_url,
            timeout=timeout,
            user_id=user_id,
            token_manager=token_manager,
        )
        self.client.cache_scope = self.cache_scope
        # Follow the SCRM runbook: refresh/read the capability summary before
        # resolving the tenant's exact conversation-search document. The
        # document tracker keeps repeat construction fast within its TTL.
        self.capabilities = resolve_conversation_capabilities(self.client, read_summary=True)
        if not self.capabilities.get("available"):
            raise ValidationError("当前 APP KEY 的接口目录没有可用的会话检索接口")
        self.search_mode = str(self.capabilities.get("mode") or "unavailable")
        self.search_contract = dict(self.capabilities.get("api") or {})

    def capability_report(self) -> dict[str, Any]:
        return dict(self.capabilities)

    def _translate_search_params(self, params: dict[str, Any]) -> dict[str, Any]:
        if self.search_mode == "messages":
            return params
        translated: dict[str, Any] = {}
        direct = {"startTime", "endTime", "pageSize", "deptIdList", "customerName"}
        for key in direct:
            if key in params:
                translated[key] = params[key]
        if params.get("content") not in (None, ""):
            translated["keyword"] = params["content"]
        cursor = params.get("cursor")
        if cursor is not None:
            translated["nextCursorByContent" if translated.get("keyword") else "cursor"] = cursor
        conversation_types = set(params.get("conversationTypeList") or [])
        if conversation_types == {2}:
            translated.update({"chatType": 1, "toType": 2})
        elif conversation_types == {3}:
            translated.update({"chatType": 2, "toType": 2})
        elif conversation_types:
            translated["toType"] = 2
        staff = list(params.get("staffList") or [])
        if staff:
            if len(staff) == 1 and str(staff[0]) == str(self.client.user_id or ""):
                translated["isGroup"] = 0
            else:
                translated.update({"isGroup": 1, "userIdList": staff})
        else:
            translated.setdefault("isGroup", 1)
        if params.get("roomIdList"):
            rooms = list(params["roomIdList"])
            if len(rooms) != 1:
                raise ValidationError("当前专区接口一次只能筛选一个客户群")
            translated["chatId"] = rooms[0]
        if params.get("customerIds"):
            raise ValidationError("当前专区接口不支持按客户 ID 筛选；可改用客户名称或其他已提供条件")
        if params.get("fromTypeList"):
            role_map = {1: 2, 2: 1, 3: 3}
            translated["senderTypeList"] = [role_map[value] for value in params["fromTypeList"] if value in role_map]
        if params.get("msgtypeList"):
            try:
                translated["msgTypeList"] = [int(value) for value in params["msgtypeList"]]
            except (TypeError, ValueError) as exc:
                raise ValidationError("专区消息类型必须使用数字枚举") from exc
        allowed = set(self.search_contract.get("request_fields") or [])
        if allowed:
            unknown = set(translated) - allowed
            if unknown:
                raise ValidationError("当前专区接口不支持参数：" + "、".join(sorted(unknown)))
        return translated

    @staticmethod
    def _validate(name: str, params: dict[str, Any]) -> None:
        if name not in CONTRACTS:
            raise ValidationError("未知的会话只读接口")
        unknown = set(params) - CONTRACTS[name]["fields"]
        if unknown:
            raise ValidationError("接口包含未定义参数：" + "、".join(sorted(unknown)))
        if name == "search":
            size = params.get("pageSize", 100)
            if not isinstance(size, int) or not 1 <= size <= 200:
                raise ValidationError("会话检索 pageSize 必须为 1~200")
            start, end = params.get("startTime"), params.get("endTime")
            if start is None or end is None:
                raise ValidationError("会话检索必须显式提供 startTime/endTime；用户未指定时间时应先确认，不使用服务端默认范围")
            if not isinstance(start, int) or not isinstance(end, int) or start > end:
                raise ValidationError("会话检索时间范围无效")
            if end - start > 90 * 24 * 60 * 60 * 1000:
                raise ValidationError("会话检索单次时间跨度不能超过 90 天")
        elif name == "locate":
            size = params.get("size", 20 if params.get("seq") is None else 10)
            if not isinstance(size, int) or not 1 <= size <= 100:
                raise ValidationError("消息定位 size 必须为 1~100")
            if bool(params.get("from")) != bool(params.get("tolist")):
                raise ValidationError("单聊定位时 from 与 tolist 必须同时提供")
            if not params.get("msgid") and not params.get("roomid") and not (params.get("from") and params.get("tolist")):
                raise ValidationError("消息定位需要 msgid、roomid 或 from+tolist")
        elif name == "rooms":
            if not isinstance(params.get("pageSize", 100), int) or params.get("pageSize", 100) < 1:
                raise ValidationError("客户群 pageSize 必须大于 0")
            for key in ("roomIdList", "ownerIdList", "userIdList"):
                if len(params.get(key, [])) > 1000:
                    raise ValidationError(f"{key} 最多 1000 个")
        elif name == "staff":
            if params.get("statusMode") not in (1, 2) or params.get("searchCode") not in (1, 2, 3):
                raise ValidationError("员工搜索 statusMode/searchCode 无效")
        elif name == "customers":
            size = params.get("pageSize")
            if not isinstance(size, int) or not 1 <= size <= 500:
                raise ValidationError("客户查询 pageSize 必须为 1~500")
            if params.get("teamEnum") not in ("MINE", "TEAM") or not params.get("tabEnum"):
                raise ValidationError("客户查询必须提供有效的 tabEnum 和 teamEnum")
        elif name == "tags":
            usage = params.get("usage")
            if usage not in ("SEARCH", "MARK_TAG"):
                raise ValidationError("标签查询 usage 必须为 SEARCH 或 MARK_TAG")
            if params.get("businessTagRange") not in (1, 2, 3, 4):
                raise ValidationError("标签查询 businessTagRange 必须为 1~4")
        elif name == "dept-users":
            dept_ids = params.get("deptIds") or []
            if not dept_ids or len(dept_ids) > 50:
                raise ValidationError("部门ID列表必须为 1~50 个")
        elif name == "group-members":
            if not params.get("chatId"):
                raise ValidationError("群客户成员查询必须提供 chatId")
            if params.get("conditionEnum") not in (None, "ALL", "RECENT_IN", "RECENT_OUT", "NOT_FRIEND", "CREDIT_HIGH"):
                raise ValidationError("群成员筛选 conditionEnum 取值无效")
        elif name == "contacts":
            page = params.get("pageNum", 1)
            size = params.get("pageSize", 100)
            if not isinstance(page, int) or page < 1:
                raise ValidationError("联系人查询 pageNum 必须为正整数")
            if not isinstance(size, int) or not 1 <= size <= 500:
                raise ValidationError("联系人查询 pageSize 必须为 1~500")
            if params.get("tabType") not in (0, 1, 2, 4):
                raise ValidationError("联系人查询 tabType 必须为 0/1/2/4")
            if params.get("roleType") not in (0, 1):
                raise ValidationError("联系人查询 roleType 必须为 0（个人）或 1（团队）")
        elif name == "chat-tags":
            size = params.get("pageSize")
            if size is not None and (not isinstance(size, int) or not 1 <= size <= 500):
                raise ValidationError("群标签 pageSize 必须为 1~500")

    def call(self, name: str, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        business = dict(params or {})
        self._validate(name, business)
        contract = self.search_contract if name == "search" else CONTRACTS[name]
        if name == "search":
            business = self._translate_search_params(business)
        response = self.client.post_json(
            PROXY_PATH,
            {"service_name": contract["service_name"], "uri": contract["uri"], "method": contract.get("method", "POST"), "biz_params": business},
            retry_on_auth_error=True,
        )
        payload = normalize_datetimes(response.get("data", response))
        if name == "search" and self.search_mode == "metadata":
            if not isinstance(payload, dict) or not isinstance(payload.get("chatList"), list):
                raise ValidationError("专区会话检索响应缺少 chatList 数组")
            keyword = bool(business.get("keyword"))
            raw_cursor = payload.get("nextCursorByContent") if keyword else payload.get("nextCursor")
            next_cursor = raw_cursor if raw_cursor not in (None, "") else None
            payload = {
                "records": payload["chatList"],
                "next_cursor": next_cursor,
                "total_hits": None,
                "data_mode_hint": "metadata",
                "capabilities": self.capabilities,
            }
        return {"write_operation": False, "response": payload}

    def search(self, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        return self.call("search", params)

    def locate(self, params: dict[str, Any]) -> dict[str, Any]:
        return self.call("locate", params)

    def locate_context(self, params: dict[str, Any], *, size: int = 20) -> dict[str, Any]:
        """按官方默认规则读取锚点消息前后文并按 msgid 去重。

        seq 缺失时只要给了 msgid，也并行前后各取 size 条（服务端用 msgid 反查补齐
        会话关系）；既无 seq 也无 msgid 时退化为单方向取最新一批。
        """
        if params.get("seq") is None and not params.get("msgid"):
            return self.locate(dict(params, size=size))
        with ThreadPoolExecutor(max_workers=2) as pool:
            older = pool.submit(self.locate, dict(params, flipFlag=False, size=size))
            newer = pool.submit(self.locate, dict(params, flipFlag=True, size=size))
            responses = (older.result(), newer.result())
        messages: list[dict[str, Any]] = []
        seen: set[str] = set()
        for response in responses:
            records = response.get("response", [])
            if not isinstance(records, list):
                raise ValidationError("消息定位响应不是数组")
            for record in records:
                key = str(record.get("msgid") or (record.get("seq"), record.get("msgtime")))
                if key not in seen:
                    seen.add(key)
                    messages.append(record)
        messages.sort(key=lambda item: (item.get("seq") or 0, item.get("msgtime") or 0))
        return {"write_operation": False, "response": messages}

    def list_rooms(self, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        return self.call("rooms", dict({"pageSize": 100}, **(params or {})))

    def search_staff(self, keyword: str, *, search_code: int = 3) -> dict[str, Any]:
        return self.call("staff", {"statusMode": 2, "searchValue": keyword, "searchCode": search_code, "isShowUser": True})

    def search_customers(self, keyword: str, *, team_enum: str, page: int = 1, page_size: int = 100, add_user_ids: Optional[list[str]] = None) -> dict[str, Any]:
        body = {"currentIndex": page, "pageSize": page_size, "tabEnum": "ALL", "teamEnum": team_enum, "keyWord": keyword}
        if add_user_ids:
            body["addUserIds"] = add_user_ids
        return self.call("customers", body)

    def list_tags(self, keyword: str = "", *, business_tag_range: int = 4) -> dict[str, Any]:
        """按名称模糊搜索企业/内部/业务客户标签，返回扁平化 [{tagId, tagName, groupName, groupType, tagGroupId, tagType}]。

        tagType 对齐客户列表接口 includeTags 枚举：1=企业标签、2=内部标签、3=业务标签；tagGroupId 为该标签所属组 ID。
        无权限业务标签（groupType=无权限业务标签）不能用于客户筛选，调用方需跳过。
        文档要求：isFilterAuto=false（不过滤自动标签）、isFilterBusinessTag=false（展示业务标签）、
        usage=SEARCH（筛选场景）；businessTagRange 超管传 4、其他传 2。
        """
        response = self.call(
            "tags",
            {
                "keyValue": keyword,
                "isFilterAuto": False,
                "isToppingAuto": True,
                "isFilterBusinessTag": False,
                "businessTagRange": business_tag_range,
                "usage": "SEARCH",
            },
        )
        payload = response.get("response") or {}
        flat: list[dict[str, Any]] = []
        # corpTagList/interiorTagList：group.tagList[]，组ID在 group 层
        for group_key, group_type, tag_type in (("corpTagList", "企业标签", 1), ("interiorTagList", "内部标签", 2)):
            for group in payload.get(group_key) or []:
                group_name = group.get("tagGroupName") or ""
                group_id = group.get("tagGroupId") or ""
                for t in group.get("tagList") or []:
                    if t.get("tagId") and t.get("tagName"):
                        flat.append({"tagId": t.get("tagId"), "tagName": t.get("tagName"), "groupName": group_name, "groupType": group_type, "tagGroupId": group_id, "tagType": tag_type})
        # businessTagList/noAuthBusinessTagList：group.businessTags[].tagList[]，组ID在 businessTags 层
        for group_key, group_type in (("businessTagList", "业务标签"), ("noAuthBusinessTagList", "无权限业务标签")):
            for group in payload.get(group_key) or []:
                group_name = group.get("tagGroupName") or group.get("authGroupName") or ""
                for sub in group.get("businessTags") or []:
                    sub_group_name = sub.get("tagGroupName") or group_name
                    sub_group_id = sub.get("tagGroupId") or ""
                    for t in sub.get("tagList") or []:
                        if t.get("tagId") and t.get("tagName"):
                            flat.append({"tagId": t.get("tagId"), "tagName": t.get("tagName"), "groupName": sub_group_name, "groupType": group_type, "tagGroupId": sub_group_id, "tagType": 3})
        return {"write_operation": False, "response": payload, "tags": flat}

    def search_customers_by_tag(self, tag_ids: list[str], *, team_enum: str, page: int = 1, page_size: int = 100, label_type: int = 1) -> dict[str, Any]:
        """按标签ID筛选客户（labelType：1 满足任意标签 / 2 同时满足所有标签 / 3 无标签）。

        注意：tagIds 仅接受企业标签（corpTagList）与内部标签（interiorTagList）的 tagId；
        业务标签必须走 search_customers_by_include_tags（tagType=3）。
        """
        body = {"currentIndex": page, "pageSize": page_size, "tabEnum": "ALL", "teamEnum": team_enum, "labelType": label_type, "tagIds": tag_ids}
        return self.call("customers", body)

    def search_customers_by_include_tags(self, tag_list: list[dict[str, Any]], *, team_enum: str, label_type: int = 1, page: int = 1, page_size: int = 500) -> dict[str, Any]:
        """按 includeTags 结构筛选客户，支持企业/内部/业务标签混合（tagType：1企业/2内部/3业务）。

        tag_list 元素：{"tagGroupId": 组ID, "tagId": 标签ID, "tagType": 1|2|3}；
        labelType：1 满足任一标签 / 2 同时满足所有标签 / 4 同组为或、异组为且。
        """
        body = {
            "currentIndex": page,
            "pageSize": page_size,
            "tabEnum": "ALL",
            "teamEnum": team_enum,
            "includeTags": {"labelType": label_type, "tagList": tag_list},
        }
        return self.call("customers", body)

    def search_customers_by_any(self, params: dict[str, Any], *, team_enum: str, page: int = 1, page_size: int = 500) -> dict[str, Any]:
        """按客户列表接口原生任意筛选字段查询客户（如客户阶段 customerStage、添加时间 addTimes、
        跟进状态 followStatus、流失时间 lossTimes、添加方式 addWayList、自定义字段 fieldMap、负责人 addUserIds 等），
        返回分页客户记录（客户 ID 取 externalUserid）。"""
        body = {"currentIndex": page, "pageSize": page_size, "tabEnum": "ALL", "teamEnum": team_enum}
        body.update({k: v for k, v in (params or {}).items() if k not in ("currentIndex", "pageSize", "tabEnum", "teamEnum")})
        return self.call("customers", body)

    def get_add_way_options(self, *, template_id: str | None = None) -> list[dict[str, Any]]:
        """获取客户添加好友来源选项（addWayOptions），用于客户列表接口 addWayList 筛选。

        返回 [{id, label}]，id 为来源编码（企微添加好友来源枚举），label 为渠道名称（如"扫描二维码"）。
        """
        params: dict[str, Any] = {"moduleKey": "customer"}
        if template_id:
            params["templateId"] = template_id
        response = self.call("preload", params)
        payload = response.get("response") or {}
        return payload.get("addWayOptions") or []

    def get_field_params(self, field_key: str, *, source: str = "") -> list[dict[str, Any]]:
        """按字段标识获取下拉选项（树形，children 嵌套）。

        常用 fieldKey：contactType（跟进方式）、gender（性别）、priority（优先级）、
        intention（意向度）、accessCustomerChannel（获客渠道）。返回 ParamDto 列表 [{id, name, value, children}]。
        """
        params: dict[str, Any] = {"fieldKey": field_key}
        if source:
            params["source"] = source
        response = self.call("field-params", params)
        payload = response.get("response") or []
        return payload if isinstance(payload, list) else []

    def get_module_fields(self, module_key: str) -> dict[str, Any]:
        """获取指定模块（customer/contact/company 等）的自定义字段展示配置。

        返回字段列表与参数选项；用于定位业务字段（如"保险到期时间"）的 fieldKey 与类型，
        再决定该字段能否用于列表 fieldMap 筛选。
        """
        return self.call("module-fields", {"moduleKey": module_key})

    def get_contact_field_mapping(self) -> list[dict[str, Any]]:
        """联系人筛选面板自定义字段配置（fieldMapping.records），含 fieldKey/type/fieldName/systemFlag。

        用于联系人列表接口 fieldMap 按自定义字段筛选（传值规则见官方文档：日期 type=7 传 [start,end] 区间、
        选项 type=4/5/6/16 传选项 id 数组、文本 type=1/2 传字符串）。
        """
        response = self.call("contact-preload", {})
        payload = response.get("response") or {}
        return (payload.get("fieldMapping") or {}).get("records") or []

    def search_contacts(self, params: dict[str, Any], *, role_type: int = 1, page: int = 1, page_size: int = 100) -> dict[str, Any]:
        """CRM 联系人列表（服务端原生多维度筛选）。

        常用筛选：accessCustomerChannel（获客渠道，取 get_field_params("accessCustomerChannel") 的 id）、
        ownerIdList（负责人）、includeTags/excludeTags（标签）、contactName/companyName（名称）、
        addFriendStatus（加好友状态）、joinGroupChatStatus（入群状态）等。
        role_type：0=个人数据，1=团队数据（默认）。
        """
        body = {"pageNum": page, "pageSize": page_size, "tabType": 0, "roleType": role_type}
        body.update({k: v for k, v in (params or {}).items() if k not in ("pageNum", "pageSize", "tabType", "roleType")})
        return self.call("contacts", body)

    def search_dept_users(self, dept_ids: list[str]) -> dict[str, Any]:
        """部门ID → 部门内全量员工ID（最多 50 个部门）。"""
        return self.call("dept-users", {"deptIds": dept_ids})

    def search_group_members(self, chat_id: str, *, keyword: str = "", condition: str = "ALL", page: int = 1, page_size: int = 100) -> dict[str, Any]:
        """客户群内的客户成员（chatId 用会话存档自建群ID；condition：ALL 全部 / RECENT_IN 最近入群 /
        RECENT_OUT 最近退群 / NOT_FRIEND 非好友 / CREDIT_HIGH 信誉优质）。"""
        body = {"chatId": chat_id, "conditionEnum": condition, "currentIndex": page, "pageSize": page_size}
        if keyword:
            body["keyword"] = keyword
        return self.call("group-members", body)

    def list_chat_tags(self, keyword: str = "", *, page: int = 1, page_size: int = 100) -> dict[str, Any]:
        """获取客户群标签列表（群标签名 → 群标签ID，用于 CRM 客户群列表筛选）。"""
        body = {"currentIndex": page, "pageSize": page_size}
        if keyword:
            body["keyWord"] = keyword
        return self.call("chat-tags", body)
