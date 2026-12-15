#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从接口原始记录推导语义视图（role / sender / staff / customer / 时间 / 会话键）。

职责边界：
- 输入是接口原样返回的消息记录（msgid/seq/msgtime/from/tolist/roomid/msgtype/content/fromInfo/tolistInfo 等）；
- 输出是分析链路需要的语义字段，字段名与旧 normalize 输出保持一致，避免分析脚本大面积改动；
- 推导是只读映射，不修改原始记录；角色判定依据接口原始字段（is_rb / is_from_ext / fromInfo.sassCustomerId），
  不依赖加工字段，避免「接收人被误判为员工」等问题；
- 会话键 conversation_id 仍按原始 roomid / from / tolist 计算，与导出分组一致。
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

BEIJING = timezone(timedelta(hours=8))
ROLE_ROBOT = "robot"
ROLE_CUSTOMER = "customer"
ROLE_EMPLOYEE = "employee"


def _bj_time(ms: Any) -> str | None:
    try:
        return datetime.fromtimestamp(int(ms) / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OSError):
        return None


def _first_recipient_info(record: dict[str, Any]) -> dict[str, Any]:
    recipients = record.get("tolistInfo")
    if isinstance(recipients, list) and recipients and isinstance(recipients[0], dict):
        return recipients[0]
    return {}


def _recipient_infos(record: dict[str, Any]) -> list[dict[str, Any]]:
    recipients = record.get("tolistInfo")
    if not isinstance(recipients, list):
        return []
    return [item for item in recipients if isinstance(item, dict)]


def sender_role(record: dict[str, Any]) -> str:
    """发送方角色：优先机器人，其次按 is_from_ext 与 fromInfo 客户字段判定。"""
    if record.get("is_rb"):
        return ROLE_ROBOT
    if record.get("is_from_ext"):
        return ROLE_CUSTOMER
    sender_info = record.get("fromInfo") if isinstance(record.get("fromInfo"), dict) else {}
    if sender_info.get("externalUserid") or sender_info.get("sassCustomerId"):
        return ROLE_CUSTOMER
    return ROLE_EMPLOYEE


def _participant_id(info: dict[str, Any], role: str, fallback: str) -> tuple[str, str]:
    fields = ("sassCustomerId", "externalUserid", "userId") if role == ROLE_CUSTOMER else ("userId",)
    for field in fields:
        if info.get(field) not in (None, ""):
            return str(info[field]), field
    return fallback, "archive_id"


def is_group(record: dict[str, Any]) -> bool:
    return bool(record.get("roomid") or record.get("is_grp"))


def conversation_id(record: dict[str, Any]) -> str:
    """会话键：群聊 room:xxx；单聊 single:员工:客户（沿用旧 normalize 口径，保证分组一致）。"""
    if record.get("roomid"):
        return "room:" + str(record["roomid"])
    sender_info = record.get("fromInfo") if isinstance(record.get("fromInfo"), dict) else {}
    recipient_info = _first_recipient_info(record)
    sender_self_id = str(record.get("from") or record.get("fromName") or "unknown")
    recipient_self_id = str(record.get("tolist") or record.get("tolistName") or "unknown")
    if record.get("is_from_ext"):
        staff = _participant_id(recipient_info, ROLE_EMPLOYEE, recipient_self_id)[0]
        external = _participant_id(sender_info, ROLE_CUSTOMER, sender_self_id)[0]
    else:
        staff = _participant_id(sender_info, ROLE_EMPLOYEE, sender_self_id)[0]
        external = _participant_id(recipient_info, ROLE_CUSTOMER, recipient_self_id)[0]
    return "single:" + staff + ":" + external


