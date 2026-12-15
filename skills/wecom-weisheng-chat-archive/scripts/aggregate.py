#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""确定性会话统计聚合（消费 common_query / conversation_export 的导出结果）。

为什么存在：看板的业务统计（各群消息量、每日趋势、风险关键词命中、活跃分层、
响应指标、占比百分比）此前由 LLM 在原始记录上现算，出现过 57% 算错、242≠246
分项不自洽、错月等问题。本脚本把这些统计下沉为确定性代码，保证：
  - 分项合计 == 总量（comparison / structure 的 expected_total、trend 单序列合计）；
  - 占比百分比精确计算（不再依赖模型心算）；
  - LLM 只需基于本脚本产出的 stats 做叙述与证据选择，不必再碰原始数字。

输入（二选一，兼容真实导出与测试样本）：
  --records-jsonl PATH   真实导出的 records.jsonl（每行一条 normalize 后的消息）
  --groups-json   PATH   测试/样本：顶层含 "groups" 的 JSON（fixture 形态）
可选：
  --manifest PATH        导出 manifest.json（用于交叉核验 total_hits / 会话数）
  --risk KEYWORDS       风险关键词逗号列表（默认内置一套）
  --title / --period    看板标题与周期文案
  --out PATH            输出 dashboard-data JSON（缺省打印到 stdout）
  --benchmark           计时并打印解析+聚合耗时（毫秒）
输出：与 render_dashboard.py 契约兼容的 dashboard-data JSON（不含 actions/source，由 LLM 补充）。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

try:
    from utils import secure_write_json
except ImportError:  # 独立运行时退回普通写
    def secure_write_json(path: Path, value: Any, *, ensure_ascii: bool = False, indent: int | None = 2) -> None:
        path.write_text(json.dumps(value, ensure_ascii=ensure_ascii, indent=indent), encoding="utf-8")
        try:
            path.chmod(0o600)
        except OSError:
            pass


BEIJING = timezone(timedelta(hours=8))
DEFAULT_RISK = ["投诉", "退款", "太贵了", "没人理", "质保", "多久", "催", "差评", "没人回", "不回复"]
TIER_HIGH, TIER_MID = 30, 15  # 头部/腰部阈值（按单群消息量）


def _bj_date(ms: int) -> str:
    try:
        return datetime.fromtimestamp(int(ms) / 1000, BEIJING).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OSError):
        return "unknown"


def _round1(x: float) -> float:
    return round(x + 1e-9, 1)


_STOP_CHARS = (
    "的了是在有和也都您我他她它这那吗吧啊呀呢什么怎么一个我们你们他们可以一下这边这个那个然后就是"
    "如果还是因为所以但是没有已经不要不能需要应该现在今天明天昨天后天时候地方东西事情问题时间大家"
    "自己各位老师同学朋友老板同事客户群里工作手机电话合同发票快递信息车辆保险到期服务今日推荐商品"
    "点击链接查看回复消息引用请点击名片确定发起咨询位好友扫码入群可福利奖品邀请专属客服助理你好"
    "别名响应温馨提示我是本群即可向我后续有任何问题群内欢迎加入详情了解预约到店试驾体验活动优惠"
    "周度主线定期举办报名申请如有其他疑问可随我们将第您处理推荐发送查看了解安排近期关注"
    "马蕾云荇影的金鹏卡加入长龙航空专属专员昵称将全程为欢迎尊敬风险提示每个交易或者石油哈喽"
).strip()
_STOP_WORDS = set(_STOP_CHARS)
_WORD_RE = __import__("re").compile(r"[\u4e00-\u9fff]{2,4}")


def _zh_tokens(text: str, sender_names: set[str]) -> list[str]:
    """粗粒度中文词频提取：过滤停用词与发送人姓名（词云不展示姓名）。"""
    seg = _WORD_RE.findall(text)
    names = sorted({n for n in sender_names if len(n) >= 2}, key=len, reverse=True)
    out = []
    for s in seg:
        if s in _STOP_WORDS or s in sender_names or any(n in s for n in names):
            continue
        if all(c in _STOP_WORDS for c in s):
            continue
        out.append(s)
    return out


