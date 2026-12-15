#!/usr/bin/env python3
"""Shared validation for evidence-backed semantic analysis results."""
from __future__ import annotations

from typing import Any


FINDING_STATUSES = {"open", "in_progress", "closed", "unknown", "not_applicable"}
CONFIDENCE_LEVELS = {"high", "medium", "low"}
STATEMENT_KINDS = {"fact", "inference"}


def nonempty(value: Any) -> bool:
    """判断字段是否真的填了内容。

    字符串必须去掉首尾空白后再判断：只含空格或换行的「证据」在语义上等于没写，
    若放行会让「必须提供原文证据」的约束形同虚设。
    """
    if isinstance(value, str):
        return bool(value.strip())
    return value not in (None, "", [], {})


def evidence_error(value: Any) -> str | None:
    if not isinstance(value, list) or not value:
        return "evidence 必须是非空数组"
    required = ("quote", "time_bjt", "conversation_id")
    for index, item in enumerate(value, 1):
        if not isinstance(item, dict):
            return f"evidence 第 {index} 项必须是对象"
        missing = [key for key in required if not nonempty(item.get(key))]
        if missing:
            return f"evidence 第 {index} 项缺少 " + ", ".join(missing)
    return None


def generic_result_error(value: Any) -> str | None:
    if not isinstance(value, dict):
        return "分析结果必须是对象"
    if not nonempty(value.get("unit_id")):
        return "缺少 unit_id"
    findings = value.get("findings")
    if not isinstance(findings, list):
        return "findings 必须是数组"
    for index, finding in enumerate(findings, 1):
        if not isinstance(finding, dict):
            return f"findings 第 {index} 项必须是对象"
        for field in ("type", "title"):
            if not isinstance(finding.get(field), str) or not finding[field].strip():
                return f"findings 第 {index} 项缺少 {field}"
        if finding.get("status") not in FINDING_STATUSES:
            return f"findings 第 {index} 项 status 无效"
        if finding.get("confidence") not in CONFIDENCE_LEVELS:
            return f"findings 第 {index} 项 confidence 无效"
        if finding.get("fact_or_inference") not in STATEMENT_KINDS:
            return f"findings 第 {index} 项 fact_or_inference 无效"
        problem = evidence_error(finding.get("evidence"))
        if problem:
            return f"findings 第 {index} 项的 {problem}"
    return None