def derive(record: dict[str, Any]) -> dict[str, Any]:
    """把接口原始记录映射为语义字段视图（不改动原始记录）。"""
    timestamp = record.get("msgtime")
    role = sender_role(record)
    is_group_value = is_group(record)
    sender_info = record.get("fromInfo") if isinstance(record.get("fromInfo"), dict) else {}
    sender_fallback = str(record.get("from") or record.get("fromName") or "unknown")
    sender_id, sender_id_source = _participant_id(sender_info, role, sender_fallback)
    sender_name = record.get("fromName") or record.get("from")

    recipient_details: list[dict[str, Any]] = []
    for index, info in enumerate(_recipient_infos(record)):
        # 接收人角色判定：
        # 1. 单聊按会话方向修正——发送方是员工则接收人必为客户，发送方是客户则接收人必为员工；
        #    客户未绑定 sassCustomerId 时不能因字段缺失误判为 employee。
        # 2. 群聊按字段判定——带客户字段（sassCustomerId / externalUserid）视为客户，
        #    企微外部联系人 id 以 wo 开头也视为客户；其余按 userId 视为员工。
        if not is_group_value:
            recipient_role = ROLE_CUSTOMER if role == ROLE_EMPLOYEE else ROLE_EMPLOYEE
        elif any(info.get(key) not in (None, "") for key in ("sassCustomerId", "externalUserid")):
            recipient_role = ROLE_CUSTOMER
        elif str(info.get("userId") or "").lower().startswith("wo"):
            recipient_role = ROLE_CUSTOMER
        else:
            recipient_role = ROLE_EMPLOYEE
        fallback = str(info.get("userId") or info.get("sassCustomerId") or info.get("externalUserid") or f"recipient:{index}")
        recipient_id, recipient_id_source = _participant_id(info, recipient_role, fallback)
        recipient_details.append({
            "id": recipient_id,
            "id_source": recipient_id_source,
            "role": recipient_role,
            "name": info.get("userName"),
        })

    recipients = record.get("tolistName")
    if not recipients and isinstance(record.get("tolistInfo"), list):
        recipients = "、".join(str(x.get("userName") or x.get("userId") or x.get("sassCustomerId") or "") for x in record["tolistInfo"] if isinstance(x, dict))

    staff_id = sender_id if role == ROLE_EMPLOYEE else None
    customer_id = sender_id if role == ROLE_CUSTOMER else None
    staff_name = sender_name if role == ROLE_EMPLOYEE else None
    customer_name = sender_name if role == ROLE_CUSTOMER else None
    if not is_group_value:
        if role == ROLE_CUSTOMER:
            employee_recipient = next((item for item in recipient_details if item["role"] == ROLE_EMPLOYEE), None)
            staff_id = employee_recipient["id"] if employee_recipient else _participant_id(_first_recipient_info(record), ROLE_EMPLOYEE, str(record.get("tolist") or record.get("tolistName") or "unknown"))[0]
            staff_name = employee_recipient.get("name") if employee_recipient else record.get("tolistName")
        elif role == ROLE_EMPLOYEE:
            customer_recipient = next((item for item in recipient_details if item["role"] == ROLE_CUSTOMER), None)
            customer_id = customer_recipient["id"] if customer_recipient else _participant_id(_first_recipient_info(record), ROLE_CUSTOMER, str(record.get("tolist") or record.get("tolistName") or "unknown"))[0]
            customer_name = customer_recipient.get("name") if customer_recipient else record.get("tolistName")

    if is_group_value:
        room_name = record.get("roomName")
        room_id = str(record.get("roomid") or "")
        if room_name:
            display_name = str(room_name)
        elif room_id:
            display_name = "群聊·" + room_id[-8:]
        else:
            display_name = "客户群"
    else:
        display_name = (record.get("fromName") or record.get("from")) if role == ROLE_CUSTOMER else (record.get("tolistName") or recipients or str(record.get("tolist") or ""))

    content = record.get("content")
    if not isinstance(content, str) or not content.strip():
        content = ""
    return {
        "conversation_id": conversation_id(record),
        "conversation_type": "group" if is_group_value else "single",
        "conversation_name": display_name,
        "message_id": record.get("msgid"),
        "seq": record.get("seq"),
        "time": _bj_time(timestamp),
        "timestamp": timestamp,
        "role": role,
        "sender_id": sender_id,
        "sender_id_source": sender_id_source,
        "staff_id": staff_id,
        "staff_name": staff_name,
        "customer_id": customer_id,
        "customer_name": customer_name,
        "sender": sender_name,
        "recipients": recipients,
        "recipient_identities": recipient_details,
        "message_type": record.get("msgtype"),
        "content": content,
    }


def derive_all(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """批量推导；保持输入顺序。"""
    return [derive(record) for record in records]
