#!/usr/bin/env python3
"""一次调用链查询当前员工与企微客户的最新一条单聊。

- 指定 `--customer-name` 时：按名称解析客户后查该客户最新一条（原行为）。
- 省略 `--customer-name` 时：枚举当前员工全部企微客户，跨客户取时间最新的一条，
  无需先指名客户。
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from conversation_client import ConversationClient
from conversation_export import normalize_metadata
from identity_manager import IdentityManager
from utils import SCRMError


BEIJING = timezone(timedelta(hours=8))
DAY_MS = 24 * 60 * 60 * 1000
WINDOW_DAYS = 90


def output(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def customer_records(response: Any) -> list[dict[str, Any]]:
    if not isinstance(response, dict) or not isinstance(response.get("records"), list):
        raise ValueError("客户查询响应缺少 records 数组")
    return [item for item in response["records"] if isinstance(item, dict)]


def search_all_customers(session: ConversationClient, keyword: str, team_enum: str, page_size: int = 500, add_user_ids: list[str] | None = None) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    seen_customer_relations: set[str] = set()
    page = 1
    while True:
        page_records = customer_records(session.search_customers(keyword, team_enum=team_enum, page=page, page_size=page_size, add_user_ids=add_user_ids).get("response"))
        added = 0
        for item in page_records:
            relation_key = str((item.get("externalUserid"), item.get("addUserId"), tuple(item.get("addUserIds") or []), item.get("name"), item.get("remark")))
            if relation_key not in seen_customer_relations:
                seen_customer_relations.add(relation_key)
                records.append(item)
                added += 1
        if len(page_records) < page_size or added == 0:
            return records
        page += 1


def select_customer(records: list[dict[str, Any]], name: str, user_id: str) -> tuple[str | None, dict[str, Any]]:
    exact = [item for item in records if item.get("name") == name or item.get("remark") == name]
    if not exact:
        suggestions = [{"name": item.get("name"), "remark": item.get("remark")} for item in records[:5]]
        result: dict[str, Any] = {"status": "target_not_found", "customer_name": name}
        if suggestions:
            result["suggestions"] = suggestions
        return None, result
    relation_fields_present = any("addUserId" in item or "addUserIds" in item for item in exact)
    mine = [item for item in exact if item.get("addUserId") == user_id or user_id in (item.get("addUserIds") or [])]
    candidates = mine if relation_fields_present else exact
    unique: dict[str, dict[str, Any]] = {}
    for item in candidates:
        external_id = item.get("externalUserid")
        if external_id:
            unique.setdefault(str(external_id), item)
    if len(unique) == 1:
        external_id, item = next(iter(unique.items()))
        return external_id, {"name": item.get("name"), "remark": item.get("remark")}
    if not unique:
        return None, {"status": "target_not_found", "customer_name": name, "reason": "当前员工与该客户没有可见的添加关系"}
    return None, {
        "status": "ambiguous",
        "customer_name": name,
        "candidate_count": len(unique),
        "candidates": [{"name": item.get("name"), "remark": item.get("remark")} for item in unique.values()],
    }


def message_text(record: dict[str, Any]) -> tuple[str, str | None]:
    content = record.get("content")
    if isinstance(content, str) and content.strip():
        return content.strip(), None
    text = record.get("text")
    if isinstance(text, dict) and isinstance(text.get("content"), str) and text["content"].strip():
        return text["content"].strip(), None
    audio_text = record.get("audioText")
    if isinstance(audio_text, str) and audio_text.strip():
        return audio_text.strip(), None
    for key in (str(record.get("msgtype") or ""), "file", "info", "link", "doc", "weapp"):
        detail = record.get(key)
        if not isinstance(detail, dict):
            continue
        filename = detail.get("filename")
        for field in ("title", "description", "content", "filename"):
            value = detail.get(field)
            if isinstance(value, str) and value.strip():
                return value.strip(), str(filename) if filename else None
    return "", None


def message_direction(record: dict[str, Any], current_user_id: str) -> str:
    """判断单条消息的说话方向。

    权威字段是 `is_from_ext`：true=客户发往员工，false=员工发往客户。
    该字段缺失时，回落到 `fromInfo` 的**身份类型**判断，而不是“是否等于当前操作者”——
    团队 / 多员工场景下，发送者可能是其他员工，绝不能因为不是当前操作者就当成客户。
    """
    external_sender = record.get("is_from_ext")
    if isinstance(external_sender, bool):
        return "customer_to_employee" if external_sender else "employee_to_customer"
    if isinstance(external_sender, int) and external_sender in (0, 1):
        return "customer_to_employee" if external_sender == 1 else "employee_to_customer"
    # is_from_ext 缺失：用 fromInfo 的身份类型兜底，避免把团队其他员工误判为客户
    sender_info = record.get("fromInfo")
    if isinstance(sender_info, dict):
        # 客户（外部联系人）的 fromInfo 必然带 externalUserid / sassCustomerId
        if sender_info.get("externalUserid") or sender_info.get("sassCustomerId"):
            return "customer_to_employee"
        uid = sender_info.get("userId")
        if uid not in (None, ""):
            # 外部联系人 id 通常以 wo 开头；内部员工 id 不是
            if str(uid).lower().startswith("wo"):
                return "customer_to_employee"
            # 其他内部员工：明确是员工，不是客户
            return "employee_to_customer"
    return "unknown"


def normalize_message(record: dict[str, Any], current_user_id: str) -> dict[str, Any]:
    """保留接口全部原始字段，仅附加方向、文件名校验与展示时间，不重命名原始字段。"""
    content, filename = message_text(record)
    timestamp = record.get("msgtime")
    try:
        display_time = datetime.fromtimestamp(int(timestamp) / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OSError):
        display_time = None
    result = dict(record)
    result["direction"] = message_direction(record, current_user_id)
    result["filename"] = filename if filename else None
    result["display_time"] = display_time
    return result


def latest_message(session: ConversationClient, customer_id: str, staff_id: str, lookback_days: int) -> tuple[dict[str, Any] | None, int, int]:
    end_ms = int(datetime.now(BEIJING).timestamp() * 1000)
    oldest_ms = end_ms - lookback_days * DAY_MS
    current_end = end_ms
    while current_end > oldest_ms:
        current_start = max(oldest_ms, current_end - WINDOW_DAYS * DAY_MS + 1)
        params = {
            "startTime": current_start,
            "endTime": current_end,
            "customerIds": [customer_id],
            "staffList": [staff_id],
            "conversationTypeList": [2],
            "pageSize": 1,
        }
        response = session.search(params).get("response", {})
        if not isinstance(response, dict) or not isinstance(response.get("records", []), list):
            raise ValueError("会话查询响应缺少 records 数组")
        if response["records"]:
            record = response["records"][0]
            if not isinstance(record, dict) or not any(key in record for key in ("msgid", "msgtime", "msgtype", "content", "text")):
                return {"conversation_id_only": True, "record": record}, current_start, end_ms
            return record, current_start, end_ms
        current_end = current_start - 1
    return None, oldest_ms, end_ms


def latest_across_customers(session: ConversationClient, customer_ids: list[str], staff_id: str, lookback_days: int) -> dict[str, Any] | None:
    """在给定客户范围内查找时间最新的一条单聊消息（不区分客户）。

    按 90 天窗口从近到远滑动；一旦在最近窗口内找到任意消息，即认为已拿到全局最新
    （更早窗口的消息必然更旧），直接返回，避免无谓翻页。
    """
    end_ms = int(datetime.now(BEIJING).timestamp() * 1000)
    oldest_ms = end_ms - lookback_days * DAY_MS
    current_end = end_ms
    best: dict[str, Any] | None = None
    best_time: int | None = None
    while current_end > oldest_ms:
        current_start = max(oldest_ms, current_end - WINDOW_DAYS * DAY_MS + 1)
        for chunk in (customer_ids[i:i + 200] for i in range(0, len(customer_ids), 200)):
            params = {
                "startTime": current_start,
                "endTime": current_end,
                "customerIds": chunk,
                "staffList": [staff_id],
                "conversationTypeList": [2],
                "pageSize": 1,
            }
            response = session.search(params).get("response", {})
            if not isinstance(response, dict) or not isinstance(response.get("records", []), list):
                raise ValueError("会话查询响应缺少 records 数组")
            if response["records"]:
                record = response["records"][0]
                if not isinstance(record, dict):
                    continue
                raw_time = record.get("msgtime")
                if best_time is None or (isinstance(raw_time, (int, float)) and raw_time > best_time):
                    best = record
                    best_time = raw_time
        if best is not None:
            return best
        current_end = current_start - 1
    return best


def customer_label(record: dict[str, Any], id_to_name: dict[str, Any]) -> dict[str, Any] | None:
    """尽力从消息记录中识别所属客户名称。"""
    for key in ("externalUserid", "customerId", "externalUserID"):
        value = record.get(key)
        if value and str(value) in id_to_name:
            return {"name": id_to_name[str(value)]}
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="查询当前员工与企微客户最新一条单聊；不指定客户时自动查全部客户中的最新一条")
    parser.add_argument("--customer-name", default="", help="客户名称或备注；留空则自动查当前员工全部客户中的最新一条")
    parser.add_argument("--lookback-days", type=int, default=730, help="最多向前查找天数，默认 730")
    args = parser.parse_args()
    if args.lookback_days < 1:
        parser.error("lookback-days 必须大于 0")
    try:
        session = ConversationClient()
        identity = IdentityManager(session.client, session.client.user_id).get_identity()
        user_id = str(identity.get("user_id") or session.client.user_id or "")
        team_enum = str(identity.get("team_enum") or "MINE")

        customer_name = args.customer_name.strip()
        if session.search_mode == "metadata":
            end_ms = int(datetime.now(BEIJING).timestamp() * 1000)
            oldest_ms = end_ms - args.lookback_days * DAY_MS
            current_end = end_ms
            while current_end > oldest_ms:
                current_start = max(oldest_ms, current_end - WINDOW_DAYS * DAY_MS + 1)
                params = {"startTime": current_start, "endTime": current_end, "staffList": [user_id], "conversationTypeList": [2, 3], "pageSize": 1}
                if customer_name:
                    params["customerName"] = customer_name
                response = session.search(params).get("response", {})
                records = response.get("records") if isinstance(response, dict) else None
                if not isinstance(records, list):
                    raise ValueError("专区会话查询响应缺少 records 数组")
                if records:
                    output({"success": True, "status": "metadata", "customer": {"name": customer_name} if customer_name else None, "record": normalize_metadata(records[0]), "capability": "metadata_only", "searched_start": datetime.fromtimestamp(current_start / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S"), "searched_end": datetime.fromtimestamp(end_ms / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S")})
                    return 0
                current_end = current_start - 1
            output({"success": True, "status": "empty", "customer": {"name": customer_name} if customer_name else None, "capability": "metadata_only", "searched_start": datetime.fromtimestamp(oldest_ms / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S"), "searched_end": datetime.fromtimestamp(end_ms / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S")})
            return 0

        if customer_name:
            records = search_all_customers(session, customer_name, team_enum, add_user_ids=[user_id] if user_id else None)
            customer_id, match = select_customer(records, customer_name, user_id)
            if not customer_id:
                output({"success": True, **match})
                return 0
            record, searched_start, searched_end = latest_message(session, customer_id, user_id, args.lookback_days)
            range_data = {
                "searched_start": datetime.fromtimestamp(searched_start / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S"),
                "searched_end": datetime.fromtimestamp(searched_end / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S"),
            }
            if record is None:
                output({"success": True, "status": "empty", "customer": match, **range_data})
            elif record.get("conversation_id_only"):
                item = record.get("record")
                conversation_id = item if isinstance(item, (str, int)) else next((item.get(key) for key in ("conversationId", "conversation_id", "chatId", "chat_id", "id") if isinstance(item, dict) and item.get(key)), None)
                output({"success": True, "status": "conversation_ids", "customer": match, "conversation_id": conversation_id, **range_data})
            else:
                output({"success": True, "status": "found", "customer": match, "message": normalize_message(record, user_id), **range_data})
            return 0

        # 未指定客户：枚举当前员工（本账号）全部客户，跨客户取最新一条。
        # 关键：必须按 addUserIds 收窄到当前员工，否则 TEAM 模式下会枚举全团队客户导致超时。
        customers = search_all_customers(session, "", team_enum, add_user_ids=[user_id] if user_id else None)
        id_to_name: dict[str, Any] = {}
        external_ids: list[str] = []
        for item in customers:
            if not isinstance(item, dict):
                continue
            eid = item.get("externalUserid")
            if eid and str(eid) not in id_to_name:
                id_to_name[str(eid)] = item.get("remark") or item.get("name") or str(eid)
                external_ids.append(eid)
        if not external_ids:
            output({"success": True, "status": "no_customers", "message": "未找到当前员工关联的企微客户"})
            return 0
        end_ms = int(datetime.now(BEIJING).timestamp() * 1000)
        oldest_ms = end_ms - args.lookback_days * DAY_MS
        range_data = {
            "searched_start": datetime.fromtimestamp(oldest_ms / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S"),
            "searched_end": datetime.fromtimestamp(end_ms / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S"),
        }
        record = latest_across_customers(session, external_ids, user_id, args.lookback_days)
        if record is None:
            output({"success": True, "status": "empty", "customer_count": len(external_ids), **range_data})
        else:
            label = customer_label(record, id_to_name)
            output({"success": True, "status": "found", "customer": label, "customer_count": len(external_ids), "message": normalize_message(record, user_id), **range_data})
        return 0
    except (SCRMError, ValueError, OSError) as exc:
        output({"success": False, "status": "error", "message": str(exc)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
