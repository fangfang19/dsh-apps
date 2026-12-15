#!/usr/bin/env python3
"""验证头像图片是否真的渲染出来（不是 data URI 在但 img 没画出来）。"""
import json
import os
import shutil
import re
import signal
import subprocess
import time
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright

DSH = os.environ.get("DSH_BIN") or shutil.which("dsh") or os.path.expanduser("~/.dsh/node_modules/.bin/dsh")
PORT = 5588
LOG = "/tmp/dsh-img.log"

JS_IMGS = """() => {
  const imgs = [...document.querySelectorAll('img')]
  return imgs.map(i => ({
    cls: i.className || '(none)',
    srcHead: (i.getAttribute('src') || '').slice(0, 32),
    srcLen: (i.getAttribute('src') || '').length,
    naturalW: i.naturalWidth,
    naturalH: i.naturalHeight,
    complete: i.complete,
    boxW: Math.round(i.getBoundingClientRect().width),
    boxH: Math.round(i.getBoundingClientRect().height),
    visible: !!(i.offsetWidth || i.offsetHeight),
  }))
}"""


def boot():
    env = dict(os.environ)
    env["NO_COLOR"] = "1"
    p = subprocess.Popen(
        [DSH, "--profile", "dsh-apps-shots", "--port", str(PORT), "--no-open"],
        stdout=open(LOG, "w"), stderr=subprocess.STDOUT,
        start_new_session=True, env=env,
    )
    for _ in range(120):
        time.sleep(1)
        try:
            m = re.search(r"token=([A-Za-z0-9_-]+)", open(LOG).read())
            if m:
                url = f"http://127.0.0.1:{PORT}/?token={m.group(1)}"
                try:
                    urllib.request.urlopen(url, timeout=3)
                except urllib.error.HTTPError:
                    pass
                return p, url
        except Exception:
            pass
    raise RuntimeError("dsh web 没起来")


def main():
    proc, url = boot()
    out = {}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1440, "height": 940}, device_scale_factor=2)
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("requestfailed", lambda r: out.setdefault("failed", []).append(r.url[:80]))
            pg.goto(url, wait_until="networkidle")
            pg.wait_for_timeout(3200)
            for sel in ['button:has-text("继续")', 'button:has-text("知道了")', 'button:has-text("开始使用")']:
                if pg.locator(sel).count():
                    try:
                        pg.locator(sel).first.click(timeout=2000)
                        pg.wait_for_timeout(600)
                    except Exception:
                        pass
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(400)

            pg.locator('text="工作台"').first.click()
            pg.wait_for_timeout(2000)

            out["list_imgs"] = pg.evaluate(JS_IMGS)
            out["list_img_count"] = pg.locator("[data-app-id] img").count()
            out["card_count"] = pg.locator("[data-app-id]").count()

            # 看卡片里是不是有 emoji 文本占了头像位
            out["card_text"] = pg.evaluate(
                """() => {
                  const c = document.querySelector('[data-app-id]')
                  return c ? c.innerText.slice(0, 40) : null
                }"""
            )
            pg.evaluate("() => window.getSelection().removeAllRanges()")
            pg.screenshot(path="/tmp/img-list.png")

            # 详情页
            pg.locator("[data-app-id]").first.click()
            pg.wait_for_timeout(1600)
            out["detail_imgs"] = pg.evaluate(JS_IMGS)
            pg.evaluate("() => window.getSelection().removeAllRanges()")
            pg.screenshot(path="/tmp/img-detail.png")

            out["console_errors"] = [e for e in errs if "favicon" not in e][:6]
            b.close()
    finally:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