# ---------------------------------------------------------------------------
# 真实导出模式：逐行读取 records.jsonl（接口原始字段）
# ---------------------------------------------------------------------------
def aggregate_records(path: Path, risk_words: list[str], *, demo: bool = False) -> dict[str, Any]:
    per_group: dict[str, dict[str, Any]] = defaultdict(lambda: {"total": 0, "customer": 0, "employee": 0, "risk": 0, "first_resp_min": []})
    daily: Counter[str] = Counter()
    total = 0
    risk_counter: Counter[str] = Counter()
    risk_samples: list[dict[str, Any]] = []
    role_counter: Counter[str] = Counter()
    wday_hour: Counter[tuple[int, int]] = Counter()
    word_counter: Counter[str] = Counter()
    sender_names: set[str] = set()
    recs: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        recs.append(rec)
        name = str(rec.get("roomName") or ("群聊·" + str(rec.get("roomid"))[-8:]) or (rec.get("fromName") or rec.get("from") or "unknown"))
        g = per_group[name]
        g["total"] += 1
        if rec.get("is_rb"):
            role = "robot"
        elif rec.get("is_from_ext"):
            role = "customer"
        else:
            sender_info = rec.get("fromInfo") if isinstance(rec.get("fromInfo"), dict) else {}
            role = "customer" if (sender_info.get("externalUserid") or sender_info.get("sassCustomerId")) else "employee"
        role_counter[role] += 1
        if role == "customer":
            g["customer"] += 1
        elif role == "employee":
            g["employee"] += 1
        total += 1
        daily[_bj_date(rec.get("msgtime"))] += 1
        try:
            t = datetime.fromtimestamp(int(rec.get("msgtime")) / 1000, BEIJING)
            wday_hour[(t.weekday(), t.hour)] += 1
        except (TypeError, ValueError, OSError):
            pass
        sender = str(rec.get("fromName") or rec.get("from") or "")
        if sender:
            sender_names.add(sender)
        content = str(rec.get("content") or "")
        for seg in _zh_tokens(content, sender_names):
            word_counter[seg] += 1
        for w in risk_words:
            if w and w in content:
                g["risk"] += 1
                risk_counter[w] += 1
                if len(risk_samples) < 20:
                    risk_samples.append({"keyword": w, "msgtime": rec.get("msgtime"), "content": content[:80], "group": name})
    return _build(per_group, daily, total, risk_counter, risk_samples, None,
                  extra={"role_counter": role_counter, "wday_hour": wday_hour, "word_counter": word_counter, "recs": recs, "demo": demo})


# ---------------------------------------------------------------------------
# 样本/测试模式：fixture 的 groups JSON
# ---------------------------------------------------------------------------
def aggregate_groups_json(path: Path, risk_words: list[str], *, demo: bool = False) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    groups = data.get("groups") or []
    per_group: dict[str, dict[str, Any]] = {}
    daily: Counter[str] = Counter()
    total = 0
    risk_counter: Counter[str] = Counter()
    risk_samples: list[dict[str, Any]] = []
    for g in groups:
        name = str(g.get("name") or "unknown")
        gt = int(g.get("total_messages") or 0)
        per_group[name] = {
            "total": gt,
            "customer": 0,
            "employee": 0,
            "risk": len(g.get("risk_hits") or []),
            "within_2h": int(g.get("within_2h_reply") or 0),
            "avg_resp": int(g.get("avg_first_response_min") or 0),
        }
        total += gt
        for d, c in (g.get("daily_counts") or {}).items():
            daily[d] += int(c)
        for rh in g.get("risk_hits") or []:
            kw = rh.get("keyword") or "提示"
            risk_counter[kw] += 1
            risk_samples.append({"keyword": kw, "msgtime": rh.get("msgtime"), "content": str(rh.get("content") or "")[:80]})
    return _build(per_group, daily, total, risk_counter, risk_samples, groups, extra={"demo": demo})


