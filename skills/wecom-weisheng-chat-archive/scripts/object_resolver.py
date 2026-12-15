#!/usr/bin/env python3
"""通用对象解析层：把「按任意字段筛客户 / 群 / 员工 / 部门 / 群成员 → 拿到对象 ID 列表」封装成统一机制。

设计原则（不再点对点补场景）：
- 业务问「谁」的时候，先确定对象类型（客户/群/员工/部门/群内客户），再透传该对象接口的**原生筛选字段**；
- 解析结果统一为 ID 列表（客户=externalUserid、群=自建 chatId、员工=userId），供消息检索注入；
- 解析与查询解耦：`common-query --resolve-*` 一步完成「解析+查询」，`resolve-objects` 单独查看解析结果。

支持的解析维度（字段名与取值以对应官方接口文档为准）：
- customers   : /bff/bizCustomer/private/h5/customer/pageQuery
                除 name 外：customerStage 客户阶段、addTimes 添加时间、lossTimes 流失时间、
                followStatus 跟进状态、noFollowTimes/followTimes 跟进时间、addWayList 添加方式、
                tagIds+labelType 标签、includeTags/excludeTags、fieldMap 自定义字段、
                addUserIds/addDeptIds 负责人（员工/部门维度筛客户）
- rooms       : /cvs/private/pc/imschat/list（会话存档自建群）
                roomName 群名模糊、ownerIdList 群主、userIdList 群内员工、roomTypeList 群类型
- staff       : /bff/user/private/pc/addressBook/v2/searchDeptOrUserByAuth
                searchValue 姓名/拼音、searchCode 1精确/2模糊/3部门、parentGroupId 部门
- dept-users  : /openapi/department/user/ids（deptIds 部门ID列表 → 部门内全量员工ID）
- group-members: /bff/customer/private/h5/chat/queryCustomerMembers
                chatId 群ID、keyword 群成员昵称/客户名、conditionEnum 成员条件（ALL/RECENT_IN/RECENT_OUT/NOT_FRIEND/CREDIT_HIGH）
"""
from __future__ import annotations

import datetime as _dt
import json
import re
from typing import Any, Optional

from conversation_client import ConversationClient


def resolve_customers(session: ConversationClient, params: dict[str, Any], *, team_enum: str, max_pages: int = 20) -> dict[str, Any]:
    """按客户列表接口原生任意筛选字段解析客户 ID（externalUserid）。"""
    page = 1
    ids: list[str] = []
    objects: list[dict[str, Any]] = []
    while page <= max_pages:
        resp = session.search_customers_by_any(params, team_enum=team_enum, page=page, page_size=500)
        payload = resp.get("response") or {}
        records = payload.get("records") or []
        for record in records:
            eid = record.get("externalUserid")
            if eid and eid not in ids:
                ids.append(eid)
                objects.append({"id": eid, "name": record.get("customerName") or record.get("name") or "", "source": "customers"})
        total = int(payload.get("total") or 0)
        if page * 500 >= total or not records:
            break
        page += 1
    return {"ids": ids, "objects": objects, "kind": "customers"}


def resolve_rooms(session: ConversationClient, params: dict[str, Any], *, max_pages: int = 20) -> dict[str, Any]:
    """按会话存档群列表接口原生筛选字段解析群 ID（自建 chatId，可直接传给消息检索）。"""
    page_cursor = None
    ids: list[str] = []
    objects: list[dict[str, Any]] = []
    pages = 0
    while pages < max_pages:
        body = {"pageSize": 100}
        body.update({k: v for k, v in (params or {}).items() if k not in ("pageSize",)})
        if page_cursor is not None:
            body["cursor"] = page_cursor
        resp = session.list_rooms(body)
        payload = resp.get("response") or {}
        records = payload if isinstance(payload, list) else (payload.get("records") or [])
        for record in records:
            cid = record.get("chatId")
            if cid and cid not in ids:
                ids.append(cid)
                objects.append({"id": cid, "name": record.get("roomName") or "", "source": "rooms"})
        page_cursor = None if isinstance(payload, list) else payload.get("next_cursor")
        pages += 1
        if not records or not page_cursor:
            break
    return {"ids": ids, "objects": objects, "kind": "rooms"}


