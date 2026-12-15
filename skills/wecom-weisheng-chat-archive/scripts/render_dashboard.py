import html
import json
import math
import os
import sys
from pathlib import Path

COLORS = {'growth': '#2D60E0', 'positive': '#19B98C', 'risk': '#EB7954', 'neutral': '#8593A8'}

def esc(value):
    """转义为可直接嵌入 HTML 的文本。

    守卫三类会污染产出的输入：
    - None / 非有限浮点数（NaN、Infinity）→ 统一显示「暂无数据」，不显示 nan/inf 之类的原始字面量；
    - 布尔值 → 显示「是/否」，避免出现英文 True/False；
    - 容器类型（dict/list/tuple/set）→ 属于看板数据组装错误，直接报错，不静默输出 Python repr。
    """
    if value is None:
        return '暂无数据'
    if isinstance(value, bool):
        return '是' if value else '否'
    if isinstance(value, (dict, list, tuple, set)):
        raise ValueError(f'文本字段只接受标量，收到 {type(value).__name__}；请检查看板数据组装是否把对象当成了文本')
    if isinstance(value, float) and not math.isfinite(value):
        return '暂无数据'
    return html.escape(str(value), quote=True)

def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('图表值必须为有限数字或 null')
    return value

def panel(title, body):
    return f'<section class="card"><h2>{esc(title)}</h2>{body}</section>'

def rich_charts(data, as_items=False):
    panels = []
    pie = data.get('pie')
    if pie:
        items = pie['items']
        vals = [number(i['value']) for i in items]
        if not 1 <= len(items) <= 4 or any(v < 0 for v in vals):
            raise ValueError('饼图需要一至四个非负互斥类别')
        total, angle, paths, rows = sum(vals), -math.pi / 2, '', ''
        for index, (item, value) in enumerate(zip(items, vals)):
            color = COLORS.get(item.get('tone'), list(COLORS.values())[index])
            share = value / total if total else 0
            end = angle + share * math.tau
            if share == 1:
                paths += f'<circle cx="130" cy="130" r="100" fill="{color}"><title>{esc(item["label"])}：{esc(value)}</title></circle>'
            elif share > 0:
                x1, y1 = 130 + 100 * math.cos(angle), 130 + 100 * math.sin(angle)
                x2, y2 = 130 + 100 * math.cos(end), 130 + 100 * math.sin(end)
                paths += f'<path d="M130,130 L{x1:.3f},{y1:.3f} A100,100 0 {int(share > .5)},1 {x2:.3f},{y2:.3f} Z" fill="{color}" stroke="white" stroke-width="2"><title>{esc(item["label"])}：{esc(value)}（{share*100:.1f}%）</title></path>'
            angle = end
            rows += f'<div class="structure-row"><span><i style="background:{color}"></i>{esc(item["label"])}</span><b>{esc(value)}</b><span class="muted">{share*100:.1f}%</span></div>'
        chart = f'<svg role="img" aria-label="{esc(pie["title"])}" viewBox="0 0 260 260">{paths}</svg>' if total else '<p class="muted">合计为零，暂无可展示的占比。</p>'
        panels.append(panel(pie['title'], '<div class="pie-layout">' + chart + '<div>' + rows + '</div></div>' + f'<p class="muted">{esc(pie.get("note", "互斥类别占比；不代表客户质量。"))}</p>'))
    heat = data.get('heatmap')
    if heat:
        xs, ys, matrix = heat['x_labels'], heat['y_labels'], heat['values']
        if not xs or not ys or len(matrix) != len(ys) or any(len(row) != len(xs) for row in matrix):
            raise ValueError('热力图行列与标签必须一致且非空')
        vals = [number(v) for row in matrix for v in row if v is not None]
        if any(v < 0 for v in vals):
            raise ValueError('热力图统计值不能为负')
        maximum = max([0] + vals)
        cells = ''
        for label, row in zip(ys, matrix):
            cells += '<tr><th scope="row">' + esc(label) + '</th>'
            for x_label, value in zip(xs, row):
                ratio = value / maximum if value is not None and maximum else 0
                rgb = tuple(round(a + (b-a)*ratio) for a, b in zip((236,240,247),(45,96,224)))
                background = '#F0F2F5' if value is None else f'rgb{rgb}'
                foreground = 'white' if ratio > .55 else '#586A84'
                tip = f'{label} · {x_label}：{value if value is not None else "暂无数据"} {heat.get("unit", "")}'
                cells += f'<td class="{"missing" if value is None else "heat-cell"}" style="background:{background};color:{foreground}" title="{esc(tip)}" aria-label="{esc(tip)}">{"—" if value is None else ""}</td>'
            cells += '</tr>'
        heading = ''.join(f'<th scope="col">{esc(x)}</th>' for x in xs)
        swatches = ''.join(f'<i style="background:rgb{tuple(round(a+(b-a)*r/6) for a,b in zip((236,240,247),(45,96,224)))}"></i>' for r in range(7))
        missing = len(xs)*len(ys) - len(vals)
        total = (f'共 {esc(sum(vals))} {esc(heat.get("unit", ""))}' if not missing
                 else f'已知 {esc(sum(vals))} {esc(heat.get("unit", ""))} · {missing}/{len(xs)*len(ys)} 个区间缺失，非全量')
        panels.append(panel(heat['title'], f'<div class="heat-total muted">{total}</div><div class="table-wrap"><table class="heatmap"><thead><tr><th></th>{heading}</tr></thead><tbody>{cells}</tbody></table></div><div class="heat-key"><span>少</span><div class="heat-swatches">{swatches}</div><span>多</span><span>最大 {esc(maximum)} {esc(heat.get("unit", ""))} · — 表示缺失</span></div><p class="muted">{esc(heat.get("note", "悬停查看数值；色阶按当前数据最大值缩放。"))}</p>').replace('class="card"', 'class="card chart-wide"', 1))
    cloud = data.get('wordcloud')
    if cloud:
        items = cloud['items']
        vals = [number(i['value']) for i in items]
        if len(items) > 40 or any(v < 0 for v in vals):
            raise ValueError('词云最多四十项，权重不能为负')
        ordered = sorted(zip(items, vals), key=lambda pair: (-pair[1], str(pair[0]['label'])))
        maximum = max([1] + vals)
        words = ''.join(f'<span style="font-size:{12+18*math.sqrt(v/maximum):.1f}px;color:{list(COLORS.values())[index%4]}" title="{esc(item["label"])}：{esc(v)} {esc(cloud.get("unit", "次"))}">{esc(item["label"])}<small>{esc(v)}</small></span>' for index, (item,v) in enumerate(ordered) if v > 0)
        panels.append(panel(cloud['title'], '<div class="wordcloud">' + (words or '<p>暂无正权重关键词</p>') + '</div>' + f'<p class="muted">{esc(cloud.get("note", "字号表示关键词权重，悬停查看数值；不代表情绪或因果。"))}</p>'))
    if as_items:
        return panels
    return chart_layout(panels)

