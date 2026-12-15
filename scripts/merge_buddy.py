"""把 Buddy 配置包的真实 modes/scenes/templates 合进 registry.json 的 scrm 应用。

不再自拟提问 —— 所有 label / prompt 原样取自 industry-config.json 的 i18n 源。
本脚本只做结构转换与视觉标注（mode/scene 的图标），不改文案。
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUDDY = ROOT / 'sources' / 'buddy-scrm.json'
REG = ROOT / 'apps' / 'registry.json'

MODE_GLYPH = {
    'acquisition': '🎯',
    'nurture': '🔁',
    'insight': '🔍',
    'ops': '📊',
    'scrm': '⚡',
}

SCENE_GLYPH = {
    '活码拉新': '📱',
    '找企业': '🏢',
    '找联系人': '👤',
    '线上获客': '🌐',
    '拉新周报': '📈',
    '新客培育': '🌱',
    '老客复购': '🔁',
    '客户分层运营': '🗂',
    '客户群运营': '👥',
    '营销任务规划': '🎯',
    '营销内容创作': '✍️',
    '客户画像': '🧭',
    '客户需求': '💬',
    '兴趣偏好': '❤️',
    '客户机会': '✨',
    '客群洞察': '🔬',
    '客户跟进': '🔔',
    '运营总览': '📊',
    '聊天记录分析': '🗒',
    '渠道效果': '📉',
    '客户流失': '🚪',
    '群发与朋友圈': '📣',
    '客户群数据': '📇',
    '查客户': '🔎',
    '查客户群': '👀',
    '查聊天记录': '💬',
    '群发管理': '📤',
    '跟进记录管理': '📝',
}

buddy = json.load(open(BUDDY))

modes = []
for m in buddy['modes']:
    scenes = []
    for s in m['scenes']:
        scenes.append({
            'id': s['id'],
            'title': s['title'],
            'glyph': SCENE_GLYPH.get(s['title'], '·'),
            'expert': s.get('expert'),
            'questions': [
                {'label': q['label'], 'prompt': q['prompt']}
                for q in s['templates']
            ],
        })
    modes.append({
        'id': m['id'],
        'title': m['title'],
        'glyph': MODE_GLYPH.get(m['id'], '✦'),
        'default': m['default'],
        'scenes': scenes,
    })

reg = json.load(open(REG))
app = [a for a in reg['apps'] if a['id'] == 'scrm'][0]

# 插在 tag 之后、summary 之前会打乱可读性，这里按既有字段序重建
new = {}
for k, v in app.items():
    if k == 'starters':
        continue  # 由 build 从 modes 拍平生成，不再手维护
    new[k] = v
    if k == 'tag':
        new['templateId'] = buddy['templateId']
        new['modes'] = modes

app.clear()
app.update(new)
new['summary'] = '企业微信 AI 工作台。按获客、转化、洞察、分析与日常操作分组，每组都配好了现成提问，点开就能问。'
new['capabilities'] = [
    '企微获客：活码拉新、找企业、找联系人、线上获客、拉新周报',
    '营销转化：新客培育、老客复购、客户分层、客户群运营、任务规划、内容创作',
    '客户洞察：客户画像、需求、兴趣偏好、客户机会、客群洞察、客户跟进',
    '运营分析：运营总览、聊天记录分析、渠道效果、客户流失、群发与朋友圈、客户群数据',
    '快捷操作：查客户、查客户群、查聊天记录、群发管理、跟进记录管理',
]

json.dump(reg, open(REG, 'w'), ensure_ascii=False, indent=2)

n_scene = sum(len(m['scenes']) for m in modes)
n_q = sum(len(s['questions']) for m in modes for s in m['scenes'])
print('WROTE', REG)
print('modes=%d scenes=%d questions=%d' % (len(modes), n_scene, n_q))
print('scrm keys:', list(app.keys()))
for m in modes:
    print('  %-12s %-6s %s  scenes=%d q=%d default=%s' % (
        m['id'], m['title'], m['glyph'], len(m['scenes']),
        sum(len(s['questions']) for s in m['scenes']), m['default']))
