#!/usr/bin/env python3
"""意图 × 形态确定性判定器（第一道闸门）。

把 SKILL.md「先判意图与形态」从纯 prompt 自觉下沉为可复现的判定函数：
LLM 必须调用本函数拿到结构化初判，再结合完整语义做最终确认；本函数负责
把「取数/分析 × 清单/看板/报告/文本」的规则和澄清条件用代码固定下来，
避免同一句话在不同轮次被解读成不同结果。

输出 JSON：
{
  "intent": "count" | "analysis" | "ambiguous",
  "mode": "list" | "dashboard" | "report" | "text" | null,
  "need_clarify": bool,
  "clarify_reasons": [str],
  "signals": {"count": [...], "analysis": [...], "dashboard": [...], "report": [...], "ambiguous": [...]}
}

判定规则（与 SKILL.md 一致）：
- 意图：指向事实（看、查、几条、清单、明细）→ count；指向判断（怎么样、有没有问题、
  该怎么办、值不值得、风险、机会、复盘）→ analysis；两方信号都不足 → ambiguous。
- 形态：横向整体概览（整体面貌、多个对象横着比）→ dashboard；正式交付文档 → report；
  定向排查/单对象复盘 → text；纯取数清单 → list。
- 澄清纪律：对象无法唯一确定 / 时间缺失且非内置口径 / 请求有歧义 → need_clarify=true，
  调用方应一次问全，不连问多轮。

用法：
  python3 scripts/intent_router.py --query "总结最近30条聊天记录，并分析形成看板"
  python3 scripts/intent_router.py --query "查一下最近10条" --json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

# ---------------------------------------------------------------------------
# 信号词表（确定性规则；最终判定仍由 LLM 结合语义确认，本表只做初筛）
# ---------------------------------------------------------------------------
COUNT_STRONG = [
    "查询", "查一下", "查查", "查", "找一下", "找找", "找", "搜索", "检索",
    "几条", "多少条", "多少", "数量", "总数", "条数", "count", "数量统计",
    "清单", "明细", "列表", "记录", "list", "导出", "看看", "看下", "看一下",
    "有哪些", "都有谁", "全部记录", "完整记录", "原文",
]
ANALYSIS_STRONG = [
    "分析", "总结", "复盘", "怎么样", "怎么样", "怎么办", "该如何", "怎么处理",
    "有没有问题", "有没有风险", "有什么问题", "值不值得", "该不该", "要不要跟进",
    "风险", "机会", "投诉意图", "投诉", "商机", "意向", "判断", "建议", "评估",
    "洞察", "汇报", "报告", "review", "analyze", "insight",
]
DASHBOARD_SIGNALS = [
    "看板", "dashboard", "图表", "可视化", "总览", "概览", "热力图", "词云",
    "数据大屏", "仪表盘",
]
REPORT_SIGNALS = [
    "报告", "report", "汇报", "汇报材料", "分析报告", "交付文档", "正式文档",
]
# 内置时间口径（出现即视为时间已明确，不再追问）
TIME_ANCHORS = [
    "最近", "近", "本月", "上月", "上个月", "本周", "上周", "今天", "昨天",
    "前天", "今年", "去年", "近7天", "近30天", "近90天", "近7日", "近30日",
    "近90日", "天", "日", "周", "月", "年", "号到", "日至", "到",
]
# 歧义/泛化表达（需澄清）
AMBIGUOUS_SIGNALS = [
    "整理一下", "整理", "看一下情况", "帮我看看", "帮我处理", "处理一下",
    "弄一下", "搞一下", "总结一下看看", "你看看", "随便看看", "都看看",
]
# 对象不明（无具体对象词）
OBJECT_WORDS = [
    "客户", "顾客", "用户", "群", "员工", "会话", "聊天", "单聊", "群聊",
    "谁", "哪个", "哪些", "名字", "名称", "聊天记录",
]


def _matched(text: str, words: list[str]) -> list[str]:
    found = []
    for word in words:
        if word and word in text:
            found.append(word)
    return found


def judge(query: str) -> dict[str, Any]:
    text = (query or "").strip()
    if not text:
        return {
            "intent": "ambiguous",
            "mode": None,
            "need_clarify": True,
            "clarify_reasons": ["请求为空，无法判定意图"],
            "signals": {},
        }
    count_hits = _matched(text, COUNT_STRONG)
    analysis_hits = _matched(text, ANALYSIS_STRONG)
    dashboard_hits = _matched(text, DASHBOARD_SIGNALS)
    report_hits = _matched(text, REPORT_SIGNALS)
    ambiguous_hits = _matched(text, AMBIGUOUS_SIGNALS)
    time_anchored = bool(_matched(text, TIME_ANCHORS))
    has_object = bool(_matched(text, OBJECT_WORDS))

    # 意图初判：分析信号优先（指向判断）。"查询/查看/找"是中性动作词，
    # 常与判断词一起出现（"查询有投诉意图的"），真正定性质的是判断词；
    # 只有完全没有判断词时才落到取数。
    if analysis_hits:
        intent = "analysis"
    elif count_hits:
        intent = "count"
    else:
        intent = "ambiguous"

    # 形态初判
    mode = None
    if dashboard_hits:
        mode = "dashboard"
    elif report_hits:
        mode = "report"
    elif intent == "count":
        mode = "list"
    elif intent == "analysis":
        mode = "text"

    # 澄清条件
    clarify_reasons: list[str] = []
    if intent == "ambiguous":
        clarify_reasons.append("请求语义不明确，无法判定是要记录还是结论")
    if ambiguous_hits and not analysis_hits:
        clarify_reasons.append("含歧义表达（如“整理/看看”），需确认是取数还是分析")
    if not time_anchored and intent in ("count", "analysis"):
        clarify_reasons.append("未提供时间口径（如“最近N天/本月/今天”），需确认时间范围")
    if not has_object:
        clarify_reasons.append("未指定明确对象（客户/群/员工），需确认查询范围")

    # 内置口径免澄清：带"最近N条/N天"等锚点或明确对象时不算缺失
    if _matched(text, ["最近", "近", "本月", "今天", "昨天", "号到", "到"]):
        if "未提供时间口径" in clarify_reasons:
            clarify_reasons.remove("未提供时间口径（如“最近N天/本月/今天”），需确认时间范围")
    if has_object and "未指定明确对象（客户/群/员工），需确认查询范围" in clarify_reasons:
        clarify_reasons.remove("未指定明确对象（客户/群/员工），需确认查询范围")

    return {
        "intent": intent,
        "mode": mode,
        "need_clarify": bool(clarify_reasons),
        "clarify_reasons": clarify_reasons,
        "signals": {
            "count": count_hits,
            "analysis": analysis_hits,
            "dashboard": dashboard_hits,
            "report": report_hits,
            "ambiguous": ambiguous_hits,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="意图×形态确定性判定器（第一道闸门）")
    parser.add_argument("--query", required=True, help="用户请求原文")
    parser.add_argument("--json", action="store_true", help="强制输出 JSON（默认已输出 JSON）")
    args = parser.parse_args()
    try:
        result = judge(args.query)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:  # pragma: no cover - 判定器不应抛异常
        print(json.dumps({"intent": "ambiguous", "mode": None, "need_clarify": True,
                          "clarify_reasons": [f"判定器异常：{exc}"], "signals": {}}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
