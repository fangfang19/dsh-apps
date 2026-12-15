#!/usr/bin/env python3
"""验证会话页输入框上方的应用入口条：单行两态。

判断依据：
  - 默认态只有一排场景胶囊，行数 = 1
  - 点某个场景后，整行换成该场景的提问，行数仍是 1（不是叠加）
  - 点提问 → 输入框草稿变化
  - 点返回 → 回到场景列表
"""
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
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "screenshots")
# 验证过程的临时图放 /tmp，别混进截图目录
TMP = "/tmp"
LOG = "/tmp/dsh-dock.log"
PORT = 5433


def boot():
    env = dict(os.environ)
    env["NO_COLOR"] = "1"
    p = subprocess.Popen(
        [DSH, "web", "--port", str(PORT), "--no-open"],
        stdout=open(LOG, "w"), stderr=subprocess.STDOUT,
        start_new_session=True, env=env,
    )
    for _ in range(150):
        time.sleep(1)
        try:
            m = re.search(r"token=([A-Za-z0-9_\-]+)", open(LOG).read())
            if m:
                url = f"http://127.0.0.1:{PORT}/?token={m.group(1)}"
                try:
                    urllib.request.urlopen(url, timeout=3)
                except urllib.error.HTTPError:
                    pass
                return p, url
        except Exception:
            pass
    raise RuntimeError("dsh web 未能在 150s 内起来")


def draft(pg):
    return pg.evaluate(
        "() => { const t = document.querySelector('[role=\"textbox\"][contenteditable=\"true\"]');"
        " return t ? t.innerText : null }"
    )


def dock_metrics(pg):
    return pg.evaluate(
        """() => {
          const d = document.querySelector('[data-apps-dock]')
          if (!d) return null
          const r = d.getBoundingClientRect()
          const pills = [...d.querySelectorAll('.dsh-apps-dockpill')]
          // 判断单行：所有胶囊的 top 应落在同一水平线上
          const tops = [...new Set(pills.map(p => Math.round(p.getBoundingClientRect().top)))]
          const box = document.querySelector('[role="textbox"][contenteditable="true"]')
          const br = box ? box.getBoundingClientRect() : null
            return {
            state: d.getAttribute('data-dock-state'),
            dockHeight: Math.round(r.height),
            dockBottomToBoxTop: br ? Math.round(br.top - r.bottom) : null,
            pillCount: pills.length,
            distinctRows: tops.length,
            labels: pills.slice(0, 6).map(p => p.innerText.replace('\\n', ' ').trim()),
          }
        }"""
    )


def icon_metrics(pg):
    """图标是不是真的画成了 SVG，还是退化成文字/方块。"""
    return pg.evaluate(
        """() => {
          const d = document.querySelector('[data-apps-dock]')
          if (!d) return null
          const pills = [...d.querySelectorAll('.dsh-apps-dockpill')]
          const svgs = [...d.querySelectorAll('svg.dsh-apps-svg')]
          // 每个胶囊里应恰好一颗图标，且 pill 的可视文字里不该混进图标字符
          const perPill = pills.map(p => {
            const sv = p.querySelector('svg.dsh-apps-svg')
            return {
              text: p.innerText.replace(/\\s+/g, ' ').trim(),
              hasSvg: !!sv,
              paths: sv ? sv.querySelectorAll('path,circle,rect,line,polyline').length : 0,
            }
          })
          return {
            pills: pills.length,
            svgCount: svgs.length,
            allHaveSvg: perPill.every(x => x.hasSvg),
            minPaths: Math.min(...perPill.map(x => x.paths)),
            sample: perPill.slice(0, 5),
          }
        }"""
    )


def main():
    proc, url = boot()
    print("服务已起", flush=True)
    rep = {}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1440, "height": 920}, device_scale_factor=2)
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(url, wait_until="networkidle")
            pg.wait_for_timeout(3200)
            pg.locator('text="工作台"').first.click()
            pg.wait_for_timeout(1800)
            pg.locator('[data-app-id="scrm"]').first.click()
            pg.wait_for_timeout(1500)
            pg.locator("[data-starter]").first.click()
            pg.wait_for_timeout(4200)

            rep["dock_present"] = pg.locator("[data-apps-dock]").count() > 0

            # 默认态：场景列表
            rep["default_state"] = dock_metrics(pg)
            rep["scenes_icons"] = icon_metrics(pg)
            rep["scene_buttons"] = pg.locator("[data-dock-scene]").count()
            rep["below_panel"] = pg.locator("[data-apps-below]").count()
            rep["guide_panel"] = pg.locator("[data-guide-item]").count()

            pg.evaluate("() => window.getSelection().removeAllRanges()")
            pg.screenshot(path=os.path.join(TMP, "_dock-scenes.png"))

            # 点第一个场景 → 整行换成提问
            pg.locator("[data-dock-scene]").first.click()
            pg.wait_for_timeout(1200)
            rep["questions_state"] = dock_metrics(pg)
            rep["questions_icons"] = icon_metrics(pg)
            rep["question_buttons"] = pg.locator("[data-dock-question]").count()
            rep["back_button"] = pg.locator("[data-dock-back]").count()

            pg.evaluate("() => window.getSelection().removeAllRanges()")
            pg.screenshot(path=os.path.join(TMP, "_dock-questions.png"))

            # 点一条提问 → 草稿变化
            before = draft(pg)
            rep["draft_before"] = (before or "")[:60]
            pg.locator("[data-dock-question]").nth(1).click()
            pg.wait_for_timeout(1600)
            after = draft(pg)
            rep["draft_after"] = (after or "")[:70]
            rep["question_filled"] = bool(after) and after != before
            rep["still_one_row"] = dock_metrics(pg)["distinctRows"] == 1

            pg.evaluate("() => window.getSelection().removeAllRanges()")
            pg.screenshot(path=os.path.join(TMP, "_dock-filled.png"))

            # 返回场景列表
            pg.locator("[data-dock-back]").first.click()
            pg.wait_for_timeout(900)
            rep["after_back_state"] = (dock_metrics(pg) or {}).get("state")
            rep["after_back_scenes"] = pg.locator("[data-dock-scene]").count()

            # 换个场景，提问应该整体换掉
            pg.locator("[data-dock-scene]").nth(1).click()
            pg.wait_for_timeout(1100)
            m2 = dock_metrics(pg)
            rep["second_scene"] = {"state": m2["state"], "count": m2["pillCount"], "labels": m2["labels"]}
            rep["second_scene_differs"] = m2["labels"] != rep["questions_state"]["labels"]

            rep["console_errors"] = [e for e in errs if "favicon" not in e and "401" not in e][:5]
            b.close()
    finally:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass
    print(json.dumps(rep, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
