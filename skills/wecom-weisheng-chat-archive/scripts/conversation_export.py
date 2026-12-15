#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分页导出客户会话，并为分析准备会话包；支持专区 ID 模式和断点续查。"""
from __future__ import annotations

import argparse, hashlib, json, sqlite3, sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from scrm_sdk import SCRMCommandError, create_session
from utils import SCRMError
from record_derive import derive, derive_all

PAGE_SIZE = 200
EXPORT_SCHEMA_VERSION = 3
BEIJING = timezone(timedelta(hours=8))
MESSAGE_KEYS = {"msgid", "msgtime", "msgtype", "from", "tolist", "tolistInfo", "roomid", "seq", "content", "text"}
METADATA_KEYS = {"sendTime", "senderType", "receiverInfoList", "relationId", "chatType", "sendInfo"}
ID_KEYS = ("conversationId", "conversation_id", "chatId", "chat_id", "id")


def private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try: path.chmod(0o700)
    except OSError: pass


def private_write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
    try: path.chmod(0o600)
    except OSError: pass


def private_json(path: Path, value: Any) -> None:
    private_write(path, json.dumps(value, ensure_ascii=False, indent=2))


def content_of(record: dict[str, Any]) -> str:
    if isinstance(record.get("content"), str) and record["content"].strip(): return record["content"].strip()
    if isinstance(record.get("text"), dict) and isinstance(record["text"].get("content"), str): return record["text"]["content"].strip()
    if isinstance(record.get("audioText"), str) and record["audioText"].strip(): return record["audioText"].strip()
    detail = record.get(str(record.get("msgtype") or ""))
    if isinstance(detail, dict):
        for key in ("title", "content", "description", "filename"):
            if isinstance(detail.get(key), str) and detail[key].strip(): return detail[key].strip()
    return ""


def first_recipient_info(record: dict[str, Any]) -> dict[str, Any]:
    recipients = record.get("tolistInfo")
    if isinstance(recipients, list) and recipients and isinstance(recipients[0], dict):
        return recipients[0]
    return {}


def recipient_infos(record: dict[str, Any]) -> list[dict[str, Any]]:
    recipients = record.get("tolistInfo")
    if not isinstance(recipients, list):
        return []
    return [item for item in recipients if isinstance(item, dict)]


def first_recipient_self_id(record: dict[str, Any]) -> str:
    recipients = record.get("tolist")
    if isinstance(recipients, list) and recipients:
        return str(recipients[0])
    if recipients not in (None, ""):
        return str(recipients)
    return str(record.get("tolistName") or "unknown")


def participant_id(info: dict[str, Any], fields: tuple[str, ...], fallback: str) -> str:
    for field in fields:
        if info.get(field) not in (None, ""):
            return str(info[field])
    return fallback


def participant_identity(info: dict[str, Any], role: str, fallback: str) -> tuple[str, str]:
    fields = ("sassCustomerId", "externalUserid", "userId") if role == "customer" else ("userId",)
    for field in fields:
        if info.get(field) not in (None, ""):
            return str(info[field]), field
    return fallback, "archive_id"


def conversation_id(record: dict[str, Any]) -> str:
    if record.get("roomid"): return "room:" + str(record["roomid"])
    sender_info = record.get("fromInfo") if isinstance(record.get("fromInfo"), dict) else {}
    recipient_info = first_recipient_info(record)
    sender_self_id = str(record.get("from") or record.get("fromName") or "unknown")
    recipient_self_id = first_recipient_self_id(record)
    if record.get("is_from_ext"):
        staff = participant_id(recipient_info, ("userId",), recipient_self_id)
        external = participant_id(sender_info, ("sassCustomerId", "externalUserid", "userId"), sender_self_id)
    else:
        staff = participant_id(sender_info, ("userId",), sender_self_id)
        external = participant_id(recipient_info, ("sassCustomerId", "externalUserid", "userId"), recipient_self_id)
    return "single:" + staff + ":" + external