def chart_layout(items):
    ordinary = [item for item in items if 'class="card chart-wide"' not in item]
    wide = [item for item in items if 'class="card chart-wide"' in item]
    rows = []
    for index in range(0, len(ordinary), 2):
        pair = ordinary[index:index+2]
        rows.append('<div class="chart-row' + (' chart-row-single' if len(pair) == 1 else '') + '">' + ''.join(pair) + '</div>')
    rows.extend('<div class="chart-row chart-row-single">' + item + '</div>' for item in wide)
    return '<div class="chart-area">' + ''.join(rows) + '</div>' if rows else ''

def _validate_consistency(data):
    """看板数据内部数字自洽护栏。

    渲染器不是计算器，但必须拦截明显不自洽：趋势分项合计与总量指标不一致，
    或分类横条合计与声明的成员/总量冲突——避免「看起来漂亮、数字对不上」的看板流出。

    设计上**精度优先**，不误伤合法的不同口径指标：
    - 规则 1：单序列趋势（如「每日消息量」）合计，若与某一「总/合计/全量/总量」类指标冲突则报错
      （双序列趋势如「客户消息/员工消息」各自独立，不强制等于某个总数，跳过）；
    - 规则 2（显式声明）：若 comparison / trend 自带 `expected_total`，则分项合计必须等于声明总量
      （供模型自我锁死「分项之和 == 宣称总量」这类易错点，不声明则不检查，绝不误伤）。
    """
    errors = []
    comp = data.get('comparison')
    trend = data.get('trend')
    metrics = data.get('metrics', [])

    def is_total_label(lbl):
        return any(k in (lbl or '') for k in ('总', '合计', '全量', '累计', '总计', '总量'))

    metric_totals = [
        (str(m.get('label', '')), m.get('value'))
        for m in metrics
        if isinstance(m.get('value'), (int, float)) and is_total_label(str(m.get('label', '')))
    ]
    tol = lambda a: max(1, 0.01 * abs(a))

    # 规则 1：单序列趋势合计 vs 总量指标
    if trend and trend.get('series') and len(trend['series']) == 1 and trend['series'][0].get('values'):
        svals = [v for v in trend['series'][0]['values'] if isinstance(v, (int, float))]
        if svals:
            tsum = sum(svals)
            for lbl, t in metric_totals:
                if abs(tsum - t) > tol(t):
                    errors.append(f'趋势单序列合计 {tsum} 与指标「{lbl}」{t} 不自洽（应属同一总量）')

    # 规则 2：显式声明的总量必须等于分项合计
    if comp and comp.get('items'):
        try:
            csum = sum(number(i['value']) for i in comp['items'])
        except Exception:
            csum = None
        et = comp.get('expected_total')
        if csum is not None and isinstance(et, (int, float)) and abs(csum - et) > tol(et):
            errors.append(f'分类合计 {csum} 与声明总量 {et} 不一致')
    if trend and isinstance(trend.get('expected_total'), (int, float)) and trend.get('series'):
        allsum = sum(v for s in trend['series'] for v in s.get('values', []) if isinstance(v, (int, float)))
        et = trend['expected_total']
        if abs(allsum - et) > tol(et):
            errors.append(f'趋势合计 {allsum} 与声明总量 {et} 不一致')

    if errors:
        raise ValueError('看板数据内部数字不自洽：' + '；'.join(errors))


