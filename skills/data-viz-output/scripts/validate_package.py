#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
data-viz-output 包自检脚本（离线、纯标准库、无网络、无凭据）

用途：修改本 skill 后回归，防止「规范与实现不一致」「对外产物泄漏内部措辞」
      「render.py 崩溃或注入」这类只有产出了才看得见的缺陷复发。

运行：
    python3 scripts/validate_package.py            # 全量
    python3 scripts/validate_package.py -q         # 只打印失败项与汇总

退出码：0 全过 / 1 有失败
"""
import re
import sys
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUIET = '-q' in sys.argv

results = []


def ck(ok, tid, desc, detail=''):
    results.append((bool(ok), tid, desc, detail))
    if not QUIET or not ok:
        mark = 'PASS' if ok else 'FAIL'
        line = f'[{mark}] {tid} {desc}'
        if detail and not ok:
            line += f'  -> {detail}'
        print(line)


def read(rel):
    p = ROOT / rel
    return p.read_text(encoding='utf-8') if p.exists() else None


# ---------- T1 结构 ----------
sk = read('SKILL.md')
ck(sk is not None, 'T1.1', 'SKILL.md 存在')
if sk:
    fm = re.match(r'^---\n(.*?)\n---', sk, re.S)
    ck(bool(fm), 'T1.2', 'SKILL.md 有 YAML frontmatter')
    if fm:
        ck('name:' in fm.group(1), 'T1.3', 'frontmatter 含 name')
        ck('description:' in fm.group(1), 'T1.4', 'frontmatter 含 description')
    for rel in ['references/design.md', 'references/theme.css', 'scripts/render.py',
                'assets/example.json']:
        ck((ROOT / rel).exists(), 'T1.5', f'必需文件 {rel} 存在',
           f'缺失 {rel}' if not (ROOT / rel).exists() else '')

css = read('references/theme.css') or ''
design = read('references/design.md') or ''
example = read('references/example-custom.html') or ''

# ---------- T2 规范与实现一致（通用比对，不靠硬编码清单） ----------
declared = set()
for src in (design, sk or ''):
    for m in re.findall(r'`\.([a-zA-Z][\w\-]*)`', src):
        for part in re.split(r'\s*/\s*', m):
            if re.fullmatch(r'[a-zA-Z][\w\-]*', part):
                declared.add(part)
defined = set(re.findall(r'\.([a-zA-Z][\w\-]*)', css))
missing = sorted(x for x in declared if x not in defined)
ck(not missing, 'T2.1', f'规范声明的 {len(declared)} 个类在 theme.css 均有定义',
   f'未定义={missing}' if missing else '')

# ---------- T3 离线自包含 ----------
for name, txt in [('theme.css', css), ('example-custom.html', example)]:
    ext = re.findall(r'(?:src|href)\s*=\s*["\']?(https?:)?//', txt)
    ck(not ext, 'T3.1', f'{name} 无外部 src/href', f'发现 {len(ext)} 处')
    ck('@import' not in txt and 'url(http' not in txt, 'T3.2', f'{name} 无远程 @import/url')

# ---------- T4 对外中性化（theme.css 会被整块复制进产物） ----------
LEAK = ['weisheng-html-output', 'data-viz-output', '用法 A', '用法 B', 'skill', 'SKILL.md', 'references/']
leaks = [k for k in LEAK if k in css]
ck(not leaks, 'T4.1', 'theme.css 泄漏内部措辞（会随复制进入产物）', f'命中={leaks}')

# ---------- T5 设计令牌三层结构 ----------
ck(':root' in css, 'T5.1', 'theme.css 定义 :root 原语层')
ck('[data-theme="dark"]' in css, 'T5.2', 'theme.css 支持暗色叠加轴')
ck(re.search(r'\[data-(brand|density)', css) is not None, 'T5.3',
   'theme.css 支持品牌/密度叠加轴')
# T5.4 字号不散写：:root 之外只允许 var(--fs-*)，白名单两项是"非文本"用途
ALLOW_FS = {'.hm-cell': '0', '.search .clear': '18px'}   # 格内数字隐藏 / 清除图标字形
fs_bad = []
for _m in re.finditer(r'([^{}\n]+)\{([^}]*)\}', css):
    _sel, _body = _m.group(1).strip(), _m.group(2)
    if ':root' in _sel or _sel.startswith('@'):
        continue
    for _fm in re.finditer(r'font-size:\s*([^;}]+)', _body):
        _v = _fm.group(1).strip()
        if _v.startswith('var(--fs'):
            continue
        if ALLOW_FS.get(_sel) != _v:
            fs_bad.append(f'{_sel}={_v}')
ck(not fs_bad, 'T5.4', 'theme.css 字号一律走令牌（防"字号大大小小"）', f'散写={fs_bad[:5]}')

# ---------- T6 关键规则在规范里存在（防规范被改薄） ----------
RULES = {
    'T6.1': ('事实卡同源', 'fact'),
    'T6.2': ('假设显式化', 'assume'),
    'T6.3': ('每图必带基准', '基准'),
    'T6.4': ('流程递减与构成拆分判据', '流程递减 vs 构成拆分'),
    'T6.5': ('控件需带脚本', '保留交互'),
    'T6.6': ('提醒需经数据验证', '经本批数据验证'),
    'T6.7': ('证据链三要素', '情境说明'),
    'T6.8': ('建议可验收', '验收口径'),
    'T6.9': ('交付自检清单', '交付前自检清单'),
    'T6.10': ('热力图格内不写数字', '格子内不写数字'),
    'T6.11': ('词云不印数字、字号离散三档', '次数不印在标签上'),
    'T6.12': ('卡片标题唯一入口', 'card-title'),
}
for tid, (desc, kw) in RULES.items():
    ck(kw in design, tid, f'规范含「{desc}」', f'关键词 "{kw}" 不在 design.md')

# ---------- T7 render.py 对抗输入 ----------
rp = ROOT / 'scripts/render.py'
if rp.exists():
    def run(payload):
        with tempfile.TemporaryDirectory() as d:
            i, o = Path(d) / 'i.json', Path(d) / 'o.html'
            i.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
            r = subprocess.run([sys.executable, str(rp), str(i), str(o)],
                               capture_output=True, text=True, timeout=60)
            return r, (o.read_text(encoding='utf-8') if o.exists() else '')

    XSS = '<script>alert(1)</script><img src=x onerror=alert(2)>'
    r, out = run({'title': '注入' + XSS, 'source': 's',
                  'sections': [{'title': XSS, 'text': XSS}]})
    ck(r.returncode == 0, 'T7.1', 'render.py 遇注入载荷不崩溃', r.stderr[:120])
    # 判据是「没有可执行的标签」：转义后文本里仍可见 onerror=alert(2) 是正常且必须的
    ck('<script' not in out and '<img' not in out, 'T7.2',
       '注入载荷已转义（无可执行标签）',
       '残留可执行标签' if '<script' in out or '<img' in out else '')

    # 必填缺失 / 空系列：render.py 会明确报错退出。要求报错可读、不能 traceback
    def check_reject(tid, desc, payload):
        r, out = run(payload)
        readable = r.returncode != 0 and 'Traceback' not in r.stderr
        ok = r.returncode == 0 or readable
        ck(ok, tid, f'render.py 处理{desc}：成功或给出可读报错（非 traceback）',
           r.stderr[:120])

    check_reject('T7.3', '空 payload', {})
    check_reject('T7.4', 'title 为 null', {'title': None, 'source': 's'})
    check_reject('T7.6', '空数组系列', {'title': 't', 'trend': {'labels': [], 'series': []}})

    r, out = run({'title': 't', 'metrics': [{'label': 'a', 'value': None}]})
    ck(r.returncode == 0, 'T7.5', 'render.py 处理 metrics 值为 null 不崩溃', r.stderr[:120])
    r, out = run({'title': '长' * 5000, 'source': 's'})
    ck(r.returncode == 0, 'T7.7', 'render.py 处理超长文本不崩溃', r.stderr[:120])

    r, out = run({'title': 't', 'heatmap': {'title': '热度', 'note': 'n', 'unit': '条',
                                            'x_labels': ['a', 'b'], 'y_labels': ['x'],
                                            'values': [[None, 5]]}})
    ck(r.returncode == 0, 'T7.8', 'render.py 处理热力图含 null 不崩溃', r.stderr[:120])

    r, out = run({'title': 't', 'heatmap': {'title': '热度', 'note': 'n', 'unit': '条',
                                            'x_labels': [str(i) for i in range(24)],
                                            'y_labels': ['周一', '周二', '周三'],
                                            'values': [[i + j for i in range(24)] for j in range(3)]}})
    ck(r.returncode == 0 and 'NaN' not in out, 'T7.9', '热力图渲染无 NaN', r.stderr[:120])
else:
    ck(False, 'T7.1', 'scripts/render.py 存在', '缺失')

# ---------- 汇总 ----------
failed = [r for r in results if not r[0]]
print('\n' + '=' * 46)
print(f'总计 {len(results)} 项，通过 {len(results) - len(failed)}，失败 {len(failed)}')
if failed:
    print('失败项：' + ', '.join(r[1] for r in failed))
sys.exit(1 if failed else 0)
