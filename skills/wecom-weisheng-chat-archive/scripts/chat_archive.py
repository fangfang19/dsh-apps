#!/usr/bin/env python3
"""Read-only, conversation-scoped entrypoint for the bundled SCRM runtime."""

from __future__ import annotations

import os
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

from utils import STATE_DIR, SCRMError


ALLOWED_ACTIONS = {
    "check-env",
    "set-app-key",
    "check-identity",
    "get-bot-id",
    "setup-context",
    "fetch-raw-doc",
    "list-apis",
    "inspect-api-doc",
    "call-api",
    "search",
    "locate",
    "message-context",
    "list-rooms",
    "search-staff",
    "search-customers",
    "search-tags",
    "resolve-objects",
    "latest-customer-chat",
    "common-query",
    "intent-judge",
    "purge-cache",
    "capabilities",
    "check-update",
}
SUMMARY_URL = "https://open.wshoto.com/doc/pages/claw/CLAW_SUMMARY.md"
CONVERSATION_DOC_PREFIX = "https://open.wshoto.com/doc/pages/claw/conversation/"
SEARCH_DOC_URL = CONVERSATION_DOC_PREFIX + "retrieval-chat-search-cursor.md"
ACTION_DOC_URLS = {
    "search": SEARCH_DOC_URL,
    "locate": CONVERSATION_DOC_PREFIX + "retrieval-chat-message-locate.md",
    "list-rooms": CONVERSATION_DOC_PREFIX + "cvs-imschat-authorized-list.md",
    "search-staff": "https://open.wshoto.com/doc/pages/claw/user/open-user-address-book-search-dept-or-user.md",
    "search-customers": "https://open.wshoto.com/doc/pages/claw/customer/biz-customer-page-query.md",
}
ALLOWED_DOC_URLS = {SUMMARY_URL, *ACTION_DOC_URLS.values()}


def is_official_conversation_doc(url: str | None) -> bool:
    if not url:
        return False
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.netloc == "open.wshoto.com" and parsed.path.startswith("/doc/pages/claw/conversation/") and parsed.path.endswith(".md")


def option_value(arguments: list[str], *names: str) -> str | None:
    for index, value in enumerate(arguments[:-1]):
        if value in names:
            return arguments[index + 1]
    return None


def fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 2