# 数字型组件：这些组件的数值必须来自 aggregate.py 的确定性统计，
# 禁止模型凭感觉手填。凡出现任一数字型组件，就要求数据带 aggregate 来源标记；
# demo（样式演示）豁免，因为它的数字是虚构的。
NUMERIC_COMPONENTS = ('metrics', 'comparison', 'trend', 'structure', 'pie', 'heatmap', 'wordcloud', 'funnel', 'execution')


def _require_aggregate_source(data):
    """数据来源硬校验：数字型组件必须来自 aggregate.py。

    这是「禁止手填数字」的执行闸门——模型只能把 aggregate.py 产出的
    dashboard-data JSON 交给渲染器，渲染器据此拒绝来源不明的数字。
    纯文本看板（只有 sections/highlights/actions）不受此限。
    """
    if data.get('demo'):
        return
    if not any(data.get(key) for key in NUMERIC_COMPONENTS):
        return
    marker = data.get('aggregate')
    if not isinstance(marker, dict) or marker.get('produced_by') != 'aggregate.py':
        raise ValueError(
            '看板包含数字型组件，但缺少 aggregate.py 数据来源标记：'
            '数字必须由 `python3 scripts/aggregate.py` 确定性产出，禁止模型手填。'
        )


def render(data):
    _validate_consistency(data)  # T17：先校验数字内部自洽，不自洽直接受控失败而非静默渲染
    _require_aggregate_source(data)  # T18：数字必须来自 aggregate.py，禁止手填
    highlights = ''.join(f'<div class="highlight"><span class="eyebrow">{esc(h.get("label", "本期观察"))}</span><h3>{esc(h["title"])}</h3><p>{esc(h["text"])}</p></div>' for h in data.get('highlights', []))
    summary = '<section class="summary" aria-label="重点内容"><div class="highlight-grid">' + highlights + '</div></section>' if highlights else ''
    extra = []
    funnel = data.get('funnel')
    if funnel:
        stages = funnel['items']
        counts = [number(i['value']) for i in stages]
        if any(v < 0 for v in counts) or any(b > a for a, b in zip(counts, counts[1:])):
            raise ValueError('漏斗必须为同口径非负且递减的人数')
        maximum = max([1] + counts)
        rows = ''.join(f'<div class="funnel-row"><span>{esc(i["label"])}</span><div class="funnel-stage" style="width:{max(2,v/maximum*100):.2f}%">{esc(v)}</div></div>' for i, v in zip(stages, counts))
        extra.append(panel(funnel['title'], rows + f'<p class="muted">{esc(funnel.get("note", "同一客群与统计周期的阶段人数"))}</p>'))
    structure = data.get('structure')
    if structure:
        items = structure['items']
        vals = [number(i['value']) for i in items]
        if len(vals) > 4 or any(v < 0 for v in vals):
            raise ValueError('结构最多四项且非负')
        total = sum(vals)
        stack, rows = '', ''
        for i, v in zip(items, vals):
            color = COLORS.get(i.get('tone'), COLORS['neutral'])
            share = v / total * 100 if total else 0
            stack += f'<div style="width:{share:.2f}%;background:{color}"></div>'
            rows += f'<div class="structure-row"><span><i style="background:{color}"></i>{esc(i["label"])}</span><b>{esc(v)}</b><span class="muted">{share:.1f}%</span></div>'
        extra.append(panel(structure['title'], f'<div class="structure-total">{esc(total)}<span> 总量</span></div><div class="stack">{stack}</div>{rows}'))
    execution = data.get('execution')
    if execution:
        rows = ''
        for item in execution['items']:
            done, target = number(item['done']), number(item['target'])
            if done < 0 or target < 0 or done > target:
                raise ValueError('执行数量必须满足 0 ≤ done ≤ target')
            pct = done / target * 100 if target else 0
            rows += f'<div class="execution-row"><div><b>{esc(item["label"])}</b><span class="muted">{esc(done)} / {esc(target)} 已执行</span></div><div class="track"><div style="width:{pct:.2f}%;background:#19B98C"></div></div></div>'
        extra.append(panel(execution['title'], rows))
    metrics = '<div class="metrics">' + ''.join(
        f'<section class="card metric" title="{esc(m.get("note", ""))}"><div class="muted">{esc(m["label"])}</div><strong>{esc(m.get("value"))}</strong><span>{esc(m.get("unit", "")) if m.get("value") is not None else ""}</span></section>'
        for m in data.get('metrics', [])) + '</div>'
    charts = []
    trend = data.get('trend')
    if trend:
        labels, series = trend['labels'], trend['series']
        if not labels or len(series) > 4:
            raise ValueError('趋势需有标签，最多四条序列')
        values = []
        for s in series:
            if len(s['values']) != len(labels):
                raise ValueError('标签与数据长度不一致')
            values.extend(number(v) for v in s['values'] if v is not None)
        top = max([0] + values)
        bottom = min([0] + values)
        if top == bottom:
            top = bottom + 1
        def x(i):
            return 58 + i * 540 / max(1, len(labels) - 1)
        def y(v):
            return 212 - (v - bottom) / (top - bottom) * 164
        svg = '<svg role="img" aria-label="' + esc(trend['title']) + '" viewBox="0 0 640 260">'
        for i in range(5):
            yy = 48 + i * 41
            val = top - i * (top - bottom) / 4
            svg += f'<line x1="58" x2="598" y1="{yy}" y2="{yy}" stroke="#E4EAF3"/><text x="48" y="{yy+4}" text-anchor="end">{val:.1f}</text>'
        for i, label in enumerate(labels):
            svg += f'<text x="{x(i)}" y="239" text-anchor="middle">{esc(label)}</text>'
        legend = ''
        for s in series:
            color = COLORS.get(s.get('tone'), COLORS['growth'])
            path, segment = [], False
            for i, v in enumerate(s['values']):
                if v is None:
                    segment = False
                    continue
                path.append(f'{"L" if segment else "M"}{x(i):.2f},{y(v):.2f}')
                segment = True
                svg += f'<circle cx="{x(i)}" cy="{y(v)}" r="3" fill="{color}"><title>{esc(labels[i])} · {esc(s["name"])}：{esc(v)}</title></circle>'
            svg += f'<path d="{" ".join(path)}" fill="none" stroke="{color}" stroke-width="2.5"/>'
            legend += f'<span><i style="background:{color}"></i>{esc(s["name"])}</span>'
        svg += '</svg>'
        missing = '<p class="muted">缺失数据处折线断开；没有数据的序列不绘制。</p>' if any(v is None for s in series for v in s['values']) else ''
        charts.append(panel(trend['title'], f'<div class="legend">{legend}</div><div class="chart">{svg}</div>{missing}'))
    comp = data.get('comparison')
    if comp:
        items = comp['items']
        nums = [number(i['value']) for i in items]
        if any(v < 0 for v in nums):
            raise ValueError('分类横条值不能为负')
        maximum = max([1] + nums)
        bars = ''.join(f'<div class="bar-row"><span>{esc(i["label"])}</span><div class="track"><div style="width:{v/maximum*100:.2f}%"></div></div><b>{esc(v)}</b></div>' for i, v in zip(items, nums))
        charts.append(panel(comp['title'], bars or '<p>暂无数据</p>'))
    text = ''.join(panel(s['title'], f'<p class="body-text">{esc(s["text"])}</p>') for s in data.get('sections', []))
    plots = chart_layout(charts + rich_charts(data, as_items=True))
    table = data.get('table')
    details = ''
    if table:
        columns, table_rows = table.get('columns'), table.get('rows')
        if not isinstance(columns, list) or not columns:
            raise ValueError('表格 columns 必须是非空数组')
        if not isinstance(table_rows, list):
            raise ValueError('表格 rows 必须是二维数组')
        if any(not isinstance(row, list) or len(row) != len(columns) for row in table_rows):
            raise ValueError(f'表格每一行的列数必须与 columns 一致（{len(columns)} 列）')
        heading = ''.join(f'<th>{esc(c)}</th>' for c in columns)
        rows = ''.join('<tr>' + ''.join(f'<td>{esc(v)}</td>' for v in row) + '</tr>' for row in table_rows)
        details = panel(table['title'], f'<div class="table-wrap"><table><thead><tr>{heading}</tr></thead><tbody>{rows}</tbody></table></div>')
    actions = panel('下一步建议', '<ol>' + ''.join(f'<li>{esc(a)}</li>' for a in data.get('actions', [])) + '</ol>') if data.get('actions') else ''
    css = '''*{box-sizing:border-box}body{margin:0;background:#F4F7FC;color:#172033;font:14px/1.7 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}main{max-width:1200px;margin:auto;padding:28px 24px}header{border-top:4px solid #2D60E0;padding:24px 0}h1{font-size:28px;line-height:1.4;margin:8px 0}h2{font-size:18px;margin:0 0 18px}p{margin:8px 0}.brand{color:#2D60E0;font-weight:600}.muted{color:#66758C;font-size:12px}.source{padding:12px 16px;background:#EAF0FF;border-radius:8px;margin-bottom:20px}.card{background:#fff;border:1px solid #E4EAF3;border-radius:12px;padding:24px;margin-bottom:16px;min-width:0}.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}.metric strong{font-size:30px;line-height:1.5;display:inline-block;margin:8px 6px 0 0}.metric span{color:#66758C}.charts{display:grid;grid-template-columns:1.5fr 1fr;gap:16px}.chart{overflow-x:auto}.chart svg{width:100%;min-width:450px;display:block}.chart text{font-size:11px;fill:#66758C}.legend{display:flex;flex-wrap:wrap;gap:16px;color:#66758C;font-size:12px}.legend i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}.bar-row{display:grid;grid-template-columns:90px 1fr 48px;gap:12px;align-items:center;margin:22px 0}.bar-row b{text-align:right}.track{height:10px;background:#F0F4FA;border-radius:5px;overflow:hidden}.track div{height:100%;background:#2D60E0;border-radius:5px}.body-text{white-space:pre-wrap}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;text-align:left}th{background:#F5F7FB;color:#66758C;font-weight:500}th,td{padding:12px 16px;border-bottom:1px solid #E4EAF3;white-space:nowrap}li{margin:8px 0}footer{text-align:center;color:#8593A8;font-size:12px;padding:16px}.demo{display:inline-block;color:#966400;background:#FFF0C2;border-radius:5px;padding:3px 10px;margin-left:8px}@media(max-width:850px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.charts{grid-template-columns:1fr}}@media(max-width:480px){main{padding:16px 12px}.card{padding:18px}h1{font-size:24px}.metric strong{font-size:26px}.bar-row{grid-template-columns:75px 1fr 42px;gap:8px}}@media print{body{background:white}main{max-width:none}.card{break-inside:avoid}.charts{display:block}}'''
    mode = data.get('mode', 'report')
    if mode not in ('dashboard', 'report'):
        raise ValueError('mode 必须为 dashboard/report')
    extra_panels = '<div class="extra-panels">' + ''.join(extra) + '</div>' if extra else ''
    # 版式：首屏即结论与动作（重点观察 → 下一步建议），明细与边界在后；
    # 与 insight-and-action-playbook 第四节「看板输出的首屏即结论，口径与边界收拢到一处」对齐。
    content = summary + actions + metrics + plots + extra_panels + text if mode == 'dashboard' else summary + actions + text + metrics + plots + extra_panels
    css += '''header{position:relative;border-top:0;border-bottom:1px solid #DDE5F2;margin-bottom:22px;padding:8px 0 24px}header .brand{font-size:13px;letter-spacing:.5px}h1{font-size:30px;letter-spacing:-.5px;margin-top:14px}header>p{color:#66758C}.card{box-shadow:0 3px 14px rgba(28,54,103,.025);border-color:#E7ECF4}h2{font-size:16px;display:flex;align-items:center}h2:before{content:"";width:3px;height:15px;background:#2D60E0;border-radius:2px;margin-right:9px}.metric{position:relative;overflow:hidden;padding:20px 22px}.metric:before{content:"";position:absolute;top:0;left:0;right:0;height:3px;background:#2D60E0}.metric:nth-child(2):before{background:#EB7954}.metric:nth-child(3):before{background:#19B98C}.metric:nth-child(4):before{background:#8593A8}.metric strong{font-variant-numeric:tabular-nums;font-weight:650}.summary{background:#EAF0FF;border:1px solid #DCE6FF;border-radius:14px;padding:24px;margin-bottom:24px}.summary h2{font-size:22px;margin:6px 0 20px}.summary h2:before{display:none}.eyebrow{color:#2D60E0;font-size:11px;letter-spacing:1px;font-weight:600}.highlight-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}.highlight+.highlight{border-left:1px solid #CFDBF5;padding-left:24px}.highlight h3{font-size:16px;margin:7px 0;color:#172033}.highlight p{font-size:13px;color:#586A84;margin:0}.extra-panels{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.funnel-row{margin:14px 0}.funnel-row>span{font-size:12px;color:#66758C}.funnel-stage{height:29px;min-width:40px;text-align:center;background:#2D60E0;color:white;border-radius:4px;font-size:12px;line-height:29px;margin-top:5px}.funnel-row:nth-child(2) .funnel-stage{background:#527CE8}.funnel-row:nth-child(3) .funnel-stage{background:#7899EF}.structure-total{font-size:30px;font-weight:650;margin:10px 0}.structure-total span{font-size:12px;color:#66758C;font-weight:400}.stack{display:flex;height:14px;border-radius:7px;overflow:hidden;background:#F0F4FA;margin:15px 0 22px}.structure-row{display:grid;grid-template-columns:1fr 60px 55px;align-items:center;font-size:13px;margin:14px 0}.structure-row i{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:7px}.structure-row b,.structure-row>.muted{text-align:right}.execution-row{margin:22px 0}.execution-row>div:first-child{display:flex;justify-content:space-between;gap:8px;margin-bottom:9px;font-size:13px}.table-wrap th{font-size:12px}.table-wrap tbody tr:hover{background:#F7FAFF}ol{padding-left:23px}li::marker{color:#2D60E0;font-weight:600}.body-text{color:#586A84}@media(max-width:950px){.extra-panels{grid-template-columns:1fr 1fr}}@media(max-width:650px){.highlight-grid,.extra-panels{grid-template-columns:1fr}.highlight+.highlight{border-left:0;border-top:1px solid #CFDBF5;padding:16px 0 0}.highlight-grid{gap:16px}.summary{padding:20px}h1{font-size:25px}}'''
    css += '.summary{background:#FFFFFF;border-color:#E7ECF4}.highlight+.highlight{border-color:#E4EAF3}.metric:before{display:none}'
    css += '''.rich-charts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.rich-charts>.card:nth-child(2){grid-column:1/-1;grid-row:2}.pie-layout{display:grid;grid-template-columns:minmax(140px,1fr) minmax(160px,1fr);gap:20px;align-items:center}.pie-layout svg{width:100%;max-width:240px;display:block;margin:auto}.heatmap{border-collapse:separate;border-spacing:5px;width:100%}.heatmap th{background:transparent;border:0;padding:7px;font-size:12px}.heatmap td{text-align:center;border:0;border-radius:5px;padding:10px 14px;font-variant-numeric:tabular-nums}.heat-key{display:flex;align-items:center;flex-wrap:wrap;gap:10px;font-size:12px;color:#66758C;margin-top:12px}.heat-key i{height:8px;width:100px;background:linear-gradient(90deg,#EFF4FF,#2D60E0);border-radius:4px}.wordcloud{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:14px 20px;min-height:240px;padding:20px 0}.wordcloud span{font-weight:600;line-height:1.4;overflow-wrap:anywhere;max-width:100%}.wordcloud small{font-size:10px;color:#8593A8;margin-left:4px;font-weight:400}@media(max-width:850px){.rich-charts{grid-template-columns:1fr}.rich-charts>.card:nth-child(2){grid-column:auto;grid-row:auto}}@media(max-width:480px){.pie-layout{grid-template-columns:1fr}.wordcloud{min-height:180px}}'''
    css += 'main{padding-top:20px}header{padding:0 0 16px;margin-bottom:16px}header h1{margin:0 0 6px}header>p{margin:0}header>.muted{margin-top:8px}.heatmap{table-layout:fixed;min-width:900px;border-spacing:3px}.heatmap th{font-size:10px;padding:0 0 4px}.heatmap th:first-child{width:36px}.heatmap td{height:40px;padding:0;border-radius:3px}.heatmap td:hover{outline:2px solid #2D60E0;outline-offset:-2px}.heat-total{text-align:right;margin:-12px 0 8px}.heat-key{justify-content:flex-end;gap:6px}.heat-swatches{display:flex;gap:3px}.heat-swatches i{width:13px;height:13px;border-radius:2px;background:none}.heat-key>span:last-child{margin-left:10px}@media(max-width:480px){main{padding-top:16px}}'
    css += '.wordcloud{min-height:220px;gap:10px 14px;padding:8px 0;align-content:center}.pie-layout svg{max-width:260px}@media(max-width:480px){.wordcloud{min-height:180px}}'
    css += '''.chart-area{container-type:inline-size;container-name:charts}.chart-row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-items:stretch;margin-bottom:16px}.chart-row>.card{margin-bottom:0;min-width:0;width:auto}.chart-row-ratio{grid-template-columns:minmax(0,3fr) minmax(0,2fr)}.chart-row-single{grid-template-columns:minmax(0,1fr)}.chart-row .chart svg{min-width:0}.chart-row .pie-layout{grid-template-columns:minmax(120px,1fr) minmax(150px,1fr);gap:12px}.bar-row>span{overflow-wrap:anywhere}@container charts (max-width:850px){.chart-row{grid-template-columns:minmax(0,1fr)}}@container charts (max-width:480px){.chart-row .pie-layout{grid-template-columns:1fr}}@supports not (container-type:inline-size){@media(max-width:850px){.chart-row{grid-template-columns:1fr}}}@media print{.chart-row{grid-template-columns:1fr;break-inside:avoid}}'''
    demo_note = '模拟数据 · 样式演示。' if data.get('demo') else ''
    # 来源声明（口径与边界）收拢到末尾一处，不占位首屏：置于明细之后、footer 之前。
    source_block = f'<div class="source">{demo_note}{esc(data.get("source", "未提供数据来源，请在交付前补充。"))}</div>'
    return f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(data["title"])}</title><style>{css}</style></head><body><main><header><h1>{esc(data["title"])}</h1><p>{esc(data.get("subtitle", ""))}</p><div class="muted">{esc(data.get("period", ""))}</div></header>{content}{details}{source_block}<footer>微盛 · 企微AI管家 ｜ 分析建议请结合实际业务核实</footer></main></body></html>'

