#!/usr/bin/env python3
"""生成四款应用头像（圆形扁平卡通人物）。

用 SVG 手绘 + Playwright 截图出 PNG，不依赖图片生成服务。
产物：assets/avatars/<id>.png（256×256，圆形裁切）

用法：python3 scripts/avatars.py
"""
import os

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "assets", "avatars")

S = 256

# 每个人物：背景渐变双色、肤色、发型、上衣、以及可选配饰
AVATARS = {
    # 私域运营：短发、深蓝西装、耳机（客服感）
    "scrm": dict(
        bg1="#dbeafe", bg2="#bfdbfe",
        skin="#f8c9a8", hair="#2f2a28", shirt="#2f5fd0", collar="#ffffff",
        shirt2=None, extra="headset",
    ),
    # 内容创作：长发、橙黄上衣、拿笔
    "content": dict(
        bg1="#ffedd5", bg2="#fed7aa",
        skin="#fbd0b4", hair="#7a4a2b", shirt="#f59e42", collar="#fff7ed",
        shirt2=None, extra="pen",
    ),
    # 会话复盘：中分、紫衬衫、眼镜
    "insight": dict(
        bg1="#ede9fe", bg2="#ddd6fe",
        skin="#f3c3a4", hair="#3a2f2a", shirt="#7c5cd6", collar="#f5f3ff",
        shirt2=None, extra="glasses",
    ),
    # 数据分析：短发、青绿上衣、图表
    "dashboard": dict(
        bg1="#d1fae5", bg2="#a7f3d0",
        skin="#f7c9a3", hair="#241f1d", shirt="#0e9f6e", collar="#ecfdf5",
        shirt2=None, extra="chart",
    ),
}