def run_runtime(runtime: Path, arguments: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(runtime), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


def activate_persisted_key() -> None:
    """Make this Skill's explicit config win over stale inherited shell values."""
    config_path = STATE_DIR / "config.json"
    try:
        value = str(json.loads(config_path.read_text(encoding="utf-8")).get("app_key") or "").strip()
    except (OSError, json.JSONDecodeError):
        return
    if value:
        os.environ["SCRM_APP_KEY"] = value


def auto_call(runtime: Path, action: str, arguments: list[str]) -> int:
    if any(value in {"-h", "--help"} for value in arguments):
        print(f"usage: chat_archive.py {action} [--biz-params JSON]")
        print("Automatically refreshes the bound official document when required.")
        return 0

    raw_params = option_value(arguments, "--biz-params", "--biz_params") or "{}"
    try:
        parsed = json.loads(raw_params)
    except json.JSONDecodeError:
        return fail("--biz-params must be a JSON object")
    if not isinstance(parsed, dict):
        return fail("--biz-params must be a JSON object")

    call_arguments = [
        "call-api",
        "--doc-url",
        ACTION_DOC_URLS[action],
        "--biz-params",
        json.dumps(parsed, ensure_ascii=False),
    ]
    result = run_runtime(runtime, call_arguments)
    if result.returncode == 0:
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        return 0

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        payload = {}
    if payload.get("error") not in {"doc_read_required", "doc_not_cached", "doc_cache_expired"}:
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        return result.returncode

    refresh = run_runtime(runtime, ["fetch-raw-doc", "--url", ACTION_DOC_URLS[action]])
    if refresh.returncode != 0:
        sys.stdout.write(refresh.stdout)
        sys.stderr.write(refresh.stderr)
        return refresh.returncode

    retry = run_runtime(runtime, call_arguments)
    sys.stdout.write(retry.stdout)
    sys.stderr.write(retry.stderr)
    return retry.returncode


def dynamic_search(arguments: list[str]) -> int:
    """Run conversation search through the capability-resolved client."""
    if any(value in {"-h", "--help"} for value in arguments):
        print("usage: chat_archive.py search --biz-params JSON")
        return 0
    raw_params = option_value(arguments, "--biz-params", "--biz_params") or "{}"
    try:
        parsed = json.loads(raw_params)
        if not isinstance(parsed, dict):
            raise ValueError("--biz-params must be a JSON object")
        from conversation_client import ConversationClient
        result = ConversationClient().search(parsed)
        print(json.dumps({"success": True, "action": "search", **result}, ensure_ascii=False, indent=2))
        return 0
    except (json.JSONDecodeError, SCRMError, ValueError, OSError) as exc:
        print(json.dumps({"success": False, "action": "search", "error": "conversation_search_failed", "message": str(exc)}, ensure_ascii=False))
        return 1


def dynamic_message_context(arguments: list[str]) -> int:
    """查看某条消息前后文：--msgid（推荐，服务端反查会话关系）或 --seq + --roomid/--from/--tolist。
    默认前后各取 20 条并合并去重；--direction before/after 只取一个方向；--size 自定义条数（1~100）。"""
    if any(value in {"-h", "--help"} for value in arguments):
        print("usage: chat_archive.py message-context --msgid <消息ID> [--seq N] [--roomid <群ID>] [--from <发送人> --tolist <接收人>] [--size 20] [--direction before|after]")
        return 0
    try:
        msgid = option_value(arguments, "--msgid")
        seq = option_value(arguments, "--seq")
        roomid = option_value(arguments, "--roomid")
        from_id = option_value(arguments, "--from")
        tolist = option_value(arguments, "--tolist")
        direction = option_value(arguments, "--direction")
        size_text = option_value(arguments, "--size") or "20"
        size = int(size_text)
        if not 1 <= size <= 100:
            raise ValueError("--size 必须为 1~100")
        if direction not in (None, "before", "after"):
            raise ValueError("--direction 只能是 before（更旧）或 after（更新）")
        params: dict[str, Any] = {}
        if msgid:
            params["msgid"] = msgid
        if seq:
            params["seq"] = int(seq)
        if roomid:
            params["roomid"] = roomid
        if from_id or tolist:
            if not (from_id and tolist):
                raise ValueError("单聊定位 --from 与 --tolist 必须同时提供")
            params["from"], params["tolist"] = from_id, tolist
        if not params:
            raise ValueError("请提供 --msgid，或 --seq + (--roomid | --from/--tolist)")
        from conversation_client import ConversationClient
        client = ConversationClient()
        if direction == "before":
            result = client.locate(dict(params, flipFlag=False, size=size))
        elif direction == "after":
            result = client.locate(dict(params, flipFlag=True, size=size))
        else:
            result = client.locate_context(params, size=size)
        print(json.dumps({"success": True, "action": "message-context", "anchor": {"msgid": msgid, "seq": seq, "roomid": roomid, "from": from_id, "tolist": tolist}, "direction": direction or "both", "size": size, **result}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, SCRMError, OSError) as exc:
        print(json.dumps({"success": False, "action": "message-context", "error": "message_context_failed", "message": str(exc)}, ensure_ascii=False))
        return 1


def dynamic_resolve_objects(arguments: list[str]) -> int:
    """通用对象解析：按对象接口原生任意筛选字段解析客户/群/员工/部门/群成员的 ID 列表（不查消息）。"""
    if any(value in {"-h", "--help"} for value in arguments):
        print("usage: chat_archive.py resolve-objects --kind customers|rooms|staff|dept-users|group-members --params '<JSON>' [--dept-ids '<JSON数组>'] [--team-role MINE|TEAM]")
        return 0
    from object_resolver import resolve
    import json as _json
    from conversation_client import ConversationClient
    kind = option_value(arguments, "--kind")
    raw_params = option_value(arguments, "--params") or "{}"
    raw_dept = option_value(arguments, "--dept-ids") or "[]"
    team_role = option_value(arguments, "--team-role") or "MINE"
    if kind not in ("customers", "rooms", "staff", "dept-users", "group-members"):
        raise ValueError("--kind 必须为 customers/rooms/staff/dept-users/group-members")
    try:
        params = _json.loads(raw_params)
        dept_ids = _json.loads(raw_dept)
        client = ConversationClient()
        result = resolve(client, kind, params if isinstance(params, dict) else {}, team_enum=team_role, dept_ids=dept_ids if isinstance(dept_ids, list) else [])
        print(_json.dumps({"success": True, "action": "resolve-objects", "kind": kind, "matched": len(result["ids"]), "ids": result["ids"], "objects": result["objects"]}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, SCRMError, OSError, _json.JSONDecodeError) as exc:
        print(_json.dumps({"success": False, "action": "resolve-objects", "error": "resolve_objects_failed", "message": str(exc)}, ensure_ascii=False))
        return 1


def dynamic_search_tags(arguments: list[str]) -> int:
    """按名称模糊搜索客户标签（企业/内部/业务标签），返回 tagId/tagName/标签组。
    用法: chat_archive.py search-tags --keyword 白银"""
    if any(value in {"-h", "--help"} for value in arguments):
        print("usage: chat_archive.py search-tags --keyword <标签名称>")
        return 0
    try:
        keyword = option_value(arguments, "--keyword") or ""
        from conversation_client import ConversationClient
        result = ConversationClient().list_tags(keyword)
        tags = result.get("tags") or []
        print(json.dumps({"success": True, "action": "search-tags", "keyword": keyword, "tag_count": len(tags), "tags": tags}, ensure_ascii=False, indent=2))
        return 0
    except (SCRMError, ValueError, OSError) as exc:
        print(json.dumps({"success": False, "action": "search-tags", "error": "search_tags_failed", "message": str(exc)}, ensure_ascii=False))
        return 1


def main() -> int:
    arguments = sys.argv[1:]
    if not arguments or arguments[0] in {"-h", "--help"}:
        print("usage: chat_archive.py <action> [options]")
        print("actions: " + ", ".join(sorted(ALLOWED_ACTIONS)))
        return 0

    action = arguments[0]
    if action not in ALLOWED_ACTIONS:
        return fail(f"Action is not available in the chat archive skill: {action}")

    runtime = Path(__file__).resolve().parent / "scrm.py"

    if action != "set-app-key":
        activate_persisted_key()

    if action == "latest-customer-chat":
        fast_script = Path(__file__).resolve().parent / "latest_customer_chat.py"
        os.execv(sys.executable, [sys.executable, str(fast_script), *arguments[1:]])

    if action == "common-query":
        common_script = Path(__file__).resolve().parent / "common_query.py"
        os.execv(sys.executable, [sys.executable, str(common_script), *arguments[1:]])

    if action == "intent-judge":
        intent_script = Path(__file__).resolve().parent / "intent_router.py"
        os.execv(sys.executable, [sys.executable, str(intent_script), *arguments[1:]])

    if action == "purge-cache":
        cache_script = Path(__file__).resolve().parent / "cache_manager.py"
        os.execv(sys.executable, [sys.executable, str(cache_script), *arguments[1:]])

    if action == "capabilities":
        capability_script = Path(__file__).resolve().parent / "capability_cli.py"
        os.execv(sys.executable, [sys.executable, str(capability_script), *arguments[1:]])

    if action == "check-update":
        update_script = Path(__file__).resolve().parent / "update_check.py"
        os.execv(sys.executable, [sys.executable, str(update_script), *arguments[1:]])

    if action == "search":
        return dynamic_search(arguments[1:])

    if action == "resolve-objects":
        return dynamic_resolve_objects(arguments[1:])

    if action == "search-tags":
        return dynamic_search_tags(arguments[1:])

    if action == "message-context":
        return dynamic_message_context(arguments[1:])

    if action in ACTION_DOC_URLS:
        return auto_call(runtime, action, arguments[1:])

    if action in {"fetch-raw-doc", "inspect-api-doc"} and "--help" not in arguments and "-h" not in arguments:
        url = option_value(arguments, "--url")
        if not url or (url not in ALLOWED_DOC_URLS and not is_official_conversation_doc(url)):
            return fail("Only official read-only chat archive documents are allowed")

    if action == "call-api" and "--help" not in arguments and "-h" not in arguments:
        doc_url = option_value(arguments, "--doc-url", "--doc_url")
        if not doc_url or (doc_url not in ACTION_DOC_URLS.values() and not is_official_conversation_doc(doc_url)):
            return fail("Only official read-only chat archive APIs are allowed")

    os.execv(sys.executable, [sys.executable, str(runtime), *arguments])
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
