#!/usr/bin/env python3
"""Resolve the conversation API and the analyses it can safely support."""
from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from claw_client import ClawClient
from doc_inspector import extract_field_input_spec
from doc_read_tracker import check_valid as check_doc_valid, load as load_doc_read, save as save_doc_read
from raw_fetcher import fetch_raw_text
from utils import SCRMError


SUMMARY_URL = "https://open.wshoto.com/doc/pages/claw/CLAW_SUMMARY.md"
SEARCH_API_NAME = "全局检索会话搜索"
OFFICIAL_DOC_HOST = "open.wshoto.com"
CONVERSATION_DOC_PREFIX = "/doc/pages/claw/conversation/"
CONTENT_DOC = "retrieval-chat-search-cursor.md"


def is_official_conversation_doc(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.netloc == OFFICIAL_DOC_HOST and parsed.path.startswith(CONVERSATION_DOC_PREFIX) and parsed.path.endswith(".md")


def _read_and_track(url: str) -> tuple[str, dict[str, Any] | None]:
    if url != SUMMARY_URL and not is_official_conversation_doc(url):
        raise SCRMError("接口目录返回了不受信任的会话文档地址")
    if check_doc_valid(url) == "valid":
        cached = load_doc_read(url) or {}
        return "", cached.get("field_input_spec")
    result = fetch_raw_text(url, timeout=10, max_bytes=4 * 1024 * 1024)
    content = str(result.get("content") or "")
    parsed = extract_field_input_spec(content)
    save_doc_read(url, parsed.get("field_input_spec"), parsed.get("warnings"))
    return content, parsed.get("field_input_spec")


def _analysis_matrix(content_available: bool, metadata_fields: set[str]) -> dict[str, Any]:
    supported = ["消息量与活跃趋势", "单聊/群聊分布", "消息类型分布", "参与人和会话关系统计"]
    unsupported: list[str] = []
    if content_available:
        supported.extend(["会话摘要", "客户需求与异议", "风险与机会", "服务或销售复盘", "承诺与待办"])
    else:
        unsupported.extend(["会话摘要", "客户需求与异议", "情绪、风险与机会判断", "服务或销售语义复盘", "承诺与待办提取"])
    return {
        "supported": supported,
        "unsupported": unsupported,
        "metadata_fields": sorted(metadata_fields),
        "reason": None if content_available else "当前接口不返回消息正文，只能分析服务端实际提供的元数据",
    }


def resolve_conversation_capabilities(client, *, read_summary: bool = False) -> dict[str, Any]:
    """Discover the current key's real API instead of assuming a tenant mode."""
    if read_summary:
        _read_and_track(SUMMARY_URL)
    records = ClawClient(client).get_api_list(keyword=SEARCH_API_NAME).get("records", [])
    exact = [item for item in records if item.get("api_name") == SEARCH_API_NAME]
    if not exact:
        return {
            "available": False,
            "mode": "unavailable",
            "content_available": False,
            "analysis": {"supported": [], "unsupported": ["会话查询与分析"], "reason": "当前接口目录没有会话检索能力"},
        }
    record = exact[0]
    doc_url = str(record.get("doc_url") or "")
    description = str(record.get("description") or "")
    content, spec = _read_and_track(doc_url)
    fields = set(((spec or {}).get("fields") or {}).keys())
    declared_no_content = any(marker in description + "\n" + content for marker in ("不包含消息正文", "无法获取到文本", "不返回消息正文内容"))
    content_available = doc_url.endswith("/" + CONTENT_DOC) and not declared_no_content
    mode = "messages" if content_available else "metadata"
    metadata_fields = {"message_id", "send_time", "message_type", "conversation_id", "sender", "recipients", "conversation_type"}
    return {
        "available": True,
        "mode": mode,
        "content_available": content_available,
        "api": {
            "api_name": record.get("api_name"),
            "service_name": record.get("service_name"),
            "uri": record.get("api_path"),
            "method": str(record.get("method") or "POST").upper(),
            "doc_url": doc_url,
            "request_fields": sorted(fields),
        },
        "analysis": _analysis_matrix(content_available, metadata_fields),
    }
