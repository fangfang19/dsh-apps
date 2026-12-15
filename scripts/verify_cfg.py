#!/usr/bin/env python3
"""验证详情页的「配置」小节：技能 / 连接器 / 提示词三行都在。"""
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
PORT = 5577
LOG = "/tmp/dsh-cfg.log"

JS = """() => {
  const rows = [...document.querySelectorAll('[data-cfg]')]
  return rows.map(r => {
    const k = r.getAttribute('data-cfg')
    const tags = [...r.querySelectorAll('.dsh-apps-cfgtag')].map(x => x.innerText.trim())
    const text = (r.querySelector('.dsh-apps-cfgtext') || {}).innerText || ''
    return { k: k, tags: tags, text: text.slice(0, 40) }
  })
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
            pg.wait_for_timeout(500)

            pg.locator('text="工作台"').first.click()
            pg.wait_for_timeout(1800)
            out["nav_label"] = pg.evaluate(
                "() => { const e = document.querySelector('[class*=\"_navItem\"]');"
                " return document.title }"
            )
            pg.locator('[data-app-id="scrm"]').first.click()
            pg.wait_for_timeout(1600)

            out["cfg_rows"] = pg.evaluate(JS)
            out["pn_count"] = pg.locator(".dsh-apps-pn").count()
            out["back_label"] = pg.locator(".dsh-apps-bk").first.inner_text()
            out["console_errors"] = [e for e in errs if "favicon" not in e][:5]
            pg.evaluate("() => window.getSelection().removeAllRanges()")
            pg.screenshot(path="/tmp/detail-cfg.png")
            b.close()
    finally:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