def resolve_staff(session: ConversationClient, params: dict[str, Any]) -> dict[str, Any]:
    """按组织架构搜索接口原生字段解析员工 ID（userId）。"""
    body = {"statusMode": 2, "isShowUser": True}
    body.update({k: v for k, v in (params or {}).items() if k not in ("statusMode", "isShowUser")})
    search_value = body.get("searchValue")
    if not search_value:
        raise ValueError("解析员工必须提供 searchValue（姓名/拼音）或 searchCode=3 指定部门")
    resp = session.search_staff(str(search_value), search_code=int(body.get("searchCode") or 3))
    payload = resp.get("response") or {}
    records = payload.get("userList") or payload.get("users") or payload.get("records") or []
    ids: list[str] = []
    objects: list[dict[str, Any]] = []
    for record in records:
        uid = record.get("userId") or record.get("id")
        if uid and uid not in ids:
            ids.append(uid)
            objects.append({"id": uid, "name": record.get("name") or record.get("userName") or "", "source": "staff"})
    return {"ids": ids, "objects": objects, "kind": "staff"}


def resolve_dept_users(session: ConversationClient, dept_ids: list[str]) -> dict[str, Any]:
    """部门ID列表 → 部门内全量员工ID。"""
    if not dept_ids:
        raise ValueError("--resolve-dept 需要提供部门ID列表（JSON 数组）")
    resp = session.search_dept_users(dept_ids)
    payload = resp.get("response") or []
    ids: list[str] = []
    if isinstance(payload, dict):
        raw = payload.get("userIds") or payload.get("ids") or payload.get("userList") or []
        if isinstance(raw, dict):
            flat: list[str] = []
            for group in raw.values():
                flat.extend(group if isinstance(group, list) else [group])
            raw = flat
    elif isinstance(payload, list):
        raw = payload
    else:
        raw = []
    for item in raw:
        if isinstance(item, dict):
            uid = item.get("userId") or item.get("id")
        else:
            uid = item
        if uid and str(uid) not in ids:
            ids.append(str(uid))
    return {"ids": ids, "objects": [{"id": i, "name": "", "source": "dept-users"} for i in ids], "kind": "staff"}


def resolve_group_members(session: ConversationClient, params: dict[str, Any], *, max_pages: int = 10) -> dict[str, Any]:
    """群内客户成员 → 客户 ID（chatId 用会话存档自建群ID）。"""
    chat_id = (params or {}).get("chatId")
    if not chat_id:
        raise ValueError("--resolve-group-members 必须提供 chatId（群ID，可用 --resolve-rooms 或 list-rooms 获得）")
    page = 1
    ids: list[str] = []
    objects: list[dict[str, Any]] = []
    while page <= max_pages:
        resp = session.search_group_members(
            str(chat_id),
            keyword=str((params or {}).get("keyword") or ""),
            condition=str((params or {}).get("conditionEnum") or "ALL"),
            page=page,
            page_size=100,
        )
        payload = resp.get("response") or {}
        records = payload.get("records") or payload.get("customers") or []
        for record in records:
            eid = record.get("externalUserid") or record.get("customerId")
            if eid and eid not in ids:
                ids.append(eid)
                objects.append({"id": eid, "name": record.get("customerName") or record.get("name") or "", "source": "group-members"})
        total = int(payload.get("total") or 0)
        if page * 100 >= total or not records:
            break
        page += 1
    return {"ids": ids, "objects": objects, "kind": "customers"}


# ---------------------------------------------------------------------------
# 自定义字段通用解析层：字段名 → 模块字段配置 → 类型 → 值转 fieldMap → 服务端筛选
# 不再按业务场景点对点补说明；任何「某自定义字段 = 某值」的客户/联系人筛选都走这条链路。
# ---------------------------------------------------------------------------

MODULE_ORDER = ("customer", "contact", "company")


def _iter_module_fields(session: ConversationClient, module_key: str):
    """遍历某模块的字段配置 items[].fields[]，产出 {module, fieldKey, type, fieldName, systemFlag}。"""
    try:
        conf = session.get_module_fields(module_key)
    except Exception:
        return
    data = conf.get("response") or {}
    for item in data.get("items") or []:
        for f in item.get("fields") or []:
            fkey = f.get("fieldKey")
            fname = f.get("fieldName")
            if not fkey or not fname:
                continue
            yield {
                "module": module_key,
                "fieldKey": str(fkey),
                "type": f.get("type"),
                "fieldName": str(fname),
                "systemFlag": f.get("systemFlag"),
            }