def normalize(record: dict[str, Any]) -> dict[str, Any]:
    timestamp = record.get("msgtime")
    try: display_time = datetime.fromtimestamp(int(timestamp) / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OSError): display_time = None
    if record.get("is_rb"):
        role = "robot"
    elif record.get("is_from_ext"):
        role = "customer"
    else:
        # is_from_ext 为 false 或缺失时，外部联系人的 fromInfo 带 externalUserid / sassCustomerId；
        # 不能因此把客户误判为员工，也不能把其他内部员工误判为客户。
        _sender_info = record.get("fromInfo") if isinstance(record.get("fromInfo"), dict) else {}
        role = "customer" if (_sender_info.get("externalUserid") or _sender_info.get("sassCustomerId")) else "employee"
    sender_info = record.get("fromInfo") if isinstance(record.get("fromInfo"), dict) else {}
    sender_fallback = str(record.get("from") or record.get("fromName") or "unknown")
    sender_id, sender_id_source = participant_identity(sender_info, role, sender_fallback)
    recipient_details = []
    for index, info in enumerate(recipient_infos(record)):
        recipient_role = "customer" if any(info.get(key) not in (None, "") for key in ("sassCustomerId", "externalUserid")) else "employee"
        fallback = str(info.get("userId") or info.get("sassCustomerId") or info.get("externalUserid") or f"recipient:{index}")
        recipient_id, recipient_id_source = participant_identity(info, recipient_role, fallback)
        recipient_details.append({"id": recipient_id, "id_source": recipient_id_source, "role": recipient_role, "name": info.get("userName")})
    recipients = record.get("tolistName")
    if not recipients and isinstance(record.get("tolistInfo"), list):
        recipients = "、".join(str(x.get("userName") or x.get("userId") or x.get("sassCustomerId") or "") for x in record["tolistInfo"] if isinstance(x, dict))
    is_group = bool(record.get("roomid") or record.get("is_grp"))
    sender_name = record.get("fromName") or record.get("from")
    staff_id = sender_id if role == "employee" else None
    customer_id = sender_id if role == "customer" else None
    staff_name = sender_name if role == "employee" else None
    customer_name = sender_name if role == "customer" else None
    if not is_group:
        if role == "customer":
            employee_recipient = next((item for item in recipient_details if item["role"] == "employee"), None)
            staff_id = employee_recipient["id"] if employee_recipient else participant_id(first_recipient_info(record), ("userId",), first_recipient_self_id(record))
            staff_name = employee_recipient.get("name") if employee_recipient else record.get("tolistName")
        elif role == "employee":
            customer_recipient = next((item for item in recipient_details if item["role"] == "customer"), None)
            customer_id = customer_recipient["id"] if customer_recipient else participant_id(first_recipient_info(record), ("sassCustomerId", "externalUserid", "userId"), first_recipient_self_id(record))
            customer_name = customer_recipient.get("name") if customer_recipient else record.get("tolistName")
    if is_group:
        # 无名称群聊展示优化：有名用名；无名用「群聊·ID尾」便于区分多个匿名群；
        # 仍缺 roomid 时兜底「客户群」。conversation_id 保持原始 room:xxx 不变。
        room_name = record.get("roomName")
        room_id = str(record.get("roomid") or "")
        if room_name:
            display_name = str(room_name)
        elif room_id:
            display_name = "群聊·" + room_id[-8:]
        else:
            display_name = "客户群"
    else:
        display_name = (record.get("fromName") or record.get("from")) if role == "customer" else (record.get("tolistName") or recipients or first_recipient_self_id(record))
    return {"conversation_id": conversation_id(record), "conversation_type": "group" if is_group else "single", "conversation_name": display_name,
            "message_id": record.get("msgid"), "seq": record.get("seq"), "time": display_time, "timestamp": timestamp, "role": role,
            "sender_id": sender_id, "sender_id_source": sender_id_source, "staff_id": staff_id, "staff_name": staff_name,
            "customer_id": customer_id, "customer_name": customer_name,
            "sender": sender_name, "recipients": recipients, "recipient_identities": recipient_details,
            "message_type": record.get("msgtype"), "content": content_of(record)}


def normalize_metadata(record: dict[str, Any]) -> dict[str, Any]:
    timestamp = record.get("sendTime")
    try:
        display_time = datetime.fromtimestamp(int(timestamp) / 1000, BEIJING).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OSError):
        display_time = record.get("sendDate")
    sender_info = record.get("sendInfo") if isinstance(record.get("sendInfo"), dict) else {}
    receiver_infos = [item for item in (record.get("receiverInfoList") or []) if isinstance(item, dict)]
    role_map = {1: "employee", 2: "customer", 3: "robot"}
    sender_type = record.get("senderType")
    chat_type = record.get("chatType")
    conversation_id_value = record.get("relationId") or record.get("chatId") or record.get("id")
    return {
        "conversation_id": str(conversation_id_value) if conversation_id_value not in (None, "") else None,
        "conversation_type": "group" if chat_type == 2 else "single" if chat_type == 1 else "unknown",
        "message_id": record.get("msgId") or record.get("id"),
        "timestamp": timestamp,
        "time": display_time,
        "role": role_map.get(sender_type, "unknown"),
        "sender_id": record.get("senderId") or sender_info.get("chatMemberId"),
        "sender": sender_info.get("name") or record.get("senderId"),
        "recipients": [item.get("name") or item.get("chatMemberId") for item in receiver_infos],
        "recipient_roles": [role_map.get(item.get("chatMemberType"), "unknown") for item in receiver_infos],
        "message_type": record.get("msgType"),
        "content_available": False,
    }


def metadata_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    conversations = {str(item.get("relationId") or item.get("chatId") or item.get("id") or item.get("conversation_id") or "unknown") for item in records}
    senders = {str(item.get("senderId") or (item.get("sendInfo") or {}).get("chatMemberId") or item.get("sender_id") or "unknown") for item in records}
    by_hour = Counter()
    for item in records:
        value = item.get("sendTime") or item.get("time")
        if isinstance(value, (int, float)):
            by_hour[datetime.fromtimestamp(int(value) / 1000, BEIJING).strftime("%H")] += 1
        elif isinstance(value, str) and len(value) >= 13:
            by_hour[value[11:13]] += 1
    return {
        "record_count": len(records),
        "conversation_count": len(conversations),
        "sender_count": len(senders),
        "by_conversation_type": dict(Counter(str(item.get("chatType") or item.get("conversation_type") or "unknown") for item in records)),
        "by_sender_role": dict(Counter(str(item.get("senderType") or item.get("role") or "unknown") for item in records)),
        "by_message_type": dict(Counter(str(item.get("msgType") or item.get("message_type") or "unknown") for item in records)),
        "by_hour": dict(sorted(by_hour.items())),
        "content_available": False,
        "semantic_analysis_allowed": False,
    }


