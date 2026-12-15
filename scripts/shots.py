#!/usr/bin/env python3
"""启动 dsh web → 真实界面截图 → 关闭。

产出：
  screenshots/01-app-market.png      应用列表（搜索 / 分类 / 卡片）
  screenshots/02-app-detail.png      应用详情（分组入口 + 能做什么 + 边界）
  screenshots/03-app-start-session.png 点入口后新建的会话

用法：python3 scripts/shots.py
"""
import json
import os
import shutil
import re
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright

DSH = os.environ.get("DSH_BIN") or shutil.which("dsh") or os.path.expanduser("~/.dsh/node_modules/.bin/dsh")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "screenshots")
LOG = "/tmp/dsh-shots.log"
PORT = 5423

W, H = 1440, 940

# 截图用的独立 profile 名。
# 不直接用 web profile：本地可能装了品牌替换类插件（例如把侧边栏标题换成
# 自己公司的名字），截出来的图会带上与本插件无关的本地定制。
# 这里另建一个干净 profile，只装当前插件，品牌显示宿主原生默认值。
SHOT_PROFILE = "dsh-apps-shots"


def ensure_shot_profile():
    """准备一个只含本插件的干净 profile，避免截到本地品牌定制与个人会话。"""
    prof = os.path.join(os.path.expanduser("~/.dsh/profiles"), SHOT_PROFILE)
    pkg_path = os.path.join(prof, "package.json")
    patch_path = os.path.join(prof, "cordis.patch.yml")

    if not os.path.isdir(prof):
        os.makedirs(prof, exist_ok=True)

    # 与 web profile 同一套基础 bundle，但去掉任何本地品牌插件
    pkg = {
        "name": "dsh-profile-" + SHOT_PROFILE,
        "private": True,
        "dsh": {
            "profile": {
                "bundles": [
                    "@deepseek-ai/dsh-base",
                    "@deepseek-ai/dsh-web-app",
                    "dsh-apps",
                ]
            }
        },
        "dependencies": {"dsh-apps": "link:" + ROOT},
    }
    with open(pkg_path, "w") as f:
        json.dump(pkg, f, ensure_ascii=False, indent=2)

    if not os.path.exists(patch_path):
        with open(patch_path, "w") as f:
            f.write(
                "# 截图专用 profile：只装 dsh-apps，不加载任何本地品牌定制。\n"
                "[]\n"
            )

    # 让 profile 能解析到本插件
    nm = os.path.join(prof, "node_modules")
    if not os.path.isdir(nm):
        os.makedirs(nm, exist_ok=True)
    link = os.path.join(nm, "dsh-apps")
    if not os.path.lexists(link):
        os.symlink(ROOT, link)

    # 空 workspace，避免出现本地会话列表
    return prof


def dismiss_dialogs(pg, max_rounds=5):
    """关掉宿主首次启动的引导弹窗（预览版说明 / 开始使用）。

    这些模态框会把页面其余部分设为 inert，不关掉侧栏连点都点不动。
    返回关掉的层数，方便日志里判断今天是不是又多了新弹窗。
    """
    closed = 0
    for _ in range(max_rounds):
        if pg.locator('[role="dialog"]').count() == 0:
            break
        hit = False
        for sel in [
            'button:has-text("继续")',
            'button:has-text("开始使用")',
            '[role="dialog"] button[aria-label*="关闭"]',
            '[role="dialog"] button[aria-label*="close"]',
            'button:has-text("知道了")',
            'button:has-text("取消")',
        ]:
            btn = pg.locator(sel)
            if btn.count():
                try:
                    btn.first.click(timeout=2500)
                    closed += 1
                    hit = True
                    break
                except Exception:
                    pass
        if not hit:
            pg.keyboard.press("Escape")
            closed += 1
        pg.wait_for_timeout(900)
    return closed


def boot():
    ensure_shot_profile()
    env = dict(os.environ)
    env["NO_COLOR"] = "1"
    log = open(LOG, "w")
    # 注意：不能用 `dsh web --profile X`。`web` 本身就是 `--profile web` 的简写，
    # 再传一次 --profile 会被 launcher 判成「select a profile only once」。
    p = subprocess.Popen(
        [DSH, "--profile", SHOT_PROFILE, "--port", str(PORT), "--no-open"],
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
        env=env,
    )
    for _ in range(150):
        time.sleep(1)
        try:
            txt = open(LOG).read()
            m = re.search(r"token=([A-Za-z0-9_\-]+)", txt)
            if m:
                url = f"http://127.0.0.1:{PORT}/?token={m.group(1)}"
                try:
                    urllib.request.urlopen(url, timeout=3)
                except urllib.error.HTTPError:
                    # 401 = 端口已监听但无 session cookie，浏览器带 token 访问即可
                    pass
                return p, url
        except Exception:
            pass
    raise RuntimeError("dsh web 未能在 150s 内起来，日志见 " + LOG)