def render_filtered(data):
    snapshots = data.get('snapshots', [])
    if not snapshots:
        return render(data)
    base = {k: v for k, v in data.items() if k != 'snapshots'}
    reports = [{'period': data.get('period', ''), 'scope': '全部部门', 'report': base}]
    reports.extend(snapshots)
    payload = []
    seen = set()
    for entry in reports:
        key = (entry['period'], entry['scope'])
        if key in seen:
            raise ValueError('筛选快照的周期与范围组合重复')
        seen.add(key)
        report = dict(entry['report'])
        if 'snapshots' in report:
            raise ValueError('快照不能嵌套快照')
        report.setdefault('title', data['title'])
        report.setdefault('mode', data.get('mode', 'dashboard'))
        report['demo'] = bool(data.get('demo')) or bool(report.get('demo'))
        if not report.get('source'):
            raise ValueError('每个快照都需要数据来源说明')
        markup = render(report).split('</header>', 1)[1].split('<footer>', 1)[0]
        payload.append({'period': entry['period'], 'scope': entry['scope'], 'html': markup})
    periods = list(dict.fromkeys(e['period'] for e in payload))
    scopes = list(dict.fromkeys(e['scope'] for e in payload))
    def options(items):
        return ''.join(f'<option value="{esc(i)}">{esc(i)}</option>' for i in items)
    controls = '<section class="filters" aria-label="报告筛选"><label>统计周期<span class="filter-select"><select id="period-filter">' + options(periods) + '</select></span></label><label>部门范围<span class="filter-select"><select id="scope-filter">' + options(scopes) + '</select></span></label><button id="reset-filters" type="button">重置</button><span class="filter-info" tabindex="0" aria-label="仅筛选文件内已提供的报告快照，不查询实时数据。" title="仅筛选文件内已提供的报告快照，不查询实时数据。">ⓘ</span></section>'
    encoded = json.dumps(payload, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    script = '''<script>(function(){const data=JSON.parse(document.getElementById('report-snapshots').textContent);const period=document.getElementById('period-filter'),scope=document.getElementById('scope-filter'),body=document.getElementById('filtered-report');function update(){const item=data.find(x=>x.period===period.value&&x.scope===scope.value);if(item){body.innerHTML=item.html}else{body.replaceChildren();const section=document.createElement('section');section.className='card';section.textContent='该统计周期与部门范围暂无数据，请切换条件。';body.appendChild(section)}}period.addEventListener('change',update);scope.addEventListener('change',update);document.getElementById('reset-filters').addEventListener('click',()=>{period.value=data[0].period;scope.value=data[0].scope;update()});update()})();</script>'''
    css = '<style>.filters{display:flex;flex-wrap:nowrap;align-items:center;gap:16px;background:white;border:1px solid #E7ECF4;border-radius:10px;padding:10px 16px;margin:0 0 16px;overflow-x:auto}.filters label{display:flex;align-items:center;gap:10px;color:#66758C;font-size:13px;white-space:nowrap;flex-shrink:0}.filters select,.filters button{font:inherit;padding:5px 12px;border:1px solid #DDE5F2;border-radius:6px;background:white;color:#172033;height:32px;line-height:20px}.filter-select{position:relative;display:inline-flex}.filter-select:after{content:"";position:absolute;right:14px;top:11px;width:6px;height:6px;border-right:1.5px solid #66758C;border-bottom:1.5px solid #66758C;transform:rotate(45deg);pointer-events:none}.filters select{appearance:none;-webkit-appearance:none;padding-right:36px;cursor:pointer}.filters button{color:#2D60E0;cursor:pointer;flex-shrink:0;font-size:13px}.filter-info{color:#8593A8;font-size:15px;cursor:help;flex-shrink:0;margin-left:auto}.filters select:focus-visible,.filters button:focus-visible,.filter-info:focus-visible{outline:2px solid #2D60E0;outline-offset:2px}@media(max-width:650px){.filters{gap:12px;padding:8px 12px}.filters label{gap:8px}}@media print{.filters{display:none}}</style>'
    page = render(base)
    prefix = page.split('</header>', 1)[0] + '</header>'
    prefix = prefix.replace(f'<div class="muted">{esc(base.get("period", ""))}</div>', '')
    return prefix + controls + '<div id="filtered-report">' + payload[0]['html'] + '</div><noscript><p>启用 JavaScript 才能切换筛选条件，当前显示默认报告。</p></noscript><footer>微盛 · 企微AI管家 ｜ 分析建议请结合实际业务核实</footer></main>' + css + '<script id="report-snapshots" type="application/json">' + encoded + '</script>' + script + '</body></html>'

def _fail(message: str) -> None:
    """受控失败：给出可读原因，不向调用方暴露 Python 异常栈。

    渲染失败时调用方（模型或用户）需要知道是「数据组装错了」还是「脚本坏了」，
    裸 traceback 提供不了这个信息。设置 DASHBOARD_DEBUG=1 可恢复完整栈以便排查。
    """
    if os.environ.get('DASHBOARD_DEBUG') == '1':
        raise RuntimeError(message)
    sys.stderr.write(
        f'渲染失败：{message}\n'
        '请检查看板数据 JSON（字段契约见 references/dashboard-data-schema.md）。\n'
    )
    raise SystemExit(1)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('用法：python3 render.py input.json output.html')
    source, output = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        data = json.loads(source.read_text(encoding='utf-8'))
    except OSError as exc:
        _fail(f'无法读取 {source}：{exc.strerror or exc}')
    except json.JSONDecodeError as exc:
        _fail(f'看板数据不是合法 JSON（第 {exc.lineno} 行第 {exc.colno} 列）：{exc.msg}')
    if not isinstance(data, dict):
        _fail(f'看板数据顶层必须是对象，收到 {type(data).__name__}')
    if not str(data.get('title') or '').strip():
        _fail('看板数据缺少必填字段 title')
    try:
        markup = render_filtered(data)
    except KeyError as exc:
        _fail(f'看板数据缺少必需字段 {exc}')
    except (ValueError, TypeError) as exc:
        _fail(f'{exc}' if str(exc) else f'看板数据字段类型不合法（{type(exc).__name__}）')
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markup, encoding='utf-8')
    except OSError as exc:
        _fail(f'无法写入 {output}：{exc.strerror or exc}')
    print(output.resolve())
