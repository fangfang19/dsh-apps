#!/usr/bin/env python3
"""执行会话分析模板：固定统计、分析单元、语义检查点与结果合并。"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from analysis_checkpoint import atomic_json, file_digest, load_progress, packet_messages, private_dir
from result_schema import evidence_error, nonempty


TEMPLATE_SCHEMA_VERSION = 1
RUN_SCHEMA_VERSION = 2
TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"


def clean_text(value: Any) -> Any:
    """把只含空白的文本归一为空串。

    模板要求每个语义字段都出现（缺字段会被判为校验失败），所以「本次没有该结论」
    只能靠空值表达。若把「   」这类空白原样写进 final-results，它会以「填空壳」
    的形式进入看板，看起来像漏填，与「空组件省略而非补空」的约定相悖。
    """
    return "" if isinstance(value, str) and not value.strip() else value
SUPPORTED_METRICS = {
    "message_count", "conversation_count", "source_message_count",
    "customer_message_count", "employee_message_count", "robot_message_count",
    "customer_participant_count", "employee_participant_count", "participant_count",
    "active_days", "first_active_time", "last_active_time", "message_type_distribution",
    "employee_active_days", "employee_first_active_time", "employee_last_active_time",
    "employee_message_type_distribution", "single_conversation_count", "group_conversation_count",
    "single_chat_reply_metrics",
}
SUPPORTED_DATA_MODES = {"messages", "metadata"}
SUPPORTED_EVIDENCE_MODES = {"shared", "per_field"}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_semantic_fields(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise ValueError("semantic_fields 必须是数组")
    result = []
    for field in value:
        if isinstance(field, str) and field:
            result.append({"name": field, "description": field, "evidence_required": False})
        elif isinstance(field, dict) and isinstance(field.get("name"), str) and field["name"]:
            result.append({"name": field["name"], "description": str(field.get("description") or field["name"]), "evidence_required": bool(field.get("evidence_required"))})
        else:
            raise ValueError("semantic_fields 每项必须是字段名或包含 name 的对象")
    names = [field["name"] for field in result]
    if len(names) != len(set(names)):
        raise ValueError("semantic_fields 存在重复字段")
    return result


def load_template(reference: str) -> dict[str, Any]:
    path = Path(reference).expanduser()
    if not path.exists():
        path = TEMPLATE_DIR / (reference if reference.endswith(".json") else reference + ".json")
    if not path.exists():
        raise ValueError(f"未找到分析模板：{reference}")
    template = load_json(path.resolve())
    if not isinstance(template, dict) or template.get("schema_version") != TEMPLATE_SCHEMA_VERSION:
        raise ValueError("模板格式不受支持")
    if not isinstance(template.get("name"), str) or not template["name"]:
        raise ValueError("模板缺少 name")
    if not isinstance(template.get("display_name"), str) or not template["display_name"]:
        raise ValueError("模板缺少 display_name")
    if template.get("dimension") not in {"conversation", "group", "customer", "employee"}:
        raise ValueError("模板 dimension 不受支持")
    conversation_types = template.get("conversation_types", [])
    if not isinstance(conversation_types, list) or not all(item in {"single", "group"} for item in conversation_types):
        raise ValueError("模板 conversation_types 只能包含 single 或 group")
    metrics = template.get("metrics")
    if not isinstance(metrics, list) or not all(isinstance(item, str) for item in metrics):
        raise ValueError("模板 metrics 必须是字符串数组")
    unsupported = set(metrics) - SUPPORTED_METRICS
    if unsupported:
        raise ValueError("模板包含不支持的统计指标：" + ", ".join(sorted(unsupported)))
    data_modes = template.get("data_modes", ["messages"])
    if not isinstance(data_modes, list) or not data_modes or not set(data_modes) <= SUPPORTED_DATA_MODES:
        raise ValueError("模板 data_modes 只能包含 messages 或 metadata")
    template["data_modes"] = data_modes
    evidence_mode = template.get("evidence_mode", "shared")
    if evidence_mode not in SUPPORTED_EVIDENCE_MODES:
        raise ValueError("模板 evidence_mode 只能是 shared 或 per_field")
    template["evidence_mode"] = evidence_mode
    template["semantic_fields"] = normalize_semantic_fields(template.get("semantic_fields", []))
    if "metadata" in data_modes and template["semantic_fields"]:
        raise ValueError("metadata 模板不能包含语义分析字段")
    template["template_file"] = str(path.resolve())
    return template


def message_key(message: dict[str, Any]) -> str:
    if message.get("message_id") not in (None, ""):
        return str(message["message_id"])
    source = json.dumps([message.get("time"), message.get("sender_id"), message.get("role"), message.get("content")], ensure_ascii=False)
    return hashlib.sha256(source.encode()).hexdigest()


def load_conversations(path: Path, allowed_types: set[str]) -> dict[str, dict[str, Any]]:
    conversations: dict[str, dict[str, Any]] = {}
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            packet = json.loads(line)
            if not isinstance(packet, dict):
                raise ValueError(f"分析包第 {line_number} 行不是对象")
            conversation_type = str(packet.get("conversation_type") or "")
            if allowed_types and conversation_type not in allowed_types:
                continue
            conversation_id = str(packet.get("conversation_id") or "")
            if not conversation_id:
                continue
            conversation = conversations.setdefault(conversation_id, {
                "conversation_id": conversation_id,
                "conversation_type": conversation_type,
                "conversation_name": packet.get("conversation_name"),
                "group_scope_status": packet.get("group_scope_status"),
                "participants": {},
                "messages": {},
            })
            if not conversation.get("conversation_name") and packet.get("conversation_name"):
                conversation["conversation_name"] = packet["conversation_name"]
            for participant in packet.get("participants") or []:
                if not isinstance(participant, dict):
                    continue
                key = (str(participant.get("role") or "unknown"), str(participant.get("id") or participant.get("name") or "unknown"))
                conversation["participants"][key] = participant
            for message in packet_messages(packet):
                conversation["messages"][message_key(message)] = message
    for conversation in conversations.values():
        conversation["messages"] = sorted(conversation["messages"].values(), key=lambda item: (str(item.get("time") or ""), str(item.get("message_id") or "")))
        conversation["participants"] = list(conversation["participants"].values())
    return conversations


def load_metadata_conversations(path: Path, allowed_types: set[str]) -> tuple[dict[str, dict[str, Any]], int]:
    conversations: dict[str, dict[str, Any]] = {}
    input_count = 0
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            item = json.loads(line)
            if not isinstance(item, dict):
                raise ValueError(f"元数据第 {line_number} 行不是对象")
            if item.get("content_available") is not False:
                raise ValueError(f"元数据第 {line_number} 行缺少 content_available=false")
            conversation_id = str(item.get("conversation_id") or "")
            conversation_type = str(item.get("conversation_type") or "")
            if not conversation_id or conversation_type not in {"single", "group"}:
                continue
            if allowed_types and conversation_type not in allowed_types:
                continue
            input_count += 1
            conversation = conversations.setdefault(conversation_id, {
                "conversation_id": conversation_id,
                "conversation_type": conversation_type,
                "conversation_name": None,
                "group_scope_status": None,
                "participants": [],
                "messages": {},
            })
            conversation["messages"][message_key(item)] = item
    for conversation in conversations.values():
        conversation["messages"] = sorted(conversation["messages"].values(), key=lambda item: (str(item.get("time") or ""), str(item.get("message_id") or "")))
    return conversations, input_count


def build_metadata_employee_units(conversations: dict[str, dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    units: dict[str, dict[str, Any]] = {}
    unattributed_customer_records = 0
    for conversation in conversations.values():
        employee_names = {
            str(message.get("sender_id")): str(message.get("sender") or message.get("sender_id"))
            for message in conversation["messages"]
            if message.get("role") == "employee" and message.get("sender_id") not in (None, "")
        }
        if not employee_names:
            unattributed_customer_records += sum(1 for message in conversation["messages"] if message.get("role") == "customer")
            continue
        for employee_id, employee_name in employee_names.items():
            unit = units.setdefault(employee_id, {
                "unit_id": employee_id, "unit_name": employee_name, "source_conversation_ids": [],
                "messages_by_key": {}, "source_message_count": 0, "group_scope_status": None,
                "attribution_scope": "员工发送记录直接归属；仅当会话中唯一识别到一名员工时，客户发送记录才归属给该员工",
            })
            unit["source_conversation_ids"].append(conversation["conversation_id"])
            unit["source_message_count"] += len(conversation["messages"])
            for message in conversation["messages"]:
                direct = message.get("role") == "employee" and str(message.get("sender_id") or "") == employee_id
                unambiguous_customer = message.get("role") == "customer" and len(employee_names) == 1
                if direct or unambiguous_customer:
                    unit["messages_by_key"][message_key(message)] = message
        if len(employee_names) > 1:
            unattributed_customer_records += sum(1 for message in conversation["messages"] if message.get("role") == "customer")
    result = []
    for unit in units.values():
        unit["messages"] = sorted(unit.pop("messages_by_key").values(), key=lambda item: (str(item.get("time") or ""), str(item.get("message_id") or "")))
        unit["source_conversation_ids"] = sorted(set(unit["source_conversation_ids"]))
        result.append(unit)
    return sorted(result, key=lambda item: (-len(item["messages"]), item["unit_id"])), unattributed_customer_records


def unit_name_from_messages(messages: list[dict[str, Any]], dimension: str, unit_id: str) -> str | None:
    name_key = "customer_name" if dimension == "customer" else "staff_name"
    role = "customer" if dimension == "customer" else "employee"
    for message in messages:
        if str(message.get(f"{dimension if dimension == 'customer' else 'staff'}_id") or "") == unit_id and message.get(name_key):
            return str(message[name_key])
        if str(message.get("sender_id") or "") == unit_id and message.get("role") == role and message.get("sender"):
            return str(message["sender"])
    return None


def build_template_units(conversations: dict[str, dict[str, Any]], dimension: str) -> list[dict[str, Any]]:
    units: dict[str, dict[str, Any]] = {}
    if dimension in {"conversation", "group"}:
        for conversation in conversations.values():
            if dimension == "group" and conversation["conversation_type"] != "group":
                continue
            units[conversation["conversation_id"]] = {
                "unit_id": conversation["conversation_id"],
                "unit_name": conversation.get("conversation_name"),
                "source_conversation_ids": [conversation["conversation_id"]],
                "messages": list(conversation["messages"]),
                "source_message_count": len(conversation["messages"]),
                "group_scope_status": conversation.get("group_scope_status"),
            }
    else:
        identity_key = "customer_id" if dimension == "customer" else "staff_id"
        for conversation in conversations.values():
            identities = {str(message[identity_key]) for message in conversation["messages"] if message.get(identity_key) not in (None, "")}
            for identity in identities:
                unit = units.setdefault(identity, {"unit_id": identity, "unit_name": None, "source_conversation_ids": [], "messages_by_key": {}, "source_message_count": 0, "group_scope_status": None})
                if conversation["conversation_id"] not in unit["source_conversation_ids"]:
                    unit["source_conversation_ids"].append(conversation["conversation_id"])
                    unit["source_message_count"] += len(conversation["messages"])
                relevant = [message for message in conversation["messages"] if str(message.get(identity_key) or "") == identity]
                for message in relevant:
                    unit["messages_by_key"][message_key(message)] = message
                if not unit["unit_name"]:
                    unit["unit_name"] = unit_name_from_messages(conversation["messages"], dimension, identity)
        for unit in units.values():
            unit["messages"] = sorted(unit.pop("messages_by_key").values(), key=lambda item: (str(item.get("time") or ""), str(item.get("message_id") or "")))
            unit["source_conversation_ids"].sort()
    return sorted(units.values(), key=lambda item: (-len(item["messages"]), item["unit_id"]))


def parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None


def reply_metrics(unit: dict[str, Any], conversations: dict[str, dict[str, Any]]) -> dict[str, Any]:
    delays: list[float] = []
    customer_turns = replied_turns = no_reply = 0
    for conversation_id in unit["source_conversation_ids"]:
        conversation = conversations[conversation_id]
        if conversation["conversation_type"] != "single":
            continue
        pending: datetime | None = None
        for message in conversation["messages"]:
            timestamp = parse_time(message.get("time"))
            if message.get("role") == "customer" and pending is None:
                pending = timestamp
                customer_turns += 1
            elif message.get("role") == "employee" and pending is not None:
                if timestamp is not None:
                    delays.append(max(0.0, (timestamp - pending).total_seconds()))
                replied_turns += 1
                pending = None
        if pending is not None:
            no_reply += 1
    ordered = sorted(delays)
    p90 = ordered[max(0, int(len(ordered) * 0.9 + 0.999999) - 1)] if ordered else None
    return {
        "scope": "仅统计当前时间范围内客户消息轮次到下一条员工消息的间隔；不等同于服务质量或最终未回复",
        "customer_turn_count": customer_turns,
        "employee_replied_turn_count": replied_turns,
        "no_employee_reply_in_range_count": no_reply,
        "first_reply_seconds": round(ordered[0], 2) if ordered else None,
        "median_reply_seconds": round(statistics.median(delays), 2) if delays else None,
        "avg_reply_seconds": round(statistics.mean(delays), 2) if delays else None,
        "max_reply_seconds": round(ordered[-1], 2) if ordered else None,
        "p90_reply_seconds": round(p90, 2) if p90 is not None else None,
    }


def calculate_metrics(unit: dict[str, Any], metric_names: list[str], conversations: dict[str, dict[str, Any]]) -> dict[str, Any]:
    messages = unit["messages"]
    times = [parse_time(message.get("time")) for message in messages]
    valid_times = sorted(time for time in times if time is not None)
    roles = Counter(str(message.get("role") or "unknown") for message in messages)
    employee_times = sorted(time for message, time in zip(messages, times) if message.get("role") == "employee" and time is not None)
    employee_types = Counter(str(message.get("message_type") or "unknown") for message in messages if message.get("role") == "employee")
    conversation_types = Counter(str(conversations[cid].get("conversation_type") or "unknown") for cid in unit["source_conversation_ids"] if cid in conversations)
    participant_keys = {(str(message.get("role") or "unknown"), str(message.get("sender_id") or message.get("sender") or "unknown")) for message in messages}
    values: dict[str, Any] = {}
    for name in metric_names:
        if name == "message_count": values[name] = len(messages)
        elif name == "conversation_count": values[name] = len(unit["source_conversation_ids"])
        elif name == "source_message_count": values[name] = int(unit["source_message_count"])
        elif name == "customer_message_count": values[name] = roles.get("customer", 0)
        elif name == "employee_message_count": values[name] = roles.get("employee", 0)
        elif name == "robot_message_count": values[name] = roles.get("robot", 0)
        elif name == "customer_participant_count": values[name] = sum(1 for role, _ in participant_keys if role == "customer")
        elif name == "employee_participant_count": values[name] = sum(1 for role, _ in participant_keys if role == "employee")
        elif name == "participant_count": values[name] = len(participant_keys)
        elif name == "active_days": values[name] = len({time.date().isoformat() for time in valid_times})
        elif name == "first_active_time": values[name] = valid_times[0].strftime("%Y-%m-%d %H:%M:%S") if valid_times else None
        elif name == "last_active_time": values[name] = valid_times[-1].strftime("%Y-%m-%d %H:%M:%S") if valid_times else None
        elif name == "message_type_distribution": values[name] = dict(sorted(Counter(str(message.get("message_type") or "unknown") for message in messages).items()))
        elif name == "employee_active_days": values[name] = len({time.date().isoformat() for time in employee_times})
        elif name == "employee_first_active_time": values[name] = employee_times[0].strftime("%Y-%m-%d %H:%M:%S") if employee_times else None
        elif name == "employee_last_active_time": values[name] = employee_times[-1].strftime("%Y-%m-%d %H:%M:%S") if employee_times else None
        elif name == "employee_message_type_distribution": values[name] = dict(sorted(employee_types.items()))
        elif name == "single_conversation_count": values[name] = conversation_types.get("single", 0)
        elif name == "group_conversation_count": values[name] = conversation_types.get("group", 0)
        elif name == "single_chat_reply_metrics": values[name] = reply_metrics(unit, conversations)
        else: raise ValueError(f"不支持的统计指标：{name}")
    return values


def parse_override(value: str | None, label: str) -> Any:
    if value is None:
        return None
    try:
        return json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} 必须是 JSON：{exc}") from exc


def template_fingerprint(template: dict[str, Any], source: Path, data_mode: str) -> str:
    payload = {key: value for key, value in template.items() if key != "template_file"}
    payload["source_file"] = str(source)
    payload["source_sha256"] = file_digest(source)
    payload["data_mode"] = data_mode
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def write_jsonl(path: Path, values: list[dict[str, Any]]) -> None:
    private_dir(path.parent)
    path.write_text("".join(json.dumps(value, ensure_ascii=False) + "\n" for value in values), encoding="utf-8")
    try: path.chmod(0o600)
    except OSError: pass


def command_list(_: argparse.Namespace) -> int:
    templates = []
    for path in sorted(TEMPLATE_DIR.glob("*.json")):
        template = load_template(str(path))
        templates.append({key: template.get(key) for key in ("name", "display_name", "description", "dimension", "metrics")})
        templates[-1]["semantic_fields"] = [field["name"] for field in template["semantic_fields"]]
    print(json.dumps(templates, ensure_ascii=False, indent=2))
    return 0


def command_describe(args: argparse.Namespace) -> int:
    print(json.dumps(load_template(args.template), ensure_ascii=False, indent=2))
    return 0


def command_prepare(args: argparse.Namespace) -> int:
    packets_value = getattr(args, "packets", None)
    metadata_value = getattr(args, "metadata_records", None)
    if bool(packets_value) == bool(metadata_value):
        raise ValueError("必须且只能提供 --packets 或 --metadata-records")
    data_mode = "messages" if packets_value else "metadata"
    source = Path(packets_value or metadata_value).expanduser().resolve()
    run_dir = Path(args.output_dir).expanduser().resolve()
    if not source.exists(): raise ValueError("分析数据文件不存在")
    template = load_template(args.template)
    if data_mode not in template["data_modes"]:
        raise ValueError(f"模板 {template['name']} 不支持 {data_mode} 数据")
    if args.dimension: template["dimension"] = args.dimension
    metrics_override = parse_override(args.metrics_json, "--metrics-json")
    if metrics_override is not None:
        if not isinstance(metrics_override, list) or not all(isinstance(item, str) for item in metrics_override): raise ValueError("--metrics-json 必须是字符串数组")
        unsupported = set(metrics_override) - SUPPORTED_METRICS
        if unsupported: raise ValueError("包含不支持的指标：" + ", ".join(sorted(unsupported)))
        template["metrics"] = metrics_override
    semantic_override = parse_override(args.semantic_fields_json, "--semantic-fields-json")
    if semantic_override is not None: template["semantic_fields"] = normalize_semantic_fields(semantic_override)
    allowed_types = set(str(item) for item in template.get("conversation_types") or [])
    metadata_input_count = unattributed_customer_records = 0
    if data_mode == "metadata":
        if template["dimension"] != "employee":
            raise ValueError("metadata 数据目前只支持员工维度确定性模板")
        conversations, metadata_input_count = load_metadata_conversations(source, allowed_types)
        units, unattributed_customer_records = build_metadata_employee_units(conversations)
    else:
        conversations = load_conversations(source, allowed_types)
        units = build_template_units(conversations, template["dimension"])
    prepared = []
    for unit in units:
        metrics = calculate_metrics(unit, template["metrics"], conversations)
        prepared.append({
            "unit_id": unit["unit_id"], "unit_name": unit.get("unit_name"), "dimension": template["dimension"],
            "source_conversation_ids": unit["source_conversation_ids"], "source_message_count": unit["source_message_count"],
            "group_scope_status": unit.get("group_scope_status"), "metrics": metrics,
            "attribution_scope": unit.get("attribution_scope") or ("单聊保留双方消息；群聊按消息中明确的客户或员工稳定ID归属" if template["dimension"] in {"customer", "employee"} else "完整会话"),
        })
    private_dir(run_dir)
    fingerprint = template_fingerprint(template, source, data_mode)
    run_path = run_dir / "template-run.json"
    if run_path.exists():
        existing = load_json(run_path)
        if existing.get("fingerprint") != fingerprint: raise ValueError("输出目录已有另一模板或数据范围的运行记录，请更换目录")
    unit_ids = [unit["unit_id"] for unit in prepared]
    atomic_json(run_dir / "unit-ids.json", unit_ids)
    write_jsonl(run_dir / "template-units.jsonl", prepared)
    output_contract = {"evidence_mode": template["evidence_mode"], "per_field_shape": {"value": "字段结论", "evidence": "支持该字段的证据数组"} if template["evidence_mode"] == "per_field" else None}
    semantic_input = [{"unit_id": unit["unit_id"], "unit_name": unit["unit_name"], "source_conversation_ids": unit["source_conversation_ids"], "metrics": unit["metrics"], "semantic_fields": template["semantic_fields"], "output_contract": output_contract} for unit in prepared]
    write_jsonl(run_dir / "semantic-input.jsonl", semantic_input)
    aggregate = {
        "unit_count": len(prepared),
        "attributed_message_count": sum(len(unit["messages"]) for unit in units),
        "source_conversation_count": len({cid for unit in prepared for cid in unit["source_conversation_ids"]}),
        "data_mode": data_mode,
        "input_record_count": metadata_input_count if data_mode == "metadata" else None,
        "unattributed_customer_record_count": unattributed_customer_records if data_mode == "metadata" else None,
    }
    atomic_json(run_dir / "statistics.json", aggregate)
    run = {"schema_version": RUN_SCHEMA_VERSION, "fingerprint": fingerprint, "template": template, "data_mode": data_mode, "source_file": str(source), "packets_file": str(source) if data_mode == "messages" else None, "unit_count": len(prepared), "semantic_required": bool(template["semantic_fields"]), "files": {"units": str(run_dir / "template-units.jsonl"), "semantic_input": str(run_dir / "semantic-input.jsonl"), "statistics": str(run_dir / "statistics.json")}}
    atomic_json(run_path, run)
    if template["semantic_fields"]:
        command = [sys.executable, str(Path(__file__).resolve().parent / "analysis_checkpoint.py"), "init", "--packets", str(source), "--output-dir", str(run_dir), "--dimension", template["dimension"], "--unit-ids-file", str(run_dir / "unit-ids.json"), "--result-schema", "template"]
        subprocess.run(command, check=True, capture_output=True, text=True)
    print(json.dumps({"success": True, "template": template["name"], "dimension": template["dimension"], "unit_count": len(prepared), "semantic_required": bool(template["semantic_fields"]), "run_file": str(run_path)}, ensure_ascii=False))
    return 0


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def command_merge(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).expanduser().resolve()
    run = load_json(run_dir / "template-run.json")
    units = read_jsonl(Path(run["files"]["units"]))
    fields = run["template"]["semantic_fields"]
    evidence_mode = run["template"].get("evidence_mode", "shared")
    semantic_results: dict[str, dict[str, Any]] = {}
    if fields:
        progress = load_progress(run_dir / "analysis-progress.json")
        pending = [unit for unit in progress["units"] if unit["status"] != "completed"]
        if pending and not args.allow_partial: raise ValueError(f"仍有 {len(pending)} 个分析单元未完成")
        for unit in progress["units"]:
            if unit["status"] == "completed": semantic_results[unit["unit_id"]] = load_json(Path(unit["result_file"]))
    rows = []
    errors = []
    for unit in units:
        result = semantic_results.get(unit["unit_id"], {})
        if fields and not result:
            if args.allow_partial: continue
            errors.append(f"{unit['unit_id']}: 缺少语义分析结果")
            continue
        for field in fields:
            if field["name"] not in result:
                errors.append(f"{unit['unit_id']}: 缺少字段 {field['name']}")
                continue
            if evidence_mode == "per_field":
                field_result = result.get(field["name"])
                if not isinstance(field_result, dict) or "value" not in field_result:
                    errors.append(f"{unit['unit_id']}: {field['name']} 必须包含 value 和 evidence")
                    continue
                if field.get("evidence_required") and nonempty(field_result.get("value")):
                    problem = evidence_error(field_result.get("evidence"))
                    if problem:
                        errors.append(f"{unit['unit_id']}: {field['name']} 的 {problem}")
            elif field.get("evidence_required") and nonempty(result.get(field["name"])):
                problem = evidence_error(result.get("evidence"))
                if problem:
                    errors.append(f"{unit['unit_id']}: {field['name']} 的 {problem}")
        row = {"unit_id": unit["unit_id"], "unit_name": unit.get("unit_name"), "dimension": unit["dimension"], **unit["metrics"]}
        for field in fields:
            value = result.get(field["name"])
            if evidence_mode == "per_field" and isinstance(value, dict):
                row[field["name"]] = clean_text(value.get("value"))
                row[field["name"] + "_evidence"] = value.get("evidence") or []
            else:
                row[field["name"]] = clean_text(value)
        row["source_conversation_ids"] = unit["source_conversation_ids"]
        row["group_scope_status"] = unit.get("group_scope_status")
        row["attribution_scope"] = unit.get("attribution_scope")
        rows.append(row)
    if errors: raise ValueError("结果校验失败：\n" + "\n".join(errors[:50]))
    output = run_dir / "final-results.jsonl"
    write_jsonl(output, rows)
    validation = {"success": True, "expected_units": len(units), "written_units": len(rows), "unique_unit_ids": len({row["unit_id"] for row in rows}), "partial": len(rows) != len(units), "missing_required_fields": 0}
    atomic_json(run_dir / "validation.json", validation)
    print(json.dumps({**validation, "results_file": str(output)}, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="执行可复用的会话分析模板")
    subparsers = parser.add_subparsers(dest="command", required=True)
    listing = subparsers.add_parser("list"); listing.set_defaults(handler=command_list)
    describe = subparsers.add_parser("describe"); describe.add_argument("--template", required=True); describe.set_defaults(handler=command_describe)
    prepare = subparsers.add_parser("prepare")
    prepare.add_argument("--template", required=True)
    source_group = prepare.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--packets")
    source_group.add_argument("--metadata-records")
    prepare.add_argument("--output-dir", required=True)
    prepare.add_argument("--dimension", choices=("conversation", "group", "customer", "employee"))
    prepare.add_argument("--metrics-json"); prepare.add_argument("--semantic-fields-json")
    prepare.set_defaults(handler=command_prepare)
    merge = subparsers.add_parser("merge"); merge.add_argument("--run-dir", required=True); merge.add_argument("--allow-partial", action="store_true"); merge.set_defaults(handler=command_merge)
    args = parser.parse_args()
    try:
        return args.handler(args)
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
