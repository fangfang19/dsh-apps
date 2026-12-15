#!/usr/bin/env python3
"""执行常见客户会话查询：数量、最近记录或完整导出。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from conversation_export import classify_record, cursor_key, parse_response, time_segments
from environment import run_check_env
from scrm_sdk import create_session
from utils import STATE_DIR


CACHE_SCHEMA_VERSION = 2
RECENT_RANGE_MS = 48 * 60 * 60 * 1000
MAX_SEARCH_WINDOW_MS = 90 * 24 * 60 * 60 * 1000
# 隐式窗口（未给精确区间）的结果复用粒度：窗口上界按此取整参与缓存指纹，
# 使「最近 N 条」这类查询在短时间内重复执行可以命中缓存，又不必等到整点。
WINDOW_QUANTUM_MS = 5 * 60 * 1000
FILTERS: dict[str, dict[str, Any]] = {
    "single-chats": {"display_name": "客户单聊（会话对象维度，不限发言方）", "conversation_types": [2]},
    "group-chats": {"display_name": "客户群聊（会话对象维度，不限发言方）", "conversation_types": [3]},
    "all-chats": {"display_name": "全部聊天（单聊+群聊，不限发言方）", "conversation_types": [2, 3]},
    "all-customer-chats": {"display_name": "客户会话（客户发言）", "conversation_types": [2, 3], "sender_types": [1]},
    "keyword": {"display_name": "关键词全文检索", "conversation_types": [2, 3], "requires": "keyword"},
    "customer": {"display_name": "指定客户聊天（按ID）", "conversation_types": [2, 3], "requires": "ids"},
    "rooms": {"display_name": "指定客户群聊天（按ID）", "conversation_types": [3], "requires": "ids"},
    "staff": {"display_name": "指定员工客户会话（按ID）", "conversation_types": [2, 3], "requires": "ids"},
}

# 接口原生过滤参数（叠加在任意 filter 上，无需取 ID）：
# content=关键词全文检索（filter=keyword）；fromTypeList/msgtypeList/action 见下方通用可选参数。
FROM_TYPE_VALUES = {"customer": 1, "staff": 2, "robot": 3}
ACTION_VALUES = {"send", "recall"}


def private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass


def private_json(path: Path, value: Any) -> None:
    private_dir(path.parent)
    temporary = path.with_name(path.name + f".{os.getpid()}.tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        temporary.chmod(0o600)
    except OSError:
        pass
    os.replace(temporary, path)


def parse_ids(value: str | None) -> list[str]:
    if value is None:
        return []
    parsed = json.loads(value)
    if not isinstance(parsed, list) or not parsed or not all(isinstance(item, str) and item for item in parsed):
        raise ValueError("--ids-json 必须是非空字符串 ID 数组")
    return sorted(set(parsed))


def build_params(filter_name: str, start_ms: int, end_ms: int, *, keyword: str | None = None, keywords: list[str] | None = None, from_type: str | None = None, msgtype: str | None = None, action: str | None = None, ids: list[str] | None = None) -> dict[str, Any]:
    if filter_name not in FILTERS:
        raise ValueError("未知查询筛选：" + filter_name)
    if start_ms >= end_ms:
        raise ValueError("查询开始时间必须早于结束时间")
    spec = FILTERS[filter_name]
    params: dict[str, Any] = {"startTime": start_ms, "endTime": end_ms, "conversationTypeList": spec["conversation_types"]}
    if spec.get("requires") == "keyword":
        kw_list = [kw for kw in (keywords or []) if kw and kw.strip()]
        if kw_list:
            # 多关键词：接口只支持单关键词，params 不填 content，
            # 由 recent/count 循环各词检索后在客户端合并。
            if keyword and keyword.strip() and keyword.strip() not in kw_list:
                kw_list.append(keyword.strip())
            params["_keywords"] = kw_list
        elif not keyword or not keyword.strip():
            raise ValueError("关键词筛选必须提供 --keyword 或 --keywords")
        else:
            params["content"] = keyword.strip()
    elif spec.get("requires") == "ids":
        selected = sorted(set(ids or []))
        if not selected:
            raise ValueError(f"{spec['display_name']}必须提供 --ids-json")
        params[{"customer": "customerIds", "rooms": "roomIdList", "staff": "staffList"}[filter_name]] = selected
    if from_type is not None:
        if from_type not in FROM_TYPE_VALUES:
            raise ValueError("--from-type 可选值：" + "、".join(sorted(FROM_TYPE_VALUES)))
        params["fromTypeList"] = [FROM_TYPE_VALUES[from_type]]
    elif spec.get("sender_types"):
        # 过滤器自带的发送方默认口径（如“客户会话=客户发言”）：显式 --from-type 覆盖它。
        params["fromTypeList"] = list(spec["sender_types"])
    if msgtype is not None:
        if not msgtype.strip():
            raise ValueError("--msgtype 不能为空")
        params["msgtypeList"] = [part.strip() for part in msgtype.split(",") if part.strip()]
    if action is not None:
        if action not in ACTION_VALUES:
            raise ValueError("--action 可选值：send、recall")
        params["action"] = action
    return params


def fingerprint_window(params: dict[str, Any], window: str) -> dict[str, Any]:
    """隐式窗口按粒度取整后再算指纹，避免"每次都是新窗口"导致永远不命中缓存。

    第一次执行仍用精确到毫秒的上界（数据新鲜），只是缓存键在复用粒度内保持稳定；
    精确区间（explicit）按原样参与指纹。
    """
    if window == "explicit":
        return params
    end_ms = int(params["endTime"])
    start_ms = int(params["startTime"])
    quantized_end = end_ms - end_ms % WINDOW_QUANTUM_MS
    quantized_start = max(0, quantized_end - (end_ms - start_ms))
    return dict(params, startTime=quantized_start, endTime=quantized_end)


def query_fingerprint(scope: str, strategy: str, filter_name: str, params: dict[str, Any], *, limit: int, mode: str, max_records: int, actor: str | None = None, from_type: str | None = None, keywords: list[str] | None = None, tag: str | None = None, resolve: str | None = None) -> str:
    # actor/from_type/keywords/tag/resolve 参与指纹：接口参数相同时客户端行为不同，必须区分指纹，
    # 否则 recent/export 缓存会串结果。
    value = {"schema": CACHE_SCHEMA_VERSION, "scope": scope, "strategy": strategy, "filter": filter_name, "params": params, "limit": limit, "mode": mode, "max_records": max_records, "actor": actor, "from_type": from_type, "keywords": keywords, "tag": tag, "resolve": resolve}
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def cache_directory(scope: str, fingerprint: str, cache_root: Path) -> Path:
    return cache_root / scope[:16] / fingerprint


def default_cache_hours(end_ms: int, now_ms: int | None = None) -> int:
    current = now_ms if now_ms is not None else int(time.time() * 1000)
    return 1 if end_ms >= current - RECENT_RANGE_MS else 24 * 7


def required_files(strategy: str, run_dir: Path) -> list[Path]:
    if strategy == "count":
        return [run_dir / "count-result.json"]
    if strategy == "recent":
        return [run_dir / "recent-results.json"]
    manifest_path = run_dir / "manifest.json"
    files = [manifest_path, run_dir / "records.jsonl"]
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return files + [run_dir / "<invalid-manifest>"]
        if manifest.get("data_mode") == "messages":
            files.append(run_dir / "conversation-packets.jsonl")
    return files


def expected_result_file(strategy: str) -> str | None:
    return {"count": "count-result.json", "recent": "recent-results.json", "export": "manifest.json"}.get(strategy)


def valid_cached_result(run_dir: Path, expected_fingerprint: str, now: float | None = None) -> dict[str, Any] | None:
    try:
        metadata = json.loads((run_dir / "cache-meta.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    current = time.time() if now is None else now
    strategy = str(metadata.get("strategy"))
    if metadata.get("schema_version") != CACHE_SCHEMA_VERSION or metadata.get("fingerprint") != expected_fingerprint or not metadata.get("complete"):
        return None
    if metadata.get("result_file") != expected_result_file(strategy):
        return None
    if float(metadata.get("expires_at") or 0) <= current:
        return None
    if any(not path.is_file() for path in required_files(strategy, run_dir)):
        return None
    return metadata


def current_run(base_dir: Path) -> Path | None:
    try:
        pointer = json.loads((base_dir / "current.json").read_text(encoding="utf-8"))
        name = str(pointer["run_id"])
    except (OSError, KeyError, json.JSONDecodeError):
        return None
    candidate = (base_dir / "runs" / name).resolve()
    runs_dir = (base_dir / "runs").resolve()
    return candidate if candidate.parent == runs_dir else None


def new_run(base_dir: Path) -> Path:
    run_id = f"{int(time.time() * 1000)}-{os.getpid()}"
    run_dir = base_dir / "runs" / run_id
    private_dir(run_dir)
    private_json(base_dir / "current.json", {"run_id": run_id})
    return run_dir


def process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


@contextmanager
def query_lock(base_dir: Path, timeout_seconds: float = 30.0) -> Iterator[None]:
    private_dir(base_dir)
    lock_path = base_dir / ".lock"
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.write(descriptor, json.dumps({"pid": os.getpid(), "created_at": time.time()}).encode())
            os.close(descriptor)
            break
        except FileExistsError:
            try:
                lock = json.loads(lock_path.read_text(encoding="utf-8"))
                age = time.time() - float(lock.get("created_at") or 0)
                if age > 60 and not process_alive(int(lock.get("pid") or 0)):
                    lock_path.unlink(missing_ok=True)
                    continue
            except (OSError, ValueError, json.JSONDecodeError):
                pass
            if time.monotonic() >= deadline:
                raise ValueError("相同条件的查询正在执行，请稍后重试")
            time.sleep(0.2)
    try:
        yield
    finally:
        lock_path.unlink(missing_ok=True)


def prune_old_runs(base_dir: Path, keep: Path, retention_days: int = 30, now: float | None = None) -> int:
    if retention_days < 1:
        raise ValueError("--retention-days 必须大于 0")
    cutoff = (time.time() if now is None else now) - retention_days * 86400
    removed = 0
    runs_dir = base_dir / "runs"
    if not runs_dir.exists():
        return 0
    for path in runs_dir.iterdir():
        if path == keep or not path.is_dir():
            continue
        try:
            if path.stat().st_mtime < cutoff:
                shutil.rmtree(path)
                removed += 1
        except OSError:
            continue
    return removed


def prune_query_bases(scope_root: Path, keep: Path, retention_days: int = 30, now: float | None = None) -> int:
    if retention_days < 1:
        raise ValueError("--retention-days 必须大于 0")
    cutoff = (time.time() if now is None else now) - retention_days * 86400
    removed = 0
    if not scope_root.exists():
        return 0
    for base in scope_root.iterdir():
        if base == keep or not base.is_dir() or (base / ".lock").exists():
            continue
        accessed_at = base.stat().st_mtime
        run = current_run(base)
        if run:
            try:
                metadata = json.loads((run / "cache-meta.json").read_text(encoding="utf-8"))
                accessed_at = float(metadata.get("last_accessed_at") or metadata.get("completed_at") or metadata.get("created_at") or accessed_at)
            except (OSError, ValueError, json.JSONDecodeError):
                pass
        try:
            if accessed_at < cutoff:
                shutil.rmtree(base)
                removed += 1
        except OSError:
            continue
    return removed


def count_records(session: Any, params: dict[str, Any], keywords: list[str] | None = None) -> dict[str, Any] | None:
    span = int(params["endTime"]) - int(params["startTime"]) + 1
    segments = time_segments(params, max(1, (span + MAX_SEARCH_WINDOW_MS - 1) // MAX_SEARCH_WINDOW_MS))
    kw_list = [kw for kw in (keywords or []) if kw and kw.strip()] or ([str(params["content"])] if params.get("content") else [""])
    totals: list[int] = []
    for kw in kw_list:
        for segment in segments:
            seg_params = dict(segment)
            if kw:
                seg_params["content"] = kw
            response = parse_response(session.search(dict(seg_params, pageSize=1)))
            if response.get("total_hits") is None:
                return None
            totals.append(int(response["total_hits"]))
    return {"count": sum(totals), "count_unit": "matching_records", "source": "service_total_hits", "time_segments": len(segments), "keywords": kw_list, "multi_keyword_note": "多个关键词分别计数后相加，词间命中可能有重叠，去重后实际数量会小于等于该值" if len(kw_list) > 1 else None}


def _fetch_recent_segment(session: Any, segment: dict[str, Any], limit: int, sender_filter: str | None) -> tuple[list[dict[str, Any]], int, str]:
    """单个时间分片内翻页取最近消息（固定 pageSize=200 避免客户端过滤时翻页爆炸）。"""
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    data_mode: str | None = None
    scanned = 0
    cursor = None
    seen_cursors: set[str] = set()
    while True:
        request = dict(segment, pageSize=200)
        if cursor is not None:
            request["cursor"] = cursor
        response = parse_response(session.search(request))
        for record in response["records"]:
            kind = classify_record(record)
            if kind == "invalid":
                raise ValueError("最近记录响应包含无法识别的数据")
            if data_mode and data_mode != kind:
                raise ValueError("最近记录响应混合了不同的数据模式")
            data_mode = kind
            scanned += 1
            if sender_filter is not None:
                if str(record.get("from") or "") != sender_filter:
                    continue
            key = str(record.get("msgid") or (record.get("seq"), record.get("msgtime"), record.get("from")) or json.dumps(record, sort_keys=True, ensure_ascii=False))
            if key not in seen:
                seen.add(key)
                records.append(record)
            if len(records) >= limit:
                return records, scanned, data_mode
        next_cursor = response.get("next_cursor")
        if not response["records"] or next_cursor is None:
            break
        key_cursor = cursor_key(next_cursor)
        if key_cursor in seen_cursors:
            raise ValueError("服务端重复返回相同分页游标，已停止以避免无限循环")
        seen_cursors.add(key_cursor)
        cursor = next_cursor
    return records, scanned, data_mode


def recent_records(session: Any, params: dict[str, Any], limit: int, sender_filter: str | None = None, keywords: list[str] | None = None) -> dict[str, Any]:
    """最近记录：默认按时间倒序取满 limit 条；sender_filter 非空时只保留该发送人。
    keywords 为多个关键词时，对每个关键词分别翻页取最近记录，合并去重后按时间倒序取最新 limit 条
    （接口 content 只支持单关键词，多关键词必须多次检索后合并）。
    输出直接是接口原始字段（不加工），保证与接口口径一致。
    """
    span = int(params["endTime"]) - int(params["startTime"]) + 1
    segments = list(reversed(time_segments(params, max(1, (span + MAX_SEARCH_WINDOW_MS - 1) // MAX_SEARCH_WINDOW_MS))))
    # base 只保留与分片无关的筛选条件；startTime/endTime/cursor 必须来自 segment（切分后的时间窗），
    # 否则 dict(segment, **seg_params) 会把整窗口时间覆盖回每个分片，导致单次跨度超 90 天报错。
    base = {k: v for k, v in params.items() if k not in ("content", "startTime", "endTime", "cursor")}
    kw_list = [kw for kw in (keywords or []) if kw and kw.strip()] or ([str(params["content"])] if params.get("content") else [""])
    merged: dict[str, dict[str, Any]] = {}
    data_modes: set[str] = set()
    scanned = 0
    for kw in kw_list:
        seg_params = dict(base)
        if kw:
            seg_params["content"] = kw
        for segment in segments:
            records, sc, mode = _fetch_recent_segment(session, dict(segment, **seg_params), limit, sender_filter)
            scanned += sc
            if mode:
                data_modes.add(mode)
            for record in records:
                key = str(record.get("msgid") or (record.get("seq"), record.get("msgtime"), record.get("from")) or json.dumps(record, sort_keys=True, ensure_ascii=False))
                merged[key] = record
            if len(merged) >= limit and kw_list.index(kw) == len(kw_list) - 1:
                break
    records = sorted(merged.values(), key=lambda item: (int(item.get("msgtime") or 0), int(item.get("seq") or 0)), reverse=True)
    return {"records": records[:limit], "record_count": min(len(records), limit), "data_mode": next(iter(data_modes)) if len(data_modes) == 1 else ("messages" if "messages" in data_modes else "mixed"), "limit": limit, "scanned": scanned, "sender_filter": sender_filter, "keywords": kw_list}


def run_export(params: dict[str, Any], run_dir: Path, mode: str, max_records: int) -> dict[str, Any]:
    command = [sys.executable, str(Path(__file__).resolve().parent / "conversation_export.py"), "--biz-params", json.dumps(params, ensure_ascii=False), "--output-dir", str(run_dir), "--mode", mode]
    if max_records:
        command.extend(["--max-records", str(max_records)])
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.stderr:
        sys.stderr.write(completed.stderr)
    if completed.returncode != 0:
        raise ValueError(completed.stdout.strip() or "完整会话查询失败")
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError("会话导出返回了无法识别的结果") from exc


def command_list(_: argparse.Namespace) -> int:
    print(json.dumps({"strategies": {"count": "命中记录数", "recent": "最近 N 条", "export": "完整导出"}, "filters": [{"name": name, **value} for name, value in FILTERS.items()], "extra_filters": {"from-type": {"customer": "客户", "staff": "员工", "robot": "机器人"}, "msgtype": "逗号分隔消息类型", "action": "send/recall"}}, ensure_ascii=False, indent=2))
    return 0


def resolve_window(start_ms: int | None, end_ms: int | None, within_days: float | None, strategy: str) -> tuple[int, int, str]:
    """解析查询时间窗：显式区间 > --within-days > 按策略取默认。

    默认口径的存在是为了省掉调用方自己算毫秒时间戳：
    - `recent`（最近 N 条）语义上是“最新的 N 条，不限时间”，因此默认不设下限，
      从当前时间倒推、由取数循环向前找，取满 N 条即止（不会扫全历史）；
    - `count` / `export` 需要明确区间，缺时间时直接报错，交给上层澄清纪律处理。
    """
    now_ms = int(time.time() * 1000)
    if start_ms is not None or end_ms is not None:
        start = 0 if start_ms is None else int(start_ms)
        end = now_ms if end_ms is None else int(end_ms)
        return start, end, "explicit"
    if within_days is not None:
        if within_days <= 0:
            raise ValueError("--within-days 必须大于 0")
        return now_ms - int(within_days * 86400000), now_ms, f"within_{within_days:g}d"
    if strategy == "recent":
        return 0, now_ms, "unbounded_recent"
    raise ValueError("count/export 需要明确时间范围：请提供 --start-ms/--end-ms 或 --within-days")


def command_run(args: argparse.Namespace) -> int:
    start_ms, end_ms, window = resolve_window(args.start_ms, args.end_ms, args.within_days, args.strategy)
    if not 1 <= args.limit <= 200:
        raise ValueError("--limit 必须为 1~200")
    if args.max_records < 0:
        raise ValueError("--max-records 不能小于 0")
    if args.retention_days < 1:
        raise ValueError("--retention-days 必须大于 0")
    run_check_env()
    session = create_session()
    ids = parse_ids(args.ids_json)
    actor = None
    # --resolve-* 存在时，filter 由解析结果决定，跳过「我的视角」自动 ID。
    resolve_params = {
        "customers": getattr(args, "resolve_customers", None),
        "rooms": getattr(args, "resolve_rooms", None),
        "staff": getattr(args, "resolve_staff", None),
        "dept-users": getattr(args, "resolve_dept", None),
        "group-members": getattr(args, "resolve_group_members", None),
    }
    active_resolve = [k for k, v in resolve_params.items() if v]
    has_resolve = bool(active_resolve)
    # 我的视角：filter=staff 且未显式传 ID 时，自动使用当前操作者 user_id（身份缓存，无需查询）。
    if args.filter == "staff" and not ids and not has_resolve:
        own_id = str(getattr(session.client, "user_id", "") or "")
        if not own_id:
            raise ValueError("无法确定当前操作者 user_id；请显式提供 --ids-json")
        ids = [own_id]
        actor = "my"
    # --actor me 组合语义：一步到位「我参与的会话」/「我发送的」。
    if args.actor == "me":
        if args.filter != "staff":
            raise ValueError("--actor me 必须与 --filter staff 配合使用（语义：当前操作者）")
        if not ids:
            own_id = str(getattr(session.client, "user_id", "") or "")
            if not own_id:
                raise ValueError("无法确定当前操作者 user_id；请显式提供 --ids-json")
            ids = [own_id]
            actor = "my"
        # 精确「我发送的」：接口无按具体发送人过滤的原生参数，
        # 必须在客户端按 sender_id 过滤（recent 翻页补齐 / export 导出后筛 / count 不可精确）。
        if args.from_type == "staff" and args.strategy == "count":
            raise ValueError("接口不支持按具体发送人精确计数（count 只能数「我参与的会话」中员工消息总量）；"
                             "请改用 --strategy recent 或 export 获取「我发送的」明细")
    # --keywords：逗号分隔多关键词（接口 content 只支持单关键词，多个时分别检索后合并）。
    keywords = None
    if getattr(args, "keywords", None):
        keywords = [kw.strip() for kw in args.keywords.split(",") if kw and kw.strip()]
        if not keywords:
            raise ValueError("--keywords 至少需要一个关键词")
        if args.filter != "keyword":
            raise ValueError("--keywords 必须与 --filter keyword 配合使用")
    # --tag：按客户标签筛选——标签名→标签（含企业/内部/业务三种类型）→筛出客户→customerIds，再查消息。
    # 标签必须走 includeTags 结构：tagIds 字段只接受企业/内部标签，业务标签塞进 tagIds 会静默 0 命中。
    tag_entries_resolved: list[dict[str, Any]] = []
    if getattr(args, "tag", None):
        tag_names = [t.strip() for t in args.tag.split(",") if t and t.strip()]
        if not tag_names:
            raise ValueError("--tag 至少需要一个标签名称")
        if args.filter not in ("customer", "all-customer-chats", "single-chats", "group-chats"):
            raise ValueError("--tag 必须与 --filter customer / all-customer-chats 等客户会话过滤器配合使用")
        seen_entries: set[tuple[str, str]] = set()
        for name in tag_names:
            tags_resp = session.list_tags(name)
            tags = tags_resp.get("tags") or []
            exact = [t for t in tags if t.get("tagName") == name]
            chosen = exact if exact else tags
            if not chosen:
                raise ValueError(f"未找到名称为「{name}」的客户标签；可用 search-tags 查看相近标签")
            for t in chosen:
                if t.get("groupType") == "无权限业务标签":
                    continue  # 无权限业务标签不能用于筛选
                tag_id = t.get("tagId")
                group_id = t.get("tagGroupId") or ""
                tag_type = t.get("tagType")
                if not tag_id or tag_type is None:
                    continue
                key = (tag_id, str(tag_type))
                if key not in seen_entries:
                    seen_entries.add(key)
                    tag_entries_resolved.append({"tagGroupId": group_id, "tagId": tag_id, "tagType": int(tag_type)})
        if not tag_entries_resolved:
            raise ValueError(f"未找到可用于筛选的「{args.tag}」标签（同名标签均为无权限业务标签时也会报此错）")
        if args.filter != "customer":
            args.filter = "customer"
        cids: list[str] = []
        page = 1
        while True:
            c_resp = session.search_customers_by_include_tags(tag_entries_resolved, team_enum=args.team_role, label_type=1, page=page, page_size=500)
            d = c_resp.get("response") or {}
            recs = d.get("records") or []
            for r in recs:
                eid = r.get("externalUserid")
                if eid and eid not in cids:
                    cids.append(eid)
            total = int(d.get("total") or 0)
            if page * 500 >= total or not recs:
                break
            page += 1
        if not cids:
            raise ValueError(f"当前范围（{args.team_role}）内没有带这些标签的客户：{args.tag}")
        ids = cids
    # --resolve-field：按自定义字段筛客户——字段名(中文字段名/fieldKey) + 业务值，自动完成
    # 「字段定位→类型判定→值转fieldMap→服务端筛选→客户ID」；多个条件用 && 连接（AND 叠加）。
    field_conditions: list[tuple[str, str]] = []
    if getattr(args, "resolve_field", None):
        if getattr(args, "tag", None) or active_resolve:
            raise ValueError("--resolve-field 与 --tag / --resolve-* 不能同时使用")
        if args.filter not in ("customer", "all-customer-chats", "single-chats", "group-chats"):
            raise ValueError("--resolve-field 必须与 --filter customer / all-customer-chats 等客户会话过滤器配合使用")
        for cond in args.resolve_field.split("&&"):
            cond = cond.strip()
            if not cond:
                continue
            for sep in ("=", ":"):
                if sep in cond:
                    name, value = cond.split(sep, 1)
                    field_conditions.append((name.strip(), value.strip()))
                    break
            else:
                raise ValueError(f"--resolve-field 条件「{cond}」需要「字段名=值」或「字段名:值」格式")
        if not field_conditions:
            raise ValueError("--resolve-field 至少需要一个「字段名=值」条件")
        from object_resolver import resolve_customers_by_fields
        resolved = resolve_customers_by_fields(
            session,
            field_conditions,
            team_enum=args.team_role,
            module=getattr(args, "resolve_field_module", "auto") or "auto",
        )
        ids = resolved["ids"]
        if not ids:
            conds_desc = " && ".join(f"{n}={v}" for n, v in field_conditions)
            raise ValueError(f"当前范围（{args.team_role}）内没有命中「{conds_desc}」的客户；"
                             "可核对字段名与值（get-module-fields / get-field-params 查看可用字段与选项）")
        args.filter = "customer"
        print(json.dumps({"action": "resolve-field", "fields": resolved.get("fields"), "matched": len(ids), "ids": ids[:20]}, ensure_ascii=False), file=sys.stderr)
    # --resolve-*：通用对象解析层——按对象接口原生任意筛选字段解析出 ID 列表再查消息。
    if len(active_resolve) > 1:
        raise ValueError("--resolve-customers/--resolve-rooms/--resolve-staff/--resolve-dept/--resolve-group-members 只能使用一个")
    if active_resolve:
        if getattr(args, "tag", None):
            raise ValueError("--resolve-* 与 --tag 不能同时使用（--tag 是 --resolve-customers 的标签快捷方式）")
        kind = active_resolve[0]
        from object_resolver import resolve, resolve_to_filter
        raw = resolve_params[kind]
        if kind == "dept-users":
            dept_ids = json.loads(raw)
            if not isinstance(dept_ids, list):
                raise ValueError("--resolve-dept 需要 JSON 数组（部门ID列表）")
            resolved = resolve(session, kind, dept_ids=dept_ids)
        else:
            try:
                cond = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"--resolve-{kind} 需要 JSON 对象") from exc
            if not isinstance(cond, dict):
                raise ValueError(f"--resolve-{kind} 需要 JSON 对象")
            resolved = resolve(session, kind, cond, team_enum=args.team_role)
        ids = resolved["ids"]
        if not ids:
            raise ValueError(f"按条件未解析到任何{kind}对象（条件：{raw}）；可先用 resolve-objects 查看解析结果")
        args.filter = resolve_to_filter(kind)
        print(json.dumps({"action": "resolve", "kind": kind, "matched": len(ids), "ids": ids[:20]}, ensure_ascii=False), file=sys.stderr)
    params = build_params(args.filter, start_ms, end_ms, keyword=args.keyword, keywords=keywords, from_type=args.from_type, msgtype=args.msgtype, action=args.action, ids=ids)
    # 多关键词时 recent/count 从 params["_keywords"] 读取（与 build_params 口径一致）。
    hidden = params.pop("_keywords", None)
    if hidden:
        keywords = hidden
    if keywords and args.strategy == "export":
        raise ValueError("export 完整导出暂不支持多关键词合并（会导成全量）；请改用 --strategy recent 查看多关键词命中明细，"
                         "或拆成单个关键词分别 export 后自行合并")
    sender_filter = None
    if actor == "my" and args.from_type == "staff":
        sender_filter = str(ids[0])
    scope = str(session.cache_scope)
    fingerprint = query_fingerprint(scope, args.strategy, args.filter, fingerprint_window(params, window), limit=args.limit, mode=args.mode, max_records=args.max_records, actor=actor, from_type=args.from_type, keywords=keywords, tag=args.tag if getattr(args, "tag", None) else None, resolve=json.dumps({k: resolve_params[k] for k in active_resolve}, ensure_ascii=False, sort_keys=True) if active_resolve else None)
    cache_root = Path(args.cache_root).expanduser().resolve() if args.cache_root else STATE_DIR / "query-cache"
    base_dir = Path(args.output_dir).expanduser().resolve() if args.output_dir else cache_directory(scope, fingerprint, cache_root)
    if not args.output_dir:
        private_dir(cache_root)
        private_dir(cache_root / scope[:16])
    private_dir(base_dir)
    with query_lock(base_dir):
        run_dir = current_run(base_dir)
        cached = valid_cached_result(run_dir, fingerprint) if run_dir and not args.refresh else None
        if cached:
            result = json.loads((run_dir / cached["result_file"]).read_text(encoding="utf-8"))
            cached["last_accessed_at"] = time.time()
            private_json(run_dir / "cache-meta.json", cached)
            if not args.output_dir:
                prune_query_bases(cache_root / scope[:16], base_dir, args.retention_days)
            print(json.dumps({"success": True, "cache_hit": True, "strategy": args.strategy, "filter": args.filter, "window": window, "output_dir": str(run_dir), "result": result}, ensure_ascii=False))
            return 0
        existing_meta: dict[str, Any] = {}
        if run_dir:
            try:
                existing_meta = json.loads((run_dir / "cache-meta.json").read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                existing_meta = {}
        if run_dir is None or args.refresh or not existing_meta or existing_meta.get("complete") or existing_meta.get("fingerprint") != fingerprint:
            run_dir = new_run(base_dir)
        cache_hours = args.cache_hours if args.cache_hours is not None else default_cache_hours(end_ms)
        if cache_hours <= 0:
            raise ValueError("--cache-hours 必须大于 0")
        created_at = time.time()
        metadata = {"schema_version": CACHE_SCHEMA_VERSION, "fingerprint": fingerprint, "scope": scope, "strategy": args.strategy, "filter": args.filter, "params": params, "window": window, "created_at": created_at, "expires_at": created_at + cache_hours * 3600, "complete": False}
        private_json(run_dir / "cache-meta.json", metadata)
        if args.strategy == "count":
            result = count_records(session, params, keywords=keywords)
            if result is None:
                manifest = run_export(params, run_dir, "full", args.max_records)
                result = {"count": int(manifest.get("fetched_records") or 0), "count_unit": "matching_records", "source": "complete_export", "data_mode": manifest.get("data_mode")}
            result_file = "count-result.json"
        elif args.strategy == "recent":
            result = recent_records(session, params, args.limit, sender_filter=sender_filter, keywords=keywords)
            result_file = "recent-results.json"
        else:
            result = run_export(params, run_dir, args.mode, args.max_records)
            result_file = "manifest.json"
            if sender_filter:
                # 导出后精确筛「我发送的」：写 records-mine.jsonl 并更新 manifest 计数，
                # 完整 records.jsonl 保留供其他分析复用。原始记录发送人字段为 from。
                records_path = run_dir / "records.jsonl"
                mine_path = run_dir / "records-mine.jsonl"
                kept = []
                for line in records_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    rec = json.loads(line)
                    if str(rec.get("from") or "") == sender_filter:
                        kept.append(rec)
                private_json(run_dir / "records-mine-meta.json", {"sender_filter": sender_filter, "kept_records": len(kept)})
                with mine_path.open("w", encoding="utf-8") as output:
                    output.write("\n".join(json.dumps(item, ensure_ascii=False) for item in kept) + ("\n" if kept else ""))
                try:
                    mine_path.chmod(0o600)
                except OSError:
                    pass
                result["sender_filtered"] = {"sender_id": sender_filter, "kept_records": len(kept), "records_file": str(mine_path)}
        if result_file != "manifest.json":
            private_json(run_dir / result_file, result)
        metadata.update({"complete": True, "result_file": result_file, "completed_at": time.time(), "last_accessed_at": time.time()})
        private_json(run_dir / "cache-meta.json", metadata)
        prune_old_runs(base_dir, run_dir, retention_days=args.retention_days)
        if not args.output_dir:
            prune_query_bases(cache_root / scope[:16], base_dir, args.retention_days)
        print(json.dumps({"success": True, "cache_hit": False, "strategy": args.strategy, "filter": args.filter, "window": window, "output_dir": str(run_dir), "result": result}, ensure_ascii=False))
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="执行可复用的常见客户会话查询")
    subparsers = parser.add_subparsers(dest="command", required=True)
    listing = subparsers.add_parser("list")
    listing.set_defaults(handler=command_list)
    run = subparsers.add_parser("run")
    run.add_argument("--strategy", choices=("count", "recent", "export"), required=True)
    run.add_argument("--filter", choices=tuple(FILTERS), required=True)
    run.add_argument("--start-ms", type=int)
    run.add_argument("--end-ms", type=int)
    run.add_argument("--within-days", type=float)
    run.add_argument("--keyword")
    run.add_argument("--keywords", help="逗号分隔的多个关键词；接口单次只支持一个关键词，多个时自动分别检索后合并去重")
    run.add_argument("--tag", help="按客户标签筛选（标签名称，可逗号分隔多个=满足任一标签），自动解析标签ID并筛出客户后再查消息")
    run.add_argument("--team-role", choices=("MINE", "TEAM"), default="MINE", help="--tag/--resolve-customers 筛客户时的数据范围：MINE=我的客户，TEAM=团队客户")
    run.add_argument("--resolve-customers", help="按客户列表接口原生任意筛选字段解析客户后查消息（JSON，如 \u201ccustomerStage\u201d 客户阶段、\u201caddTimes\u201d 添加时间、\u201cfollowStatus\u201d 跟进状态、\u201caddWayList\u201d 添加方式等原生字段；ID 取 externalUserid）")
    run.add_argument("--resolve-rooms", help="按会话存档群列表接口原生字段解析群后查消息（JSON，如 \u201croomName\u201d 群名、\u201cownerIdList\u201d 群主、\u201croomTypeList\u201d 群类型；ID 取自建 chatId）")
    run.add_argument("--resolve-staff", help="按组织架构搜索原生字段解析员工后查消息（JSON，需 searchValue 姓名/拼音）")
    run.add_argument("--resolve-dept", help="部门ID列表解析为部门内员工后查消息（JSON 数组，最多50个部门）")
    run.add_argument("--resolve-group-members", help="群内客户成员解析为客户后查消息（JSON，需 chatId 群ID，conditionEnum 可选）")
    run.add_argument("--resolve-field", help="按自定义字段筛客户后查消息：中文字段名或 fieldKey + 业务值，如 \"保险到期时间=本月\"；多个条件用 && 连接（AND 叠加）。自动完成字段定位/类型判定/选项解析/服务端筛选")
    run.add_argument("--resolve-field-module", choices=("auto", "customer", "contact"), default="auto", help="--resolve-field 的字段查找范围：auto 自动找客户→联系人→企业；可指定 customer/contact 限定")
    run.add_argument("--from-type", choices=tuple(FROM_TYPE_VALUES))
    run.add_argument("--actor", choices=("me",))
    run.add_argument("--msgtype")
    run.add_argument("--action", choices=("send", "recall"))
    run.add_argument("--ids-json")
    run.add_argument("--limit", type=int, default=20)
    run.add_argument("--mode", choices=("full", "quick"), default="full")
    run.add_argument("--max-records", type=int, default=0)
    run.add_argument("--cache-hours", type=float)
    run.add_argument("--retention-days", type=int, default=30)
    run.add_argument("--refresh", action="store_true")
    run.add_argument("--cache-root")
    run.add_argument("--output-dir")
    run.set_defaults(handler=command_run)
    args = parser.parse_args()
    try:
        return args.handler(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
