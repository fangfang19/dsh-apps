"""从 Buddy 配置包的导出里抽一份清单到 sources/。

导出的 industry-config.json 不在仓库里，用环境变量指过去：
  BUDDY_CONFIG=/path/to/industry-config.json python3 scripts/extract_buddy.py
"""

import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

SRC = os.environ.get('BUDDY_CONFIG') or (ROOT / 'sources' / 'industry-config.json')
OUT = ROOT / 'sources' / 'buddy-scrm.json'

if not Path(SRC).exists():
    raise SystemExit(
        f'找不到源文件 {SRC}\n'
        '先导出配置包，再用 BUDDY_CONFIG 指过去。'
    )

d = json.load(open(SRC))
src = d['i18n']['source']
ZH = src['zh-CN']
EN = src.get('en') or {}


def t(key, table=None):
    if not isinstance(key, str):
        return key
    table = table or ZH
    return table.get(key, key)


modes = d['ui']['nav']['items'][0]['config']['modes']
out_modes = []
stat = {'mode': 0, 'scene': 0, 'tpl': 0}
for m in modes['items']:
    scenes = []
    for s in m.get('scenes') or []:
        tpls = []
        for tp in s.get('templates') or []:
            tpls.append({
                'id': tp['id'],
                'label': t(tp['title']),
                'prompt': t(tp['prompt']),
                'labelEn': t(tp['title'], EN),
                'promptEn': t(tp['prompt'], EN),
            })
            stat['tpl'] += 1
        scenes.append({
            'id': s['id'],
            'title': t(s['title']),
            'titleEn': t(s['title'], EN),
            'expert': (s.get('expert') or {}).get('id'),
            'templates': tpls,
        })
        stat['scene'] += 1
    out_modes.append({
        'id': m['modeId'],
        'title': t(m['title']),
        'titleEn': t(m['title'], EN),
        'iconFile': m.get('iconFileName'),
        'icon': m.get('icon'),
        'systemPrompt': m.get('systemPromptAppend'),
        'default': m['modeId'] == modes.get('defaultSelected'),
        'scenes': scenes,
    })
    stat['mode'] += 1

data = {
    'templateId': d['templateId'],
    'brand': d['brand'],
    'tagline': t('home.header.title'),
    'defaultMode': modes.get('defaultSelected'),
    'modes': out_modes,
}
json.dump(data, open(OUT, 'w'), ensure_ascii=False, indent=2)
print('WROTE', OUT)
print('stat', stat)
print('tagline:', data['tagline'])
for m in out_modes:
    print(f"  {m['id']:12s} {m['title']:8s} scenes={len(m['scenes']):2d} tpl={sum(len(s['templates']) for s in m['scenes']):3d} default={m['default']} iconFile={m['iconFile']}")
    for s in m['scenes']:
        print(f"      - {s['id']:26s} {s['title']:12s} tpl={len(s['templates'])} expert={s['expert']}")
