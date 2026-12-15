#!/usr/bin/env python3
"""连到你实际在跑的 dsh web（3080），看图片加载情况。"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

LOG = os.environ.get("DSH_LOG") or os.path.expanduser("~/.dsh/dsh-web.log")

URL = None
for line in open(LOG):
    if "token=" in line:
        URL = line.strip().split(": ", 1)[-1]

if not URL:
    print("日志里没找到 URL")
    sys.exit(1)

print("目标:", URL)

JS = """() => {
  const imgs = [...document.querySelectorAll('img')]
  return {
    total: imgs.length,
    detail: imgs.map(i => ({
      head: (i.getAttribute('src') || '').slice(0, 30),
      len: (i.getAttribute('src') || '').length,
      nw: i.naturalWidth,
      ok: i.complete && i.naturalWidth > 0,
      box: Math.round(i.getBoundingClientRect().width),
    })),
  }
}"""

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 1440, "height": 940}, device_scale_factor=2)
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto(URL, wait_until="networkidle")
    pg.wait_for_timeout(3500)

    # 关掉可能的弹窗
    for sel in ['button:has-text("继续")', 'button:has-text("知道了")', 'button:has-text("开始使用")']:
        if pg.locator(sel).count():
            try:
                pg.locator(sel).first.click(timeout=2000)
                pg.wait_for_timeout(600)
            except Exception:
                pass
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)

    out = {}
    # 侧栏入口叫啥
    out["nav_snapshot"] = pg.evaluate(
        """() => [...document.querySelectorAll('[class*="nav"]')]
            .map(n => n.innerText.trim()).filter(Boolean).slice(0, 3)"""
    )

    # 找到入口（兼容叫「应用」或「工作台」）
    hit = None
    for label in ["工作台", "应用"]:
        loc = pg.locator('text="%s"' % label)
        if loc.count():
            hit = label
            loc.first.click()
            break
    out["clicked"] = hit
    pg.wait_for_timeout(2200)

    out["imgs"] = pg.evaluate(JS)
    out["card_count"] = pg.locator("[data-app-id]").count()
    out["avatars_in_cards"] = pg.locator("[data-app-id] img").count()
    out["console_errors"] = [e for e in errs if "favicon" not in e][:8]
    pg.evaluate("() => window.getSelection().removeAllRanges()")
    pg.screenshot(path="/tmp/live-web.png")
    b.close()

print(json.dumps(out, ensure_ascii=False, indent=2))
