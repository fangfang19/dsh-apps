#!/usr/bin/env python3
"""为分批语义分析建立可恢复的分析单元、结果检查点和完成清单。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from result_schema import generic_result_error


SCHEMA_VERSION = 1


def private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass


def atomic_json(path: Path, value: Any) -> None:
    private_dir(path.parent)
    handle, temp_name = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as output:
            json.dump(value, output, ensure_ascii=False, indent=2)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def packet_messages(packet: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(packet.get("messages"), list):
        return [item for item in packet["messages"] if isinstance(item, dict)]
    fields = packet.get("message_fields")
    rows = packet.get("message_rows")
    if not isinstance(fields, list) or not isinstance(rows, list):
        return []
    return [dict(zip(fields, row)) for row in rows if isinstance(row, list)]


def read_packets(path: Path) -> Iterable[dict[str, Any]]:
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            item = json.loads(line)
            if not isinstance(item, dict):
                raise ValueError(f"第 {line_number} 行不是 JSON 对象")
            yield item


def add_unit(units: dict[str, dict[str, Any]], unit_id: str, name: str | None, conversation_id: str, message_ids: set[str]) -> None:
    unit = units.setdefault(unit_id, {"unit_id": unit_id, "name": name, "source_conversation_ids": [], "message_ids": set()})
    if not unit.get("name") and name:
        unit["name"] = name
    if conversation_id not in unit["source_conversation_ids"]:
        unit["source_conversation_ids"].append(conversation_id)
    unit["message_ids"].update(message_ids)


def build_units(path: Path, dimension: str) -> list[dict[str, Any]]:
    units: dict[str, dict[str, Any]] = {}
    seen_conversations: set[str] = set()
    for packet in read_packets(path):
        conversation_id = str(packet.get("conversation_id") or "")
        if not conversation_id:
            continue
        conversation_type = str(packet.get("conversation_type") or "")
        conversation_name = packet.get("conversation_name")
        messages = packet_messages(packet)
        message_ids = {str(message.get("message_id")) for message in messages if message.get("message_id") not in (None, "")}
        if dimension in {"conversation", "group"}:
            if dimension == "group" and conversation_type != "group":
                continue
            if conversation_id not in seen_conversations:
                add_unit(units, conversation_id, str(conversation_name) if conversation_name else None, conversation_id, message_ids)
                seen_conversations.add(conversation_id)
            else:
                add_unit(units, conversation_id, str(conversation_name) if conversation_name else None, conversation_id, message_ids)
            continue
        identity_key = "customer_id" if dimension == "customer" else "staff_id"
        target_role = "customer" if dimension == "customer" else "employee"
        target_name_key = "customer_name" if dimension == "customer" else "staff_name"
        names: dict[str, str] = {}
        ids: set[str] = set()
        for message in messages:
            identity = message.get(identity_key)
            if identity in (None, ""):
                continue
            identity = str(identity)
            ids.add(identity)
            if message.get(target_name_key):
                names.setdefault(identity, str(message[target_name_key]))
            if message.get("role") == target_role and message.get("sender"):
                names.setdefault(identity, str(message["sender"]))
        for identity in ids:
            relevant_ids = {
                str(message.get("message_id")) for message in messages
                if message.get(identity_key) not in (None, "") and str(message.get(identity_key)) == identity and message.get("message_id") not in (None, "")
            }
            add_unit(units, identity, names.get(identity), conversation_id, relevant_ids)
    result = []
    for unit in units.values():
        message_count = len(unit.pop("message_ids"))
        unit["message_count"] = message_count
        unit["source_conversation_ids"].sort()
        result.append(unit)
    return sorted(result, key=lambda item: (-int(item["message_count"]), item["unit_id"]))


def load_progress(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if value.get("schema_version") != SCHEMA_VERSION or not isinstance(value.get("units"), list):
        raise ValueError("分析进度文件格式不受支持")
    return value


def result_path(progress_path: Path, unit_id: str) -> Path:
    name = hashlib.sha256(unit_id.encode()).hexdigest() + ".json"
    return progress_path.parent / "analysis-results" / name


def command_init(args: argparse.Namespace) -> int:
    packets = Path(args.packets).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    progress_path = output_dir / "analysis-progress.json"
    if not packets.exists():
        raise ValueError("分析包不存在")
    digest = file_digest(packets)
    selected = None
    unit_filter_digest = None
    if args.unit_ids_file:
        selected = json.loads(Path(args.unit_ids_file).expanduser().resolve().read_text(encoding="utf-8"))
        if not isinstance(selected, list) or not all(isinstance(item, str) for item in selected):
            raise ValueError("--unit-ids-file 必须是字符串 ID 数组")
        unit_filter_digest = hashlib.sha256(json.dumps(sorted(selected), ensure_ascii=False).encode()).hexdigest()
    if progress_path.exists():
        progress = load_progress(progress_path)
        if progress.get("packets_sha256") != digest or progress.get("dimension") != args.dimension or progress.get("unit_filter_sha256") != unit_filter_digest or progress.get("result_schema", "generic") != args.result_schema:
            raise ValueError("输出目录已有其他分析范围的进度；请更换目录")
        print(json.dumps({"success": True, "resumed": True, "progress_file": str(progress_path), "total_units": len(progress["units"])}, ensure_ascii=False))
        return 0
    units = build_units(packets, args.dimension)
    if selected is not None:
        selected_set = set(selected)
        units = [unit for unit in units if unit["unit_id"] in selected_set]
        missing = selected_set - {unit["unit_id"] for unit in units}
        if missing:
            raise ValueError("分析包中缺少指定分析单元：" + ", ".join(sorted(missing)[:20]))
    progress = {
        "schema_version": SCHEMA_VERSION,
        "dimension": args.dimension,
        "packets_file": str(packets),
        "packets_sha256": digest,
        "unit_filter_sha256": unit_filter_digest,
        "result_schema": args.result_schema,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "complete": False,
        "units": [{**unit, "status": "pending", "result_file": None} for unit in units],
    }
    atomic_json(progress_path, progress)
    print(json.dumps({"success": True, "resumed": False, "progress_file": str(progress_path), "total_units": len(units)}, ensure_ascii=False))
    return 0


def read_result_items(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        values = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        parsed = json.loads(text)
        values = parsed if isinstance(parsed, list) else [parsed]
    if not all(isinstance(item, dict) for item in values):
        raise ValueError("结果文件必须是 JSON 对象、对象数组或 JSONL")
    return values


def command_put_batch(args: argparse.Namespace) -> int:
    progress_path = Path(args.progress).expanduser().resolve()
    progress = load_progress(progress_path)
    units = {unit["unit_id"]: unit for unit in progress["units"]}
    values = read_result_items(Path(args.results_file).expanduser().resolve())
    updated = []
    for result in values:
        unit_id = str(result.get("unit_id") or "")
        if unit_id not in units:
            raise ValueError(f"结果包含未知分析单元：{unit_id or '<empty>'}")
        if progress.get("result_schema", "generic") == "generic":
            problem = generic_result_error(result)
            if problem:
                raise ValueError(f"分析单元 {unit_id or '<empty>'} 结果格式无效：{problem}")
        target = result_path(progress_path, unit_id)
        atomic_json(target, result)
        units[unit_id]["status"] = "completed"
        units[unit_id]["result_file"] = str(target)
        updated.append(unit_id)
    progress["complete"] = all(unit["status"] == "completed" for unit in progress["units"])
    atomic_json(progress_path, progress)
    print(json.dumps({"success": True, "updated_units": updated, "complete": progress["complete"]}, ensure_ascii=False))
    return 0


def progress_summary(progress: dict[str, Any]) -> dict[str, Any]:
    pending = [unit["unit_id"] for unit in progress["units"] if unit["status"] != "completed"]
    return {
        "dimension": progress["dimension"],
        "total_units": len(progress["units"]),
        "completed_units": len(progress["units"]) - len(pending),
        "pending_units": len(pending),
        "next_pending_unit_ids": pending[:20],
        "complete": not pending,
    }


def coverage_record(summary: dict[str, Any]) -> dict[str, Any]:
    """覆盖度硬校验记录：未覆盖单元不得下全称结论。

    coverage_ok=False 时，最终结论必须显式标注「已分析 X/Y 单元」，
    且不得使用「全部 / 整体 / 没有风险」等全称表述。
    """
    total = int(summary["total_units"])
    completed = int(summary["completed_units"])
    return {
        "completed_units": completed,
        "total_units": total,
        "coverage_pct": round(completed / total * 100, 1) if total else 100.0,
        "partial": total > completed,
        "pending_units": int(summary["pending_units"]),
        "coverage_ok": total == completed,
    }


def command_status(args: argparse.Namespace) -> int:
    progress = load_progress(Path(args.progress).expanduser().resolve())
    print(json.dumps(progress_summary(progress), ensure_ascii=False))
    return 0


def command_coverage(args: argparse.Namespace) -> int:
    """读取进度并输出覆盖度记录（不改变进度）。"""
    progress = load_progress(Path(args.progress).expanduser().resolve())
    coverage = coverage_record(progress_summary(progress))
    print(json.dumps({"success": True, "coverage": coverage}, ensure_ascii=False))
    return 0


def command_finalize(args: argparse.Namespace) -> int:
    progress_path = Path(args.progress).expanduser().resolve()
    progress = load_progress(progress_path)
    summary = progress_summary(progress)
    coverage = coverage_record(summary)
    # 覆盖度硬门槛：默认不允许带缺口收尾；只有显式 --allow-partial 才放行，
    # 且放行时结论必须携带 coverage（由上层据 coverage_ok=False 强制标注「已分析 X/Y」）。
    if not coverage["coverage_ok"] and not args.allow_partial:
        raise ValueError(
            f"仍有 {summary['pending_units']} 个分析单元未完成（覆盖 {coverage['completed_units']}/{coverage['total_units']}）；"
            f"请先分析完剩余单元，或确认接受部分覆盖后显式使用 --allow-partial"
        )
    output_path = progress_path.parent / "analysis-results.jsonl"
    private_dir(output_path.parent)
    handle, temp_name = tempfile.mkstemp(prefix=output_path.name + ".", dir=str(output_path.parent))
    written = 0
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as output:
            for unit in progress["units"]:
                if unit["status"] != "completed":
                    continue
                result = json.loads(Path(unit["result_file"]).read_text(encoding="utf-8"))
                output.write(json.dumps(result, ensure_ascii=False) + "\n")
                written += 1
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, output_path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
    progress["complete"] = summary["pending_units"] == 0
    progress["finalized_at"] = datetime.now(timezone.utc).isoformat()
    progress["results_file"] = str(output_path)
    atomic_json(progress_path, progress)
    # 覆盖度记录落盘：后续结论/看板必须引用它，不得手填覆盖数字。
    coverage_path = progress_path.parent / "analysis-coverage.json"
    atomic_json(coverage_path, {"schema_version": SCHEMA_VERSION, **coverage})
    print(json.dumps({"success": True, "results_file": str(output_path), "written_units": written, "partial": coverage["partial"], "coverage": coverage}, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="管理分批语义分析的断点与结果")
    subparsers = parser.add_subparsers(dest="command", required=True)
    init = subparsers.add_parser("init")
    init.add_argument("--packets", required=True)
    init.add_argument("--output-dir", required=True)
    init.add_argument("--dimension", choices=("conversation", "group", "customer", "employee"), required=True)
    init.add_argument("--unit-ids-file")
    init.add_argument("--result-schema", choices=("generic", "template"), default="generic")
    init.set_defaults(handler=command_init)
    put_batch = subparsers.add_parser("put-batch")
    put_batch.add_argument("--progress", required=True)
    put_batch.add_argument("--results-file", required=True)
    put_batch.set_defaults(handler=command_put_batch)
    status = subparsers.add_parser("status")
    status.add_argument("--progress", required=True)
    status.set_defaults(handler=command_status)
    coverage = subparsers.add_parser("coverage")
    coverage.add_argument("--progress", required=True)
    coverage.set_defaults(handler=command_coverage)
    finalize = subparsers.add_parser("finalize")
    finalize.add_argument("--progress", required=True)
    finalize.add_argument("--allow-partial", action="store_true")
    finalize.set_defaults(handler=command_finalize)
    args = parser.parse_args()
    try:
        return args.handler(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(str(exc), file=os.sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