def svg(a):
    """画一个圆底 + 半身卡通人物。"""
    extra = a["extra"]
    parts = []

    # 身体（肩部梯形）
    parts.append(
        f'<path d="M {S*0.5-62} {S} '
        f'C {S*0.5-62} {S*0.70}, {S*0.5-30} {S*0.63}, {S*0.5} {S*0.63} '
        f'C {S*0.5+30} {S*0.63}, {S*0.5+62} {S*0.70}, {S*0.5+62} {S} Z" '
        f'fill="{a["shirt"]}"/>'
    )
    # 领口
    parts.append(
        f'<path d="M {S*0.5-22} {S*0.635} L {S*0.5} {S*0.76} L {S*0.5+22} {S*0.635} '
        f'C {S*0.5+12} {S*0.615}, {S*0.5-12} {S*0.615}, {S*0.5-22} {S*0.635} Z" '
        f'fill="{a["collar"]}"/>'
    )

    if extra == "tie":
        parts.append(
            f'<path d="M {S*0.5} {S*0.75} L {S*0.5+11} {S*0.80} L {S*0.5+7} {S*0.95} '
            f'L {S*0.5-7} {S*0.95} L {S*0.5-11} {S*0.80} Z" fill="#2b3a55"/>'
        )

    # 脖子
    parts.append(
        f'<rect x="{S*0.5-13}" y="{S*0.55}" width="26" height="30" rx="10" fill="{a["skin"]}" '
        f'opacity="0.92"/>'
    )

    # 头
    parts.append(f'<circle cx="{S*0.5}" cy="{S*0.44}" r="{S*0.185}" fill="{a["skin"]}"/>')

    # 发型：上半圆
    hair = a["hair"]
    parts.append(
        f'<path d="M {S*0.5-47} {S*0.435} '
        f'A 47 47 0 0 1 {S*0.5+47} {S*0.435} '
        f'L {S*0.5+44} {S*0.40} '
        f'C {S*0.5+28} {S*0.30}, {S*0.5-28} {S*0.30}, {S*0.5-44} {S*0.40} Z" '
        f'fill="{hair}"/>'
    )
    # 两侧鬓角
    parts.append(
        f'<rect x="{S*0.5-47}" y="{S*0.395}" width="13" height="30" rx="6" fill="{hair}"/>'
    )
    parts.append(
        f'<rect x="{S*0.5+34}" y="{S*0.395}" width="13" height="30" rx="6" fill="{hair}"/>'
    )

    # 眼睛
    ex = S * 0.5
    ey = S * 0.455
    parts.append(f'<circle cx="{ex-17}" cy="{ey}" r="4.2" fill="#2b2622"/>')
    parts.append(f'<circle cx="{ex+17}" cy="{ey}" r="4.2" fill="#2b2622"/>')

    # 微笑
    parts.append(
        f'<path d="M {ex-13} {S*0.50} Q {ex} {S*0.545} {ex+13} {S*0.50}" '
        f'stroke="#2b2622" stroke-width="3.4" stroke-linecap="round" fill="none" opacity="0.85"/>'
    )

    # 腮红
    parts.append(f'<circle cx="{ex-30}" cy="{S*0.50}" r="7" fill="#f08a7a" opacity="0.30"/>')
    parts.append(f'<circle cx="{ex+30}" cy="{S*0.50}" r="7" fill="#f08a7a" opacity="0.30"/>')

    if extra == "glasses":
        g = "#3a2f2a"
        parts.append(
            f'<circle cx="{ex-17}" cy="{ey}" r="13" fill="none" stroke="{g}" stroke-width="3"/>'
        )
        parts.append(
            f'<circle cx="{ex+17}" cy="{ey}" r="13" fill="none" stroke="{g}" stroke-width="3"/>'
        )
        parts.append(
            f'<path d="M {ex-4} {ey} L {ex+4} {ey}" stroke="{g}" stroke-width="3"/>'
        )

    if extra == "headset":
        d = "#2f5fd0"
        parts.append(
            f'<path d="M {ex-52} {S*0.44} A 52 52 0 0 1 {ex+52} {S*0.44}" '
            f'fill="none" stroke="{d}" stroke-width="6" stroke-linecap="round"/>'
        )
        parts.append(f'<rect x="{ex-60}" y="{S*0.425}" width="15" height="26" rx="7" fill="{d}"/>')
        parts.append(f'<rect x="{ex+45}" y="{S*0.425}" width="15" height="26" rx="7" fill="{d}"/>')

    if extra == "pen":
        # 斜插一支笔
        parts.append(
            f'<g transform="rotate(-28 {S*0.74} {S*0.85})">'
            f'<rect x="{S*0.71}" y="{S*0.70}" width="11" height="52" rx="5" fill="#fbbf24"/>'
            f'<path d="M {S*0.71} {S*0.70+52} L {S*0.71+11} {S*0.70+52} L {S*0.71+5.5} {S*0.70+66} Z" fill="#374151"/>'
            f'</g>'
        )

    if extra == "chart":
        # 胸前三个柱状条
        base = S * 0.93
        for i, h in enumerate([18, 30, 40]):
            parts.append(
                f'<rect x="{S*0.5-30+i*22}" y="{base-h}" width="14" height="{h}" rx="4" '
                f'fill="#ffffff" opacity="0.88"/>'
            )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" viewBox="0 0 {S} {S}">'
        f'<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{a["bg1"]}"/>'
        f'<stop offset="1" stop-color="{a["bg2"]}"/>'
        f'</linearGradient>'
        f'<clipPath id="c"><circle cx="{S/2}" cy="{S/2}" r="{S/2}"/></clipPath></defs>'
        f'<g clip-path="url(#c)">'
        f'<rect width="{S}" height="{S}" fill="url(#bg)"/>'
        + "".join(parts)
        + "</g></svg>"
    )


def main():
    if not os.path.isdir(OUT):
        os.makedirs(OUT, exist_ok=True)
    small_dir = os.path.join(ROOT, "assets", "avatars-72")
    if not os.path.isdir(small_dir):
        os.makedirs(small_dir, exist_ok=True)

    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome")
        for app_id, spec in AVATARS.items():
            for size, outdir in ((S, OUT), (72, small_dir)):
                # SVG 的 width/height 必须跟着 viewport 一起缩放，
                # 否则 256 的图落在 72 的窗口里只会截到左上角一小块。
                scaled = svg(spec).replace(
                    f'width="{S}" height="{S}"',
                    f'width="{size}" height="{size}"',
                    1,
                )
                html = (
                    "<html><body style='margin:0;background:transparent'>"
                    + scaled
                    + "</body></html>"
                )
                pg = b.new_page(viewport={"width": size, "height": size},
                                device_scale_factor=1)
                pg.set_content(html)
                pg.wait_for_timeout(150)
                pg.screenshot(
                    path=os.path.join(outdir, app_id + ".png"),
                    omit_background=True,
                )
                pg.close()
            print("已生成", app_id, "×2", flush=True)
        b.close()


if __name__ == "__main__":
    main()