# ---------------------------------------------------------------------------
# 公共：由 per_group / daily 生成自洽看板 JSON
# ---------------------------------------------------------------------------
def _build(per_group: dict[str, dict[str, Any]], daily: Counter[str], total: int,
           risk_counter: Counter[str], risk_samples: list[dict[str, Any]], groups_meta: list[dict[str, Any]] | None,
           *, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    extra = extra or {}
    role_counter: Counter[str] = extra.get("role_counter") or Counter()
    wday_hour: Counter[tuple[int, int]] = extra.get("wday_hour") or Counter()
    word_counter: Counter[str] = extra.get("word_counter") or Counter()
    # 各群消息量（降序）；群名：真实数据展示真实群名，仅 --demo 示例数据脱敏为「专属服务群·N」
    ranked = sorted(per_group.items(), key=lambda kv: (-kv[1]["total"], kv[0]))
    ordered_groups = [n for n, _ in ranked]
    group_alias = ({n: f"专属服务群·{i + 1}" for i, n in enumerate(ordered_groups)} if bool(extra.get("demo")) else {n: n for n in ordered_groups})
    comparison_items = [{"label": group_alias[n], "value": v["total"]} for n, v in ranked]
    comparison_sum = sum(i["value"] for i in comparison_items)

    # 每日趋势（按日期升序）
    labels = sorted(daily.keys())
    trend_values = [daily[d] for d in labels]
    trend_sum = sum(trend_values)

    # 活跃分层（按单群消息量）
    tiers = {"头部(≥%d)" % TIER_HIGH: 0, "腰部(%d-%d)" % (TIER_MID, TIER_HIGH - 1): 0, "长尾(<%d)" % TIER_MID: 0}
    for n, v in ranked:
        t = v["total"]
        if t >= TIER_HIGH:
            tiers["头部(≥%d)" % TIER_HIGH] += t
        elif t >= TIER_MID:
            tiers["腰部(%d-%d)" % (TIER_MID, TIER_HIGH - 1)] += t
        else:
            tiers["长尾(<%d)" % TIER_MID] += t
    structure_items = [{"label": k, "value": val, "pct": _round1(val / total * 100) if total else 0.0} for k, val in tiers.items()]
    structure_sum = sum(t["value"] for t in structure_items)

    # 风险
    risk_groups = sum(1 for v in per_group.values() if v["risk"] > 0)
    risk_messages = sum(risk_counter.values())

    # 响应（仅在 groups 模式有 within_2h / avg_resp）
    if groups_meta is not None:
        w2h = sum(int(g.get("within_2h_reply") or 0) for g in groups_meta)
        avg_resp = _round1(sum(int(g.get("avg_first_response_min") or 0) for g in groups_meta) / len(groups_meta)) if groups_meta else 0.0
        w2h_pct = _round1(w2h / total * 100) if total else 0.0
    else:
        w2h = 0
        avg_resp = 0.0
        w2h_pct = 0.0

    # 关键占比（精确计算，杜绝模型心算 slip）
    top5 = sum(v["total"] for _, v in ranked[:5])
    top5_pct = _round1(top5 / total * 100) if total else 0.0
    top3 = sum(v["total"] for _, v in ranked[:3])
    top3_pct = _round1(top3 / total * 100) if total else 0.0

    # 发言角色构成（互斥：员工/客户/机器人）
    _role_labels = {"employee": "员工", "customer": "客户", "robot": "机器人"}
    role_items = [{"label": _role_labels[r], "value": role_counter[r], "tone": "growth" if _role_labels[r] == "员工" else ("positive" if _role_labels[r] == "客户" else "neutral")} for r in ("employee", "customer", "robot") if role_counter.get(r)]
    # 星期×24时活跃热力
    heat_values = [[wday_hour.get((y, x), 0) for x in range(24)] for y in range(7)]
    # 高频话题词云（已排除姓名与停用词），最多 30
    wc_items = [{"label": k, "value": v} for k, v in word_counter.most_common(30) if v > 0]
    # 风险命中明细（群名脱敏），最多 12 条
    risk_table_rows = []
    for s in risk_samples[:12]:
        try:
            ts = datetime.fromtimestamp(int(s["msgtime"]) / 1000, BEIJING).strftime("%Y-%m-%d %H:%M")
        except (TypeError, ValueError, OSError):
            ts = ""
        risk_table_rows.append([group_alias.get(s.get("group") or "", "群聊·未知"), ts, s["keyword"], s["content"]])

    dashboard = {
        "title": "客户群经营看板（聚合）",
        "mode": "dashboard",
        # 数据来源标记：render_dashboard 对数字型组件强制校验该标记，
        # 保证看板里的每个数字都来自本脚本（确定性聚合），禁止模型手填。
        "aggregate": {
            "produced_by": "aggregate.py",
            "self_consistent": True,
            "schema": "dashboard-data",
        },
        "pie": {
            "title": "发言构成（员工 / 客户 / 机器人）",
            "note": "按消息发送方角色统计",
            "items": role_items,
        },
        "heatmap": {
            "title": "活跃时段分布（星期 × 小时，北京时间）",
            "note": "颜色越深消息越集中",
            "unit": "条",
            "x_labels": [f"{h:02d}" for h in range(24)],
            "y_labels": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
            "values": heat_values,
        },
        "wordcloud": {
            "title": "群聊高频话题",
            "note": "已排除姓名与常用停用词；词频不代表需求强度或成交意向",
            "unit": "次",
            "items": wc_items,
        },
        "risk_table": {
            "title": "风险关键词命中明细",
            "columns": ["群（脱敏）", "时间", "关键词", "原文摘录"],
            "rows": risk_table_rows,
        },
        "metrics": [
            {"label": "会话总数", "value": total},
            {"label": "覆盖客户群", "value": len(per_group)},
            {"label": "风险命中群", "value": risk_groups},
            {"label": "风险消息数", "value": risk_messages},
            {"label": "2h内响应占比", "value": f"{w2h_pct}%"},
            {"label": "平均首响(分)", "value": avg_resp},
        ],
        "comparison": {
            "title": "各群消息量",
            "expected_total": comparison_sum,
            "items": comparison_items,
        },
        "trend": {
            "title": "每日消息量",
            "labels": labels,
            "series": [{"name": "消息量", "values": trend_values}],
        },
        "structure": {
            "title": "活跃分层（按单群消息量）",
            "expected_total": structure_sum,
            "items": structure_items,
        },
        "risk_hits": [
            {"keyword": k, "count": c, "samples": [s for s in risk_samples if s["keyword"] == k][:3]}
            for k, c in risk_counter.most_common()
        ],
        "stats": {
            "total_messages": total,
            "group_count": len(per_group),
            "comparison_sum": comparison_sum,
            "trend_sum": trend_sum,
            "structure_sum": structure_sum,
            "top3_messages": top3,
            "top3_pct": top3_pct,
            "top5_messages": top5,
            "top5_pct": top5_pct,
            "risk_groups": risk_groups,
            "risk_messages": risk_messages,
            "within_2h_reply": w2h,
            "within_2h_pct": w2h_pct,
            "avg_first_response_min": avg_resp,
        },
    }

    # 自洽护栏：任何分项合计不等于总量都直接失败，而非静默产错
    if comparison_sum != total or trend_sum != total or structure_sum != total:
        raise ValueError(
            f"聚合不自洽：total={total} 但 comparison_sum={comparison_sum} / trend_sum={trend_sum} / structure_sum={structure_sum}"
        )
    return dashboard


def main() -> int:
    p = argparse.ArgumentParser(description="确定性会话统计聚合（消费导出结果，产出自洽看板 JSON）")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--records-jsonl", help="真实导出的 records.jsonl")
    src.add_argument("--groups-json", help="测试/样本：含 groups 的 JSON（fixture 形态）")
    p.add_argument("--manifest", help="导出 manifest.json（交叉核验，可选）")
    p.add_argument("--risk", default=",".join(DEFAULT_RISK), help="风险关键词逗号列表")
    p.add_argument("--title")
    p.add_argument("--period")
    p.add_argument("--out", help="输出 dashboard JSON 路径（缺省打印 stdout）")
    p.add_argument("--demo", action="store_true", help="示例/演示数据：群名脱敏为「专属服务群·N」（真实数据默认展示真实群名）")
    p.add_argument("--benchmark", action="store_true", help="计时并打印解析+聚合耗时（毫秒）")
    args = p.parse_args()

    risk_words = [w.strip() for w in args.risk.split(",") if w.strip()]
    t0 = time.perf_counter()
    demo_flag = bool(args.demo)
    if args.records_jsonl:
        dashboard = aggregate_records(Path(args.records_jsonl).expanduser().resolve(), risk_words, demo=demo_flag)
    else:
        dashboard = aggregate_groups_json(Path(args.groups_json).expanduser().resolve(), risk_words, demo=demo_flag)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    if args.title:
        dashboard["title"] = args.title
    if args.period:
        dashboard["period"] = args.period

    if args.manifest:
        try:
            manifest = json.loads(Path(args.manifest).expanduser().resolve().read_text(encoding="utf-8"))
            manifest_total = manifest.get("fetched_messages") or manifest.get("total_hits")
            if isinstance(manifest_total, int) and manifest_total != dashboard["stats"]["total_messages"]:
                print(f"[warn] manifest 总量 {manifest_total} 与聚合 {dashboard['stats']['total_messages']} 不一致", file=sys.stderr)
        except (OSError, json.JSONDecodeError):
            pass

    payload = json.dumps(dashboard, ensure_ascii=False, indent=2)
    if args.out:
        secure_write_json(Path(args.out).expanduser().resolve(), dashboard)
        print(f"已写出 {args.out} | total={dashboard['stats']['total_messages']} | 自洽校验通过", file=sys.stderr)
    else:
        print(payload)
    if args.benchmark:
        print(f"[benchmark] 解析+聚合耗时 {elapsed_ms:.2f} ms（输入 {dashboard['stats']['group_count']} 群 / {dashboard['stats']['total_messages']} 条）", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