def participant_summary(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    participants: dict[tuple[str, str], dict[str, Any]] = {}
    for message in messages:
        role = str(message.get("role") or "unknown")
        participant_id_value = str(message.get("sender_id") or message.get("sender") or "unknown")
        key = (role, participant_id_value)
        item = participants.setdefault(key, {"role": role, "id": participant_id_value, "id_source": message.get("sender_id_source") or "unknown", "name": message.get("sender"), "message_count": 0})
        item["message_count"] += 1
        if not item.get("name") and message.get("sender"):
            item["name"] = message["sender"]
    return sorted(participants.values(), key=lambda item: (item["role"], -int(item["message_count"]), item["id"]))


def packet_scope_metadata(messages: list[dict[str, Any]]) -> dict[str, Any]:
    participants = participant_summary(messages)
    customer_count = sum(1 for item in participants if item["role"] == "customer")
    employee_count = sum(1 for item in participants if item["role"] == "employee")
    is_group = bool(messages and messages[0].get("conversation_type") == "group")
    return {
        "participants": participants,
        "customer_participant_count_in_range": customer_count,
        "employee_participant_count_in_range": employee_count,
        "group_scope_status": (
            "confirmed_customer_activity" if is_group and customer_count
            else "unconfirmed_no_customer_activity_in_range" if is_group
            else "not_applicable"
        ),
    }


def classify_record(record: Any) -> str:
    if isinstance(record, (str, int)) and str(record).strip(): return "conversation_ids"
    if not isinstance(record, dict): return "invalid"
    if record.get("content_available") is False or METADATA_KEYS.intersection(record): return "metadata"
    if MESSAGE_KEYS.intersection(record) or ({"message_id", "conversation_type", "timestamp", "role"}.intersection(record) and "content" in record): return "messages"
    if any(record.get(key) not in (None, "") for key in ID_KEYS): return "conversation_ids"
    return "invalid"


def normalize_id(record: Any) -> dict[str, Any]:
    if isinstance(record, (str, int)): return {"conversation_id": str(record)}
    for key in ID_KEYS:
        if record.get(key) not in (None, ""):
            result = {"conversation_id": str(record[key])}
            metadata = {k: v for k, v in record.items() if k != key}
            if metadata: result["metadata"] = metadata
            return result
    raise ValueError("专区模式记录缺少可识别的会话 ID")


def select_quick(messages: list[dict[str, Any]], limit: int = 80) -> list[dict[str, Any]]:
    """按时间均匀压缩会话，不根据内容猜测业务重要性。"""
    if len(messages) <= limit: return messages
    selected = set(range(2)) | set(range(max(0, len(messages) - 8), len(messages)))
    remaining = max(0, limit - len(selected))
    if remaining:
        span = max(1, len(messages) - 1)
        for slot in range(remaining):
            selected.add(round(slot * span / max(1, remaining - 1)))
    if len(selected) > limit:
        selected = set(sorted(selected)[:max(0, limit - 8)]) | set(range(len(messages) - 8, len(messages)))
    return [messages[i] for i in sorted(selected)]


def conversation_priority(messages: list[dict[str, Any]]) -> tuple[int, int, int]:
    """快速预览只按最近时间和消息量排序，不做语义评分。原始字段 msgtime 即消息时间。"""
    return (max((int(m.get("msgtime") or 0) for m in messages), default=0), len(messages), 0)


def parse_response(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict) or data.get("success") is False:
        raise ValueError("会话查询失败或响应格式无效")
    response = data.get("response", data)
    if not isinstance(response, dict) or "records" not in response or not isinstance(response["records"], list): raise ValueError("会话查询响应缺少 records 数组")
    return response


def cursor_key(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def time_segments(params: dict[str, Any], count: int) -> list[dict[str, Any]]:
    start, end = params.get("startTime"), params.get("endTime")
    if not isinstance(start, int) or not isinstance(end, int) or start >= end or count <= 1: return [dict(params)]
    span = end - start + 1
    return [dict(params, startTime=start + span * i // count, endTime=start + span * (i + 1) // count - 1) for i in range(count)]


def main() -> int:
    p = argparse.ArgumentParser(description="分页导出客户会话并生成分析包")
    p.add_argument("--biz-params", required=True); p.add_argument("--output-dir", required=True)
    p.add_argument("--mode", choices=("quick", "full"), default="full"); p.add_argument("--max-records", type=int, default=0, help="完整模式默认 0 表示不限制；快速模式可显式设置上限")
    p.add_argument("--workers", type=int, default=8, help="完整并行取数的工作线程数"); p.add_argument("--windows", type=int, default=24, help="完整模式按时间切分的时间层数量")
    p.add_argument("--max-conversations", type=int, default=200); p.add_argument("--quick-windows", type=int, default=8)
    p.add_argument("--quick-per-window", type=int, default=200); p.add_argument("--quick-full-threshold", type=int, default=1000)
    p.add_argument("--no-resume", action="store_true")
    args = p.parse_args()
    try: base_params = json.loads(args.biz_params)
    except json.JSONDecodeError as exc: p.error("--biz-params 必须是 JSON 对象: " + str(exc))
    if not isinstance(base_params, dict): p.error("--biz-params 必须是 JSON 对象")
    if not isinstance(base_params.get("startTime"), int) or not isinstance(base_params.get("endTime"), int): p.error("批量查询必须显式提供固定 startTime/endTime；用户未指定时间时应先确认")
    if args.max_records < 0 or min(args.max_conversations, args.quick_windows, args.quick_per_window, args.quick_full_threshold) < 1: p.error("max-records 不能小于 0，其余数量参数必须大于 0")

    if args.mode == "full":
        return run_full_parallel(args, base_params)

    try:
        session = create_session()
        cache_scope = session.cache_scope
    except (SCRMCommandError, SCRMError, ValueError, OSError) as exc:
        print("无法确认当前凭证作用域：" + str(exc), file=sys.stderr); return 1

    out = Path(args.output_dir).expanduser().resolve(); private_dir(out)
    raw_path, packets_path, progress_path = out / "records.jsonl", out / "conversation-packets.jsonl", out / "progress.json"
    fp_data = {"export_schema_version": EXPORT_SCHEMA_VERSION, "params": base_params, "cache_scope": cache_scope, "mode": args.mode, "max_records": args.max_records, "quick_windows": args.quick_windows, "quick_per_window": args.quick_per_window, "quick_full_threshold": args.quick_full_threshold}
    fp = hashlib.sha256(json.dumps(fp_data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    progress = {"fingerprint": fp, "completed_segments": [], "active_segment": None, "cursor": None, "segment_fetched": 0, "page_count": 0, "total_hits_by_segment": {}, "preflight_total": None, "effective_quick_windows": None, "adaptive_full": False, "data_mode": None, "sampled_by_quick": False, "stopped_by_limit": False, "complete": False}
    if progress_path.exists() and not args.no_resume:
        try: saved = json.loads(progress_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc: print("无法读取续查进度：" + str(exc), file=sys.stderr); return 1
        if saved.get("fingerprint") != fp: print("输出目录已有另一查询的进度；请换目录或使用 --no-resume", file=sys.stderr); return 1
        progress.update(saved)
    else: private_write(raw_path, "")

    if args.mode == "quick" and progress.get("effective_quick_windows") is None:
        try:
            preflight = parse_response(session.search(dict(base_params, pageSize=1)))
            progress["page_count"] = int(progress["page_count"]) + 1
            total = preflight.get("total_hits")
            progress["preflight_total"] = int(total) if total is not None else None
            explicit_empty = total is None and not preflight["records"] and preflight.get("next_cursor") is None
            metadata_mode = getattr(session, "search_mode", None) == "metadata"
            # The zone endpoint is already a lightweight metadata index. One
            # cursor walk is faster and more complete than eight time slices.
            progress["adaptive_full"] = explicit_empty or metadata_mode or (total is not None and int(total) <= args.quick_full_threshold)
            progress["effective_quick_windows"] = 1 if progress["adaptive_full"] else args.quick_windows
            private_json(progress_path, progress)
        except (SCRMCommandError, SCRMError, ValueError, OSError) as exc:
            print("会话预检失败：" + str(exc), file=sys.stderr); return 1
    effective_windows = int(progress.get("effective_quick_windows") or args.quick_windows)
    segments = time_segments(base_params, effective_windows) if args.mode == "quick" else [dict(base_params)]
    quick_record_limit = (args.max_records or args.quick_full_threshold) if progress.get("adaptive_full") else args.quick_per_window

    seen, ids, metadata_items = set(), {}, {}
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    data_mode = progress.get("data_mode")
    if raw_path.exists():
        try:
            for line in raw_path.read_text(encoding="utf-8").splitlines():
                item = json.loads(line); kind = classify_record(item)
                if kind == "messages":
                    derived = derive(item)
                    key = str(item.get("msgid") or json.dumps(derived, ensure_ascii=False, sort_keys=True))
                    seen.add(key); groups[derived["conversation_id"]].append(item)
                elif kind == "conversation_ids": ids[item["conversation_id"]] = item
                elif kind == "metadata": metadata_items[record_key(item)] = item
        except (OSError, json.JSONDecodeError, KeyError) as exc: print("已有导出文件损坏，无法安全续查：" + str(exc), file=sys.stderr); return 1

    completed = set(int(x) for x in progress.get("completed_segments", [])); stopped, sampled = False, False
    private_json(progress_path, progress)
    try:
        session = session or (create_session() if len(completed) < len(segments) else None)
        with raw_path.open("a", encoding="utf-8") as raw:
            try: raw_path.chmod(0o600)
            except OSError: pass
            for index, segment in enumerate(segments):
                if index in completed: continue
                resuming = progress.get("active_segment") == index
                cursor = progress.get("cursor") if resuming else None
                seen_cursors = {cursor_key(cursor)} if cursor is not None else set()
                segment_fetched = int(progress.get("segment_fetched", 0)) if resuming else 0
                while True:
                    params = dict(segment, pageSize=PAGE_SIZE)
                    if cursor is not None: params["cursor"] = cursor
                    response = parse_response(session.search(params)); progress["page_count"] = int(progress["page_count"]) + 1
                    if str(index) not in progress["total_hits_by_segment"] and response.get("total_hits") is not None: progress["total_hits_by_segment"][str(index)] = int(response["total_hits"])
                    records, window_stop = response["records"], False
                    for record in records:
                        if args.mode == "quick" and segment_fetched >= quick_record_limit:
                            window_stop = sampled = progress["sampled_by_quick"] = True; break
                        kind = classify_record(record)
                        if kind == "invalid": raise ValueError("响应包含无法识别的记录，已停止以避免误判")
                        if data_mode and data_mode != kind: raise ValueError("同一次响应混合了会话原文和会话 ID，已停止以避免错误分析")
                        data_mode = progress["data_mode"] = kind; segment_fetched += 1
                        if kind == "messages":
                            derived = derive(record)
                            key = str(record.get("msgid") or json.dumps(derived, ensure_ascii=False, sort_keys=True))
                            if key in seen: continue
                            seen.add(key); groups[derived["conversation_id"]].append(record)
                        elif kind == "conversation_ids":
                            key = str(record.get("conversationId") or record.get("conversation_id") or record.get("chatId") or record.get("id") or json.dumps(record, ensure_ascii=False, sort_keys=True))
                            if key in ids: continue
                            ids[key] = record
                        else:
                            key = record_key(record)
                            if key in metadata_items: continue
                            metadata_items[key] = record
                        raw.write(json.dumps(record, ensure_ascii=False) + "\n")
                        if args.max_records and len(seen) + len(ids) + len(metadata_items) >= args.max_records:
                            stopped = progress["stopped_by_limit"] = True; break
                    raw.flush()
                    next_cursor = response.get("next_cursor")
                    if args.mode == "quick" and segment_fetched >= quick_record_limit:
                        segment_total = progress["total_hits_by_segment"].get(str(index))
                        if next_cursor is not None or (segment_total is not None and segment_fetched < int(segment_total)):
                            sampled = progress["sampled_by_quick"] = True
                        window_stop = True
                    # The service may cap a requested page below PAGE_SIZE.
                    # Only an absent cursor (or an explicit local stop) proves
                    # that pagination is complete.
                    done = stopped or window_stop or not records or next_cursor is None
                    if not done and cursor_key(next_cursor) in seen_cursors:
                        raise ValueError("服务端重复返回相同分页游标，已停止以避免无限循环")
                    progress.update({"active_segment": None if done else index, "cursor": None if done else next_cursor, "segment_fetched": 0 if done else segment_fetched})
                    if done: completed.add(index); progress["completed_segments"] = sorted(completed)
                    private_json(progress_path, progress)
                    print(f"已获取 {len(seen)+len(ids)+len(metadata_items)} 条，{progress['page_count']} 批，时间层 {index+1}/{len(segments)}", file=sys.stderr)
                    if done: break
                    seen_cursors.add(cursor_key(next_cursor))
                    cursor = next_cursor
                if stopped: break
    except (SCRMCommandError, SCRMError, ValueError, OSError) as exc: print("会话取数失败（已保存可续查进度）：" + str(exc), file=sys.stderr); return 1

    data_mode = data_mode or "empty"; group_items = list(groups.items())
    if data_mode == "messages":
        group_items.sort(key=lambda x: conversation_priority(x[1]), reverse=True); group_items = group_items[:args.max_conversations]
    selected_count = 0
    with packets_path.open("w", encoding="utf-8") as packet_file:
        try: packets_path.chmod(0o600)
        except OSError: pass
        for key, messages in group_items:
            derived_messages = derive_all(messages)
            derived_messages.sort(key=lambda x: (int(x.get("timestamp") or 0), int(x.get("seq") or 0)))
            selected = select_quick(derived_messages); selected_count += len(selected)
            packet_file.write(json.dumps({"conversation_id": key, "conversation_type": derived_messages[0].get("conversation_type"), "conversation_name": derived_messages[0].get("conversation_name"), "message_count": len(derived_messages), "selected_message_count": len(selected), "selection": args.mode, "start_time": derived_messages[0].get("time"), "end_time": derived_messages[-1].get("time"), **packet_scope_metadata(derived_messages), "messages": selected}, ensure_ascii=False) + "\n")
    totals = progress["total_hits_by_segment"]
    total_hits = progress.get("preflight_total")
    if total_hits is None: total_hits = sum(int(x) for x in totals.values()) if totals else None
    stopped = stopped or bool(progress.get("stopped_by_limit")); sampled = sampled or bool(progress.get("sampled_by_quick"))
    all_done = len(completed) == len(segments); complete = all_done and not stopped and not sampled
    if data_mode == "metadata":
        quick_method = "元数据接口按单一时间范围连续翻页；仅做确定性统计，不做语义筛选"
    else:
        quick_method = "总量不超过阈值，完整取数后按会话时间均匀压缩" if progress.get("adaptive_full") else "总量较大，按时间分层取样，并按最近会话与会话内时间位置做确定性压缩；未做业务语义筛选"
    summary = metadata_summary(list(metadata_items.values())) if data_mode == "metadata" else None
    if summary is not None: private_json(out / "metadata-summary.json", summary)
    manifest = {"success": True, "export_schema_version": EXPORT_SCHEMA_VERSION, "mode": args.mode, "data_mode": data_mode, "total_hits": total_hits, "fetched_records": len(seen)+len(ids)+len(metadata_items), "fetched_messages": len(seen) if data_mode == "messages" else 0, "fetched_metadata_records": len(metadata_items), "conversation_id_count": len(ids) if data_mode == "conversation_ids" else 0, "observed_conversation_count": len(groups) if data_mode == "messages" else (summary or {}).get("conversation_count"), "prepared_conversation_count": len(group_items) if data_mode == "messages" else 0, "prepared_message_count": selected_count, "page_count": progress["page_count"], "page_size": PAGE_SIZE, "stopped_by_limit": stopped, "retrieval_complete": complete, "semantic_input_complete": data_mode == "messages" and args.mode == "full" and complete, "metadata_summary_file": str(out / "metadata-summary.json") if summary is not None else None, "selection_method": quick_method if args.mode == "quick" else "完整读取并按会话逐条整理，等待分批语义分析", "time_windows": len(segments), "quick_per_window": None if progress.get("adaptive_full") or args.mode == "full" else args.quick_per_window, "adaptive_full_threshold": args.quick_full_threshold if args.mode == "quick" else None, "identity_fields": ["sender_id", "sender_id_source", "staff_id", "staff_name", "customer_id", "customer_name"], "group_scope_metadata": ["participants", "customer_participant_count_in_range", "employee_participant_count_in_range", "group_scope_status"], "records_file": str(raw_path), "packets_file": str(packets_path), "privacy": "输出含客户会话内容或会话标识，仅可保存在当前任务的受控缓存目录中。"}
    private_json(out / "manifest.json", manifest); progress["complete"] = all_done and not stopped; private_json(progress_path, progress)
    print(json.dumps(manifest, ensure_ascii=False)); return 0


# ---------------------------------------------------------------------------
# 完整模式：并行取数 + 分块打包（原 full_conversation_export.py 逻辑内联）
# ---------------------------------------------------------------------------
MAX_QUERY_SPAN_MS = 90 * 24 * 60 * 60 * 1000
PACKET_MAX_MESSAGES = 200
PACKET_MAX_CHARS = 60000
PACKET_OVERLAP_MESSAGES = 5
ANALYSIS_MESSAGE_FIELDS = (
    "message_id", "time", "role", "sender_id", "sender_id_source", "staff_id", "staff_name", "customer_id", "customer_name",
    "sender", "recipients", "message_type", "content",
)


def record_key(item: dict[str, Any]) -> str:
    """原始记录去重键：优先消息 ID，其次原始时间/发送人/内容。兼容两种模式。"""
    return str(item.get("msgid") or item.get("msgId") or item.get("message_id") or (
        item.get("seq"), item.get("msgtime") or item.get("sendTime") or item.get("timestamp"),
        item.get("from") or item.get("senderId") or item.get("sender"),
        item.get("content"),
    ))


def message_chunks(rows, *, max_messages: int = PACKET_MAX_MESSAGES, max_chars: int = PACKET_MAX_CHARS, overlap: int = PACKET_OVERLAP_MESSAGES):
    """按时间连续分块，保留少量重叠上下文，不根据消息内容筛选。"""
    buffer: list[dict[str, Any]] = []
    buffer_chars = 0
    processed = 0
    start_offset = 0
    for (payload,) in rows:
        message = json.loads(payload)
        message_chars = len(str(message.get("content") or ""))
        if buffer and (len(buffer) >= max_messages or buffer_chars + message_chars > max_chars):
            yield start_offset, buffer
            buffer = buffer[-overlap:] if overlap else []
            start_offset = processed - len(buffer)
            buffer_chars = sum(len(str(item.get("content") or "")) for item in buffer)
        buffer.append(message)
        buffer_chars += message_chars
        processed += 1
    if buffer:
        yield start_offset, buffer


def compact_message(message: dict[str, Any]) -> list[Any]:
    return [message.get(field) for field in ANALYSIS_MESSAGE_FIELDS]


def fetch_segment(index: int, params: dict[str, Any], segment_dir: Path) -> dict[str, Any]:
    data_path = segment_dir / f"{index:03d}.jsonl"
    state_path = segment_dir / f"{index:03d}.json"
    if state_path.exists() and data_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state.get("complete"):
            expected_size = state.get("file_size")
            valid = expected_size == data_path.stat().st_size if isinstance(expected_size, int) else sum(1 for _ in data_path.open(encoding="utf-8")) == int(state.get("fetched", -1))
            if valid:
                if not isinstance(expected_size, int):
                    state["file_size"] = data_path.stat().st_size
                    private_json(state_path, state)
                return {**state, "cached": True}

    private_write(data_path, "")
    session = create_session()
    cursor = None
    seen_cursors: set[str] = set()
    page_count = fetched = 0
    data_mode = None
    total_hits = None
    with data_path.open("a", encoding="utf-8") as output:
        try:
            data_path.chmod(0o600)
        except OSError:
            pass
        while True:
            request = dict(params, pageSize=PAGE_SIZE)
            if cursor is not None:
                request["cursor"] = cursor
            response = parse_response(session.search(request))
            page_count += 1
            if total_hits is None and response.get("total_hits") is not None:
                total_hits = int(response["total_hits"])
            records = response["records"]
            for record in records:
                kind = classify_record(record)
                if kind == "invalid":
                    raise ValueError("响应包含无法识别的记录")
                if data_mode and data_mode != kind:
                    raise ValueError("同一时间分片混合了会话原文和会话 ID")
                data_mode = kind
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
                fetched += 1
            output.flush()
            cursor = response.get("next_cursor")
            if not records or cursor is None:
                break
            key = cursor_key(cursor)
            if key in seen_cursors:
                raise ValueError("服务端重复返回相同分页游标，已停止以避免无限循环")
            seen_cursors.add(key)
    state = {"index": index, "complete": True, "cached": False, "fetched": fetched, "page_count": page_count, "total_hits": total_hits, "data_mode": data_mode or "empty", "file_size": data_path.stat().st_size}
    private_json(state_path, state)
    return state


def run_full_parallel(args, base_params: dict[str, Any]) -> int:
    if args.max_records < 0 or not 1 <= args.workers <= 16 or not 1 <= args.windows <= 365:
        print("max-records 不能小于 0，workers 必须为 1~16，windows 必须为 1~365", file=sys.stderr)
        return 2
    start_time, end_time = base_params.get("startTime"), base_params.get("endTime")
    if not isinstance(start_time, int) or not isinstance(end_time, int) or start_time >= end_time:
        print("完整批量分析必须提供有效的固定 startTime/endTime", file=sys.stderr)
        return 2

    try:
        scope_session = create_session()
        cache_scope = scope_session.cache_scope
    except (SCRMCommandError, SCRMError, ValueError, OSError) as exc:
        print("无法确认当前凭证作用域：" + str(exc), file=sys.stderr)
        return 1

    output_dir = Path(args.output_dir).expanduser().resolve()
    segment_dir = output_dir / "segments"
    private_dir(output_dir)
    if args.no_resume and segment_dir.exists():
        print("--no-resume 需要一个新的空输出目录，以免覆盖已有会话数据", file=sys.stderr)
        return 1
    private_dir(segment_dir)
    fingerprint_input = {"export_schema_version": EXPORT_SCHEMA_VERSION, "params": base_params, "cache_scope": cache_scope}
    fingerprint = hashlib.sha256(json.dumps(fingerprint_input, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    query_path = output_dir / "query.json"
    if query_path.exists():
        try:
            saved = json.loads(query_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            print("输出目录的 query.json 已损坏，请更换输出目录", file=sys.stderr)
            return 1
        if saved.get("fingerprint") != fingerprint:
            print("输出目录属于另一查询或凭证作用域，请更换输出目录", file=sys.stderr)
            return 1
    else:
        private_json(query_path, {"fingerprint": fingerprint, "export_schema_version": EXPORT_SCHEMA_VERSION, "params": base_params, "cache_scope": cache_scope})

    manifest_path = output_dir / "manifest.json"
    cached_manifest = None
    if manifest_path.exists():
        try:
            cached_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            cached_manifest = None
    preflight_page_count = 0
    minimum_windows = max(1, (end_time - start_time + 1 + MAX_QUERY_SPAN_MS - 1) // MAX_QUERY_SPAN_MS)
    if cached_manifest and cached_manifest.get("retrieval_complete"):
        total_hits = cached_manifest.get("total_hits")
        desired_windows = int(cached_manifest.get("time_windows") or minimum_windows)
        if args.max_records and total_hits is None and int(cached_manifest.get("fetched_records") or 0) > args.max_records:
            print(f"已缓存 {cached_manifest.get('fetched_records')} 条，超过单次上限 {args.max_records}；请拆分时间范围", file=sys.stderr)
            return 1
    elif minimum_windows > 1:
        total_hits = None
        desired_windows = max(args.windows, minimum_windows)
    else:
        try:
            preflight = parse_response(scope_session.search(dict(base_params, pageSize=1)))
            preflight_page_count = 1
            total_hits = int(preflight["total_hits"]) if preflight.get("total_hits") is not None else None
            explicit_empty = total_hits is None and not preflight["records"] and preflight.get("next_cursor") is None
            metadata_mode = getattr(scope_session, "search_mode", None) == "metadata"
            desired_windows = 1 if explicit_empty or metadata_mode or (total_hits is not None and total_hits <= 1000) else args.windows
        except (SCRMCommandError, SCRMError, ValueError, OSError) as exc:
            print("会话预检失败：" + str(exc), file=sys.stderr)
            return 1
    segments = time_segments(base_params, desired_windows)
    if args.max_records and total_hits is None:
        segment_totals: list[int] = []
        try:
            for params in segments:
                preflight = parse_response(scope_session.search(dict(params, pageSize=1)))
                preflight_page_count += 1
                if preflight.get("total_hits") is None:
                    print("接口未返回总量，无法安全执行 max-records；请缩短时间范围后重试", file=sys.stderr)
                    return 1
                segment_totals.append(int(preflight["total_hits"]))
            total_hits = sum(segment_totals)
        except (SCRMCommandError, SCRMError, ValueError, OSError) as exc:
            print("会话数量预检失败：" + str(exc), file=sys.stderr)
            return 1
    if args.max_records and total_hits is not None and total_hits > args.max_records:
        print(f"命中 {total_hits} 条，超过单次上限 {args.max_records}；请拆分时间范围后继续完整分析", file=sys.stderr)
        return 1

    states = []
    try:
        with ThreadPoolExecutor(max_workers=min(args.workers, len(segments))) as pool:
            futures = {pool.submit(fetch_segment, index, params, segment_dir): index for index, params in enumerate(segments)}
            progress_step = max(1, len(segments) // 4)
            for future in as_completed(futures):
                state = future.result()
                states.append(state)
                completed_count = len(states)
                if not state.get("cached") and (completed_count == 1 or completed_count == len(segments) or completed_count % progress_step == 0):
                    print(f"完整取数进度：{completed_count}/{len(segments)} 个时间层", file=sys.stderr)
    except (SCRMCommandError, SCRMError, ValueError, OSError, json.JSONDecodeError) as exc:
        print("完整取数失败（已完成时间层可续用）：" + str(exc), file=sys.stderr)
        return 1

    records_path = output_dir / "records.jsonl"
    packets_path = output_dir / "conversation-packets.jsonl"
    index_path = output_dir / "conversation-index.sqlite3"
    private_write(records_path, "")
    connection = sqlite3.connect(index_path)
    try:
        index_path.chmod(0o600)
    except OSError:
        pass
    connection.execute("DROP TABLE IF EXISTS messages")
    connection.execute("DROP TABLE IF EXISTS conversation_ids")
    connection.execute("DROP TABLE IF EXISTS metadata_records")
    connection.execute("CREATE TABLE messages (record_key TEXT PRIMARY KEY, conversation_id TEXT NOT NULL, timestamp INTEGER, seq INTEGER, payload TEXT NOT NULL)")
    connection.execute("CREATE INDEX messages_conversation_time ON messages(conversation_id, timestamp, seq)")
    connection.execute("CREATE TABLE conversation_ids (conversation_id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    connection.execute("CREATE TABLE metadata_records (record_key TEXT PRIMARY KEY, conversation_id TEXT, timestamp INTEGER, payload TEXT NOT NULL)")
    data_mode = None
    with records_path.open("a", encoding="utf-8") as merged:
        for index in range(len(segments)):
            with (segment_dir / f"{index:03d}.jsonl").open(encoding="utf-8") as segment_file:
                for line in segment_file:
                    item = json.loads(line)
                    kind = classify_record(item)
                    if data_mode and data_mode != kind:
                        connection.close()
                        print("不同时间层返回的数据模式不一致，已停止分析", file=sys.stderr)
                        return 1
                    data_mode = kind
                    payload = json.dumps(item, ensure_ascii=False)
                    if kind == "messages":
                        derived = derive(item)
                        cursor = connection.execute(
                            "INSERT OR IGNORE INTO messages VALUES (?, ?, ?, ?, ?)",
                            (record_key(item), derived["conversation_id"], int(item.get("msgtime") or 0), int(item.get("seq") or 0), payload),
                        )
                    elif kind == "conversation_ids":
                        cursor = connection.execute("INSERT OR IGNORE INTO conversation_ids VALUES (?, ?)", (str(item.get("conversationId") or item.get("conversation_id") or item.get("chatId") or item.get("id") or json.dumps(item, ensure_ascii=False, sort_keys=True)), payload))
                    elif kind == "metadata":
                        cursor = connection.execute("INSERT OR IGNORE INTO metadata_records VALUES (?, ?, ?, ?)", (record_key(item), str(item.get("relationId") or item.get("chatId") or item.get("id") or "unknown"), int(item.get("sendTime") or 0), payload))
                    else:
                        connection.close()
                        print("合并数据包含无法识别的记录", file=sys.stderr)
                        return 1
                    if cursor.rowcount:
                        merged.write(payload + "\n")
    connection.commit()

    prepared_messages = 0
    prepared_packet_messages = 0
    prepared_packets = 0
    observed_conversations = 0
    with packets_path.open("w", encoding="utf-8") as output:
        try:
            packets_path.chmod(0o600)
        except OSError:
            pass
        conversations = connection.execute("SELECT conversation_id, COUNT(*) FROM messages GROUP BY conversation_id ORDER BY MAX(timestamp) DESC")
        for conversation_id, message_count in conversations:
            observed_conversations += 1
            prepared_messages += int(message_count)
            rows = list(connection.execute("SELECT payload FROM messages WHERE conversation_id=? ORDER BY timestamp, seq", (conversation_id,)))
            all_messages = [derive(json.loads(payload)) for (payload,) in rows]
            scope_metadata = packet_scope_metadata(all_messages)
            for chunk_index, (start_offset, messages) in enumerate(message_chunks(iter(rows))):
                prepared_packets += 1
                prepared_packet_messages += len(messages)
                derived_chunk = derive_all([json.loads(payload) for (payload,) in rows[start_offset:start_offset + len(messages)]])
                output.write(json.dumps({
                    "conversation_id": conversation_id,
                    "conversation_type": messages[0].get("conversation_type"),
                    "conversation_name": messages[0].get("conversation_name"),
                    "message_count": int(message_count),
                    "conversation_message_count": int(message_count),
                    "chunk_index": chunk_index,
                    "message_offset_start": start_offset,
                    "packet_message_count": len(messages),
                    "selection": "full",
                    **scope_metadata,
                    "start_time": derived_chunk[0].get("time"),
                    "end_time": derived_chunk[-1].get("time"),
                    "message_fields": list(ANALYSIS_MESSAGE_FIELDS),
                    "message_rows": [compact_message(message) for message in derived_chunk],
                }, ensure_ascii=False) + "\n")

    fetched_messages = int(connection.execute("SELECT COUNT(*) FROM messages").fetchone()[0])
    fetched_metadata = int(connection.execute("SELECT COUNT(*) FROM metadata_records").fetchone()[0])
    conversation_id_count = int(connection.execute("SELECT COUNT(*) FROM conversation_ids").fetchone()[0])
    fetched = fetched_messages + fetched_metadata + conversation_id_count
    summary = None
    if data_mode == "metadata":
        summary = metadata_summary([json.loads(payload) for (payload,) in connection.execute("SELECT payload FROM metadata_records")])
        private_json(output_dir / "metadata-summary.json", summary)
    connection.close()
    if total_hits is None and all(state.get("total_hits") is not None for state in states):
        total_hits = sum(int(state["total_hits"]) for state in states)
    complete = total_hits is None or fetched >= total_hits
    manifest = {
        "success": True,
        "export_schema_version": EXPORT_SCHEMA_VERSION,
        "mode": "full",
        "data_mode": data_mode or "empty",
        "total_hits": total_hits,
        "fetched_records": fetched,
        "fetched_messages": fetched_messages,
        "fetched_metadata_records": fetched_metadata,
        "conversation_id_count": conversation_id_count,
        "observed_conversation_count": observed_conversations if data_mode == "messages" else (summary or {}).get("conversation_count"),
        "prepared_conversation_count": observed_conversations if data_mode == "messages" else 0,
        "prepared_message_count": prepared_messages,
        "prepared_packet_count": prepared_packets,
        "prepared_packet_message_count_including_overlap": prepared_packet_messages,
        "page_count": preflight_page_count + sum(int(state.get("page_count", 0)) for state in states),
        "time_windows": len(segments),
        "workers": min(args.workers, len(segments)),
        "retrieval_complete": complete,
        "semantic_input_complete": data_mode == "messages" and complete,
        "packet_format": "message_fields + message_rows",
        "identity_fields": ["sender_id", "sender_id_source", "staff_id", "staff_name", "customer_id", "customer_name"],
        "group_scope_metadata": ["participants", "customer_participant_count_in_range", "employee_participant_count_in_range", "group_scope_status"],
        "selection_method": "完整读取、去重、按会话和时间排序；超长会话仅按长度连续分块并保留相邻上下文；分析包只压缩重复字段名，未使用关键词、正则或业务评分筛选",
        "records_file": str(records_path),
        "packets_file": str(packets_path),
        "metadata_summary_file": str(output_dir / "metadata-summary.json") if summary is not None else None,
        "index_file": str(index_path),
        "privacy": "输出含客户会话内容或会话标识，仅可保存在当前任务的受控缓存目录中。",
    }
    private_json(manifest_path, manifest)
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__": raise SystemExit(main())