def find_field(session: ConversationClient, field_name: str, *, module: str = "auto") -> dict[str, Any]:
    """按字段名（支持中文字段名，也支持直接传 fieldKey）在客户/联系人/企业模块定位字段。

    返回 {module, fieldKey, type, fieldName, systemFlag}；优先精确/包含匹配，再按逐字匹配兜底。
    module 可指定 customer|contact|company 限定范围，默认 auto 依次找客户→联系人→企业。
    """
    field_name = str(field_name).strip()
    if not field_name:
        raise ValueError("自定义字段名不能为空")
    modules = MODULE_ORDER if module == "auto" else (module,)
    candidates: list[dict[str, Any]] = []
    for mk in modules:
        for f in _iter_module_fields(session, mk):
            if f["fieldKey"] == field_name or f["fieldName"] == field_name:
                return f
            if field_name in f["fieldName"] or f["fieldName"] in field_name:
                candidates.append(f)
    if not candidates:
        # 逐字匹配兜底：字段名所有字都在目标名中出现
        chars = [c for c in field_name if c.strip()]
        for mk in modules:
            for f in _iter_module_fields(session, mk):
                if all(c in f["fieldName"] for c in chars):
                    candidates.append(f)
                    break
    if not candidates:
        raise ValueError(
            f"未在客户/联系人/企业模块找到字段「{field_name}」。可用 get-module-fields 查看当前可用字段；"
            "自定义字段名来自企业 CRM 配置，不同企业不同"
        )
    if len(candidates) > 1 and len({c["fieldKey"] for c in candidates}) > 1:
        names = "、".join(f"{c['fieldName']}({c['module']})" for c in candidates[:5])
        raise ValueError(f"字段「{field_name}」存在多个近似匹配：{names}；请提供更精确的字段名")
    return candidates[0]