def dock_clip(pg, dock, pad_x=26, pad_y=9, max_pills=None):
    """胶囊条截图的裁剪框。

    整条宽度不够时（提问很多，右侧必然溢出），只取前若干个完整胶囊，
    免得图右边缘正好切断半颗胶囊，看着像画坏了。
    """
    box = dock.first.bounding_box()
    if not box:
        return None
    right = box["x"] + box["width"]
    if max_pills:
        pills = pg.locator(".dsh-apps-dockpill")
        n = min(max_pills, pills.count())
        if n:
            last = pills.nth(n - 1).bounding_box()
            # 裁到末颗胶囊的右沿为止，不多留：多留一点就会露出下一颗的图标
            if last:
                right = last["x"] + last["width"]
    x = max(0, box["x"] - pad_x)
    return {
        "x": x,
        "y": max(0, box["y"] - pad_y),
        "width": min(right + (0 if max_pills else pad_x), W) - x,
        "height": box["height"] + pad_y * 2,
    }


def main():
    if not os.path.isdir(OUT):
        os.makedirs(OUT, exist_ok=True)

    proc, url = boot()
    print("服务已起", flush=True)
    report = {}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(url, wait_until="networkidle")
            pg.wait_for_timeout(3200)

            # 全新 profile 首次进入会依次弹「预览版说明」「开始使用」两层模态框。
            # 它们会把背景设为 inert，不关掉连侧栏都点不动。
            report["startup_dialogs"] = dismiss_dialogs(pg)

            # 会话列表属于个人工作区，与本插件无关，截图时整块隐藏（保留占位不塌版）。
            # 宿主的类名是 <hash>_listArea 形式，hash 每次构建会变，所以用后缀匹配。
            pg.add_style_tag(
                content=(
                    '[class*="_listArea"],[class*="_sessionRow"],'
                    '[class*="_groupSection"],[class*="_sectionHeader"],'
                    '[class*="_listHeader"],[class*="_regionHeader"]'
                    '{display:none!important;transition:none!important}'
                )
            )
            pg.wait_for_timeout(300)

            # --- 1. 列表页
            nav = pg.locator('text="工作台"').first
            report["sidebar_entry"] = nav.count() > 0
            if nav.count():
                nav.click()
                pg.wait_for_timeout(2000)
            cards = pg.locator("[data-app-id]")
            report["card_count"] = cards.count()
            report["card_ids"] = [cards.nth(i).get_attribute("data-app-id") for i in range(cards.count())]
            pg.screenshot(path=os.path.join(OUT, "01-app-market.png"))
            print("已截 01-app-market.png", flush=True)

            # --- 1b. 「+ 创建」面板（先截对话创建页，再截粘贴 JSON 页）
            newbtn = pg.locator("text=+ 创建").first
            if newbtn.count():
                newbtn.click()
                pg.wait_for_timeout(1100)
                report["create_dialog"] = pg.locator('[role="dialog"]').count() > 0
                report["create_tabs"] = pg.locator("[data-newtab]").count()
                report["create_tab_labels"] = [
                    pg.locator("[data-newtab]").nth(i).inner_text()
                    for i in range(pg.locator("[data-newtab]").count())
                ]
                # 弹窗里有可选中文本，点完之后别留下选区，否则截图上一片蓝底
                pg.evaluate("() => window.getSelection().removeAllRanges()")
                pg.wait_for_timeout(300)
                pg.screenshot(path=os.path.join(OUT, "04-app-create.png"))
                print("已截 04-app-create.png", flush=True)

                # 关掉：优先点遮罩，遮罩不在就按 Escape
                mask = pg.locator(".dsh-apps-mask")
                if mask.count():
                    mask.first.click(position={"x": 5, "y": 5})
                else:
                    pg.keyboard.press("Escape")
                pg.wait_for_timeout(800)
                # 兜底：还开着就直接移除节点，避免挡住后面的点击
                if pg.locator(".dsh-apps-mask").count():
                    pg.evaluate(
                        "() => document.querySelectorAll('.dsh-apps-mask')"
                        ".forEach(n => n.remove())"
                    )
                    pg.wait_for_timeout(300)

            # --- 2. 详情页
            if cards.count():
                cards.first.click()
                pg.wait_for_timeout(1600)
                entries = pg.locator("[data-starter]")
                report["entry_count"] = entries.count()
                pg.screenshot(path=os.path.join(OUT, "02-app-detail.png"))
                print("已截 02-app-detail.png", flush=True)

                # --- 3. 点入口 → 新会话
                if entries.count():
                    entries.first.click()
                    pg.wait_for_timeout(4500)
                    toasts = []
                    for sel in ['[role="alert"]', '[class*="toast"]', '[class*="Toast"]']:
                        loc = pg.locator(sel)
                        for i in range(loc.count()):
                            el = loc.nth(i)
                            try:
                                if el.is_visible():
                                    t = (el.inner_text() or "").strip()
                                    if t:
                                        toasts.append(t[:160])
                            except Exception:
                                pass
                    report["toasts"] = toasts
                    report["preset_error"] = any(
                        ("preset" in t and "not-found" in t) or "预设" in t and "不存在" in t
                        for t in toasts
                    )

                    # 会话页输入框上方的应用入口条（单行两态）
                    dock = pg.locator("[data-apps-dock]")
                    report["dock_count"] = dock.count()
                    report["dock_app"] = (
                        dock.first.get_attribute("data-apps-dock") if dock.count() else None
                    )
                    report["dock_state"] = (
                        dock.first.get_attribute("data-dock-state") if dock.count() else None
                    )
                    scenes = pg.locator("[data-dock-scene]")
                    report["dock_scenes"] = scenes.count()
                    pg.evaluate("() => window.getSelection().removeAllRanges()")
                    pg.screenshot(path=os.path.join(OUT, "03-app-start-session.png"))
                    print("已截 03-app-start-session.png", flush=True)

                    # 默认态：一排业务场景。
                    # 这一张单独裁出胶囊条区域，作为细节图，避免和上面那张整页重复。
                    if scenes.count():
                        pg.evaluate("() => window.getSelection().removeAllRanges()")
                        clip = dock_clip(pg, dock)
                        pg.screenshot(
                            path=os.path.join(OUT, "05-app-dock.png"),
                            clip=clip if clip else None,
                        )
                        print("已截 05-app-dock.png", flush=True)

                        # 点第一个场景：整行换成它的提问
                        scenes.first.click()
                        pg.wait_for_timeout(1400)
                        qs = pg.locator("[data-dock-question]")
                        report["dock_state_after_click"] = dock.first.get_attribute("data-dock-state")
                        report["dock_questions"] = qs.count()
                        # 单行判定：所有胶囊 top 落在同一水平线
                        report["dock_rows"] = pg.evaluate(
                            """() => {
                              const d = document.querySelector('[data-apps-dock]')
                              if (!d) return null
                              const tops = [...d.querySelectorAll('.dsh-apps-dockpill')]
                                .map(p => Math.round(p.getBoundingClientRect().top))
                              return new Set(tops).size
                            }"""
                        )
                        tx = pg.locator('[role="textbox"][contenteditable="true"]')
                        report["textarea_count"] = tx.count()
                        pg.evaluate("() => window.getSelection().removeAllRanges()")
                        # 提问很长，整条必然溢出，只取前 3 颗完整的
                        clip = dock_clip(pg, dock, max_pills=3)
                        pg.screenshot(
                            path=os.path.join(OUT, "06-app-questions.png"),
                            clip=clip if clip else None,
                        )
                        print("已截 06-app-questions.png", flush=True)

                        # 点一条提问，验证能填进草稿，且仍是一行
                        if qs.count():
                            before = (tx.first.inner_text() or "") if tx.count() else ""
                            qs.nth(1 if qs.count() > 1 else 0).click()
                            pg.wait_for_timeout(1500)
                            after = (tx.first.inner_text() or "") if tx.count() else ""
                            report["textarea_value"] = after[:90]
                            report["draft_changed"] = bool(after) and after != before
                            report["dock_rows_after_fill"] = pg.evaluate(
                                """() => {
                                  const d = document.querySelector('[data-apps-dock]')
                                  if (!d) return null
                                  const tops = [...d.querySelectorAll('.dsh-apps-dockpill')]
                                    .map(p => Math.round(p.getBoundingClientRect().top))
                                  return new Set(tops).size
                                }"""
                            )

                        # 返回键存在，点了能回场景列表
                        report["back_button"] = pg.locator("[data-dock-back]").count()
                        if report["back_button"]:
                            pg.locator("[data-dock-back]").first.click()
                            pg.wait_for_timeout(1000)
                            report["dock_state_after_back"] = dock.first.get_attribute("data-dock-state")
                            report["scenes_after_back"] = pg.locator("[data-dock-scene]").count()

            report["console_errors"] = [
                e for e in errs if "favicon" not in e and "401" not in e
            ][:6]
            b.close()
    finally:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass

    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