def parse_date_span(expr: str, *, now: Optional[_dt.datetime] = None) -> tuple[_dt.datetime, _dt.datetime]:
    """把业务日期表达解析为 [start, end] 区间（含时间）。

    支持：本月/当月/上月/下月/本周/上周/今天/昨天/明天/最近N天/近N天/
    yyyy-MM-dd / yyyy-MM-dd HH:mm:ss / 区间(A~B、A至B) / 未来N个月 / 未来N天。
    """
    expr = str(expr).strip()
    if not expr:
        raise ValueError("日期值不能为空，例如：本月、上月、本周、今天、最近30天、2026-09-01~2026-09-30")
    ref = now or _dt.datetime.now()
    ref_date = ref.date()

    def day(n: int) -> _dt.datetime:
        return _dt.datetime.combine(ref_date + _dt.timedelta(days=n), _dt.time.min)

    def month_span(offset: int) -> tuple[_dt.datetime, _dt.datetime]:
        base = _dt.date(ref_date.year, ref_date.month, 1)
        first = base + _dt.timedelta(days=0)
        if offset:
            y, m = ref_date.year, ref_date.month + offset
            first = _dt.date(y + (m - 1) // 12, (m - 1) % 12 + 1, 1)
        if offset:
            y2, m2 = ref_date.year, ref_date.month + offset + 1
            nxt = _dt.date(y2 + (m2 - 1) // 12, (m2 - 1) % 12 + 1, 1)
        else:
            y2, m2 = ref_date.year, ref_date.month + 1
            nxt = _dt.date(y2 + (m2 - 1) // 12, (m2 - 1) % 12 + 1, 1)
        return _dt.datetime.combine(first, _dt.time.min), _dt.datetime.combine(nxt - _dt.timedelta(days=1), _dt.time.max)

    def week_span(offset: int) -> tuple[_dt.datetime, _dt.datetime]:
        monday = ref_date - _dt.timedelta(days=ref_date.weekday()) + _dt.timedelta(days=7 * offset)
        return _dt.datetime.combine(monday, _dt.time.min), _dt.datetime.combine(monday + _dt.timedelta(days=6), _dt.time.max)

    low = expr.lower()
    if low in ("本月", "当月", "这个月"):
        return month_span(0)
    if low in ("上月", "上个月"):
        return month_span(-1)
    if low in ("下月", "下个月"):
        return month_span(1)
    if low in ("本周", "这周"):
        return week_span(0)
    if low in ("上周",):
        return week_span(-1)
    if low in ("下周",):
        return week_span(1)
    if low in ("今天", "今日", "当天"):
        return _dt.datetime.combine(ref_date, _dt.time.min), _dt.datetime.combine(ref_date, _dt.time.max)
    if low in ("昨天", "昨日"):
        return day(-1), _dt.datetime.combine(ref_date - _dt.timedelta(days=1), _dt.time.max)
    if low in ("明天", "明日"):
        return day(1), _dt.datetime.combine(ref_date + _dt.timedelta(days=1), _dt.time.max)

    m = re.match(r"^(最近|近)\s*(\d+)\s*(天|日)?$", low)
    if m:
        n = int(m.group(2))
        return day(-n), _dt.datetime.combine(ref_date, _dt.time.max)

    m = re.match(r"^未来\s*(\d+)\s*个月?$", low)
    if m:
        n = int(m.group(1))
        return _dt.datetime.combine(ref_date, _dt.time.min), month_span(n)[1]

    m = re.match(r"^未来\s*(\d+)\s*天$", low)
    if m:
        n = int(m.group(1))
        return _dt.datetime.combine(ref_date, _dt.time.min), day(n - 1)[1] + _dt.timedelta(hours=23, minutes=59, seconds=59)

    if "~" in expr or "至" in expr or "到" in expr:
        sep = "~" if "~" in expr else ("至" if "至" in expr else "到")
        parts = [p.strip() for p in expr.split(sep)]
        if len(parts) == 2:
            return _parse_single_dt(parts[0]), _parse_single_dt(parts[1], end=True)
    return _parse_single_dt(expr), _parse_single_dt(expr, end=True)


def _parse_single_dt(text: str, *, end: bool = False) -> _dt.datetime:
    for fmt, default_time in (("%Y-%m-%d %H:%M:%S", None), ("%Y-%m-%d", None), ("%Y/%m/%d", None)):
        try:
            parsed = _dt.datetime.strptime(text, fmt)
            if default_time is None and "%H:%M:%S" not in fmt:
                if end:
                    parsed = parsed.replace(hour=23, minute=59, second=59)
                else:
                    parsed = parsed.replace(hour=0, minute=0, second=0)
            return parsed
        except ValueError:
            continue
    raise ValueError(f"无法识别的日期「{text}」，支持：本月、上周、最近30天、2026-09-01~2026-09-30 等")


def _match_option_ids(options: list[dict[str, Any]], value_expr: str, *, depth: int = 0) -> list[str]:
    """在选项树（children 嵌套）中按名称/值匹配，返回 id 列表。支持逗号分隔多个。"""
    if depth > 8:
        return []
    wanted = [w.strip() for w in value_expr.split(",") if w and w.strip()]
    found: list[str] = []
    for opt in options or []:
        name = str(opt.get("name") or "")
        val = str(opt.get("value") or "")
        oid = str(opt.get("id") or "")
        for w in wanted:
            if w and (w == name or w == val or (w in name and len(w) >= 2)):
                if oid and oid not in found:
                    found.append(oid)
        found.extend(_match_option_ids(opt.get("children") or [], value_expr, depth=depth + 1))
    return found


def build_field_map(session: ConversationClient, field: dict[str, Any], value_expr: str) -> dict[str, Any]:
    """按字段类型把业务值转成 fieldMap 值。

    类型规则（与官方文档 fieldMap 传值规则一致）：
      type 7（日期）区间 / type 8（日期时间）区间 / type 4、5、6、16（单选多选级联radio）选项 id 数组 /
      type 1、2（文本）、11、12、13（手机座机邮箱）字符串 / type 3（数字）[min,max] / type 17（省市区）编码。
    """
    ftype = field.get("type")
    fkey = field["fieldKey"]
    expr = str(value_expr).strip()
    if not expr:
        raise ValueError(f"字段「{field['fieldName']}」的值不能为空")
    if ftype in (7, 8):
        start, end = parse_date_span(expr)
        if ftype == 7:
            return {fkey: [start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")]}
        return {fkey: [start.strftime("%Y-%m-%d %H:%M:%S"), end.strftime("%Y-%m-%d %H:%M:%S")]}
    if ftype in (4, 5, 6, 16):
        options = session.get_field_params(fkey)
        ids = _match_option_ids(options, expr)
        if not ids:
            raise ValueError(f"字段「{field['fieldName']}」没有匹配到选项「{expr}」；可用 get-field-params {fkey} 查看全部选项")
        return {fkey: ids}
    if ftype in (1, 2, 11, 12, 13):
        return {fkey: expr}
    if ftype == 3:
        parts = [p.strip() for p in re.split(r"[~至到,，]", expr) if p.strip()]
        if len(parts) == 1:
            return {fkey: [parts[0], parts[0]]}
        return {fkey: [parts[0], parts[1]]}
    if ftype == 17:
        return {fkey: expr}
    raise ValueError(
        f"字段「{field['fieldName']}」（type={ftype}）暂不支持按自定义字段筛选；"
        "系统字段（type=14）请用客户/联系人列表接口的原生参数（如 customerStage、addTimes）"
    )


def resolve_customers_by_fields(
    session: ConversationClient,
    conditions: list[tuple[str, str]],
    *,
    team_enum: str,
    module: str = "auto",
    max_pages: int = 20,
) -> dict[str, Any]:
    """按一个或多个自定义字段条件（AND 叠加）筛选客户。

    每个条件为 (字段名, 业务值)，字段可来自客户模块（走客户列表接口）或联系人模块（走联系人列表接口）。
    返回 {"ids": externalUserid 或 customerId, "objects", "kind", "fields"}。
    """
    if not conditions:
        raise ValueError("自定义字段筛选至少需要一个「字段名=值」条件")
    field_map: dict[str, Any] = {}
    used_modules: set[str] = set()
    resolved_fields: list[dict[str, Any]] = []
    for name, value in conditions:
        field = find_field(session, name, module=module)
        fm = build_field_map(session, field, value)
        field_map.update(fm)
        used_modules.add(field["module"])
        resolved_fields.append(field)
    if len(used_modules) > 1:
        raise ValueError(
            f"筛选条件同时使用了 {used_modules} 模块的字段，列表接口不支持跨模块筛选；请只保留同一模块的字段"
        )
    active_module = used_modules.pop()
    ids: list[str] = []
    objects: list[dict[str, Any]] = []
    if active_module == "customer":
        page = 1
        while page <= max_pages:
            resp = session.search_customers_by_any({"fieldMap": field_map}, team_enum=team_enum, page=page, page_size=500)
            payload = resp.get("response") or {}
            records = payload.get("records") or []
            for record in records:
                eid = record.get("externalUserid")
                if eid and eid not in ids:
                    ids.append(eid)
                    objects.append({"id": eid, "name": record.get("customerName") or record.get("name") or "", "source": "customers-field"})
            total = int(payload.get("total") or 0)
            if page * 500 >= total or not records:
                break
            page += 1
    elif active_module == "contact":
        page = 1
        while page <= max_pages:
            resp = session.search_contacts({"fieldMap": field_map}, role_type=1 if team_enum == "TEAM" else 0, page=page, page_size=500)
            payload = resp.get("response") or {}
            records = payload.get("records") or []
            for record in records:
                cid = record.get("customerId")
                if cid and cid not in ids:
                    ids.append(cid)
                    objects.append({"id": cid, "name": record.get("contactName") or "", "source": "contacts-field"})
            total = int(payload.get("total") or 0)
            if page * 500 >= total or not records:
                break
            page += 1
    else:
        raise ValueError("企业模块字段不能直接筛选客户；请使用客户或联系人模块字段")
    return {"ids": ids, "objects": objects, "kind": "customers", "fields": resolved_fields}


def resolve(session: ConversationClient, kind: str, params: Optional[dict[str, Any]] = None, *, team_enum: str = "MINE", dept_ids: Optional[list[str]] = None) -> dict[str, Any]:
    """统一入口：kind ∈ customers|rooms|staff|dept-users|group-members。返回 {"ids","objects","kind"}。"""
    kind = (kind or "").lower()
    if kind == "customers":
        return resolve_customers(session, params or {}, team_enum=team_enum)
    if kind == "rooms":
        return resolve_rooms(session, params or {})
    if kind == "staff":
        return resolve_staff(session, params or {})
    if kind == "dept-users":
        return resolve_dept_users(session, dept_ids or [])
    if kind == "group-members":
        return resolve_group_members(session, params or {})
    raise ValueError(f"不支持的对象解析类型：{kind}（支持 customers/rooms/staff/dept-users/group-members）")


KIND_TO_FILTER = {
    "customers": "customer",       # 指定客户（customerIds，双向消息）
    "rooms": "rooms",              # 指定群（roomIdList）
    "staff": "staff",              # 指定员工（staffList）
    "dept-users": "staff",         # 部门内员工（staffList）
    "group-members": "customer",   # 群内客户（customerIds）
}


def resolve_to_filter(kind: str) -> str:
    return KIND_TO_FILTER[kind]


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="按任意字段解析对象 ID（客户/群/员工/部门/群成员）")
    parser.add_argument("--kind", choices=("customers", "rooms", "staff", "dept-users", "group-members"), required=True)
    parser.add_argument("--params", default="{}", help="对象接口原生筛选字段 JSON（staff 需 searchValue；dept-users 用 --dept-ids）")
    parser.add_argument("--dept-ids", default="[]", help="部门ID JSON 数组（kind=dept-users 时使用）")
    parser.add_argument("--team-role", choices=("MINE", "TEAM"), default="MINE")
    args = parser.parse_args()
    try:
        from conversation_client import ConversationClient
        client = ConversationClient()
        result = resolve(client, args.kind, json.loads(args.params), team_enum=args.team_role, dept_ids=json.loads(args.dept_ids))
        print(json.dumps({"success": True, **result}, ensure_ascii=False, indent=2))
        sys.exit(0)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"success": False, "error": str(exc)}, ensure_ascii=False))
        sys.exit(1)
