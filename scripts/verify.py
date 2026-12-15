#!/usr/bin/env python3
"""严格验证 dsh-apps：侧栏入口 / 卡片 / 详情 / 点击入口是否成功新建会话且无 preset 报错。
只读真实 DOM 元素，不扫源码文本。"""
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
OUT = os.path.abspath(os.path.join(HERE, "..", "screenshots"))
PORT = 5411


def boot():
    env = dict(os.environ)
    env["NO_COLOR"] = "1"
    p = subprocess.Popen(
        [DSH, "web", "--port", str(PORT), "--no-open"],
        stdout=open("/tmp/dsh-verify.log", "w"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
        env=env,
    )
    token = None
    for _ in range(150):
        time.sleep(1)
        try:
            txt = open("/tmp/dsh-verify.log").read()
            m = re.search(r"token=([A-Za-z0-9_\-]+)", txt)
            if m:
                token = m.group(1)
                url = f"http://127.0.0.1:{PORT}/?token={token}"
                try:
                    urllib.request.urlopen(url, timeout=3)
                except urllib.error.HTTPError:
                    # 401 = 端口已监听但没有 session cookie。能拿到这个响应就说明服务起好了，
                    # 浏览器带上 token 访问即可。当成失败会把已经起来服务误判成没起来。
                    pass
                return p, url
        except Exception:
            pass
    raise RuntimeError("dsh web 未能在 150s 内起来")


def main():
    proc, url = boot()
    print("服务已起:", url, flush=True)
    rep = {}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1440, "height": 900})
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(url, wait_until="networkidle")
            pg.wait_for_timeout(3000)

            # 1. 侧栏「应用」
            nav = pg.locator('text="工作台"')
            rep["sidebar_entry_count"] = nav.count()
            if nav.count():
                nav.first.click()
                pg.wait_for_timeout(1800)

            # 2. 卡片
            cards = pg.locator("[data-app-id]")
            rep["card_count"] = cards.count()
            rep["card_ids"] = [cards.nth(i).get_attribute("data-app-id") for i in range(cards.count())]
            # 卡片交互：常态要有描边和浅投影，悬停后描边与投影都要变重。
            # 卡片底色固定纯白（跟页面背景靠明度差分层），不靠变底色做反馈。
            if cards.count():
                c0 = cards.first
                rep["card_style"] = c0.evaluate(
                    "(el) => { const s = getComputedStyle(el);"
                    " return { bg: s.backgroundColor, border: s.borderTopWidth + ' ' + s.borderTopColor,"
                    " shadow: s.boxShadow, radius: s.borderRadius } }"
                )
                before = rep["card_style"]
                c0.hover()
                pg.wait_for_timeout(320)
                after = c0.evaluate(
                    "(el) => { const s = getComputedStyle(el);"
                    " return { border: s.borderTopColor, shadow: s.boxShadow } }"
                )
                rep["card_hover_changed"] = (
                    before["border"].split(" ")[-1] != after["border"]
                    or before["shadow"] != after["shadow"]
                )
                rep["card_hover_style"] = after
                pg.mouse.move(4, 4)
                pg.wait_for_timeout(200)
            pg.screenshot(path="/tmp/_v-01-market.png")

            # 2b. 创建面板：表单 / 对话创建 / 粘贴 JSON 三条路都要在
            newbtn = pg.locator(".dsh-apps-new")
            if newbtn.count():
                newbtn.first.click()
                pg.wait_for_timeout(900)
                rep["newtab_count"] = pg.locator("[data-newtab]").count()
                rep["newtab_labels"] = [
                    pg.locator("[data-newtab]").nth(i).inner_text()
                    for i in range(pg.locator("[data-newtab]").count())
                ]

                # 默认应该是表单：字段、能力勾选、引导提问、保存按钮都得在
                rep["form_default"] = pg.locator("[data-newtab='form'].on").count() == 1
                rep["form_fields"] = pg.locator("[data-field]").count()
                rep["form_field_keys"] = pg.evaluate(
                    "() => Array.from(document.querySelectorAll('[data-field]'))"
                    ".map(n => n.getAttribute('data-field'))"
                )
                rep["form_tools"] = pg.locator("[data-tool]").count()
                rep["form_tools_on"] = pg.locator("[data-tool].on").count()
                rep["form_starter_label"] = pg.locator("[data-starter-label]").count()
                rep["form_starter_prompt"] = pg.locator("[data-starter-prompt]").count()
                rep["form_save_button"] = pg.locator("[data-save]").count()
                # 刚打开不该满屏报错
                rep["form_err_on_open"] = pg.locator("[data-err]").count()
                # 空表单点保存要被拦下，并给出逐字段提示
                if pg.locator("[data-save]").count():
                    pg.locator("[data-save]").click()
                    pg.wait_for_timeout(400)
                    rep["form_err_after_empty_save"] = pg.locator("[data-err]").count()
                    rep["form_saved_on_empty"] = pg.locator("[data-save-result]").count()

                # 切到对话创建，检查提示词还在
                talk = pg.locator("[data-newtab='talk']")
                if talk.count():
                    talk.first.click()
                    pg.wait_for_timeout(400)
                    rep["talk_prompt_len"] = pg.evaluate(
                        "() => { const el = document.querySelector('.dsh-apps-code-s');"
                        " return el ? el.textContent.length : 0 }"
                    )

                # 再切到粘贴 JSON，模板也得在
                js = pg.locator("[data-newtab='json']")
                if js.count():
                    js.first.click()
                    pg.wait_for_timeout(400)
                    rep["json_prompt_len"] = pg.evaluate(
                        "() => { const el = document.querySelector('.dsh-apps-code:not(.dsh-apps-code-s)');"
                        " return el ? el.textContent.length : 0 }"
                    )
                    rep["json_has_apps_key"] = pg.evaluate(
                        "() => { const el = document.querySelector('.dsh-apps-code:not(.dsh-apps-code-s)');"
                        " return el ? el.textContent.includes('\"persona\"') : false }"
                    )
                pg.screenshot(path="/tmp/_v-01b-newapp.png")
                pg.keyboard.press("Escape")
                pg.locator(".dsh-apps-mask").click(position={"x": 6, "y": 6})
                pg.wait_for_timeout(600)

            if cards.count():
                # 打开 scrm（有 modes 的那一款）
                scrm = pg.locator('[data-app-id="scrm"]')
                (scrm.first if scrm.count() else cards.first).click()
                pg.wait_for_timeout(1500)
                rep["detail_tab_count"] = pg.locator("[data-detail-tab]").count()
                rep["detail_tab_labels"] = [
                    pg.locator("[data-detail-tab]").nth(i).inner_text()
                    for i in range(pg.locator("[data-detail-tab]").count())
                ]
                rep["detail_scene_count"] = pg.locator("[data-detail-scene]").count()
                entries = pg.locator("[data-starter]")
                rep["entry_count"] = entries.count()
                pg.screenshot(path="/tmp/_v-02-detail.png")

                # 切一个 tab，场景数应该跟着变
                if rep["detail_tab_count"] > 1:
                    pg.locator("[data-detail-tab]").nth(1).click()
                    pg.wait_for_timeout(700)
                    rep["detail_scene_count_tab2"] = pg.locator("[data-detail-scene]").count()
                    rep["detail_entry_count_tab2"] = pg.locator("[data-starter]").count()
                    pg.locator("[data-detail-tab]").nth(0).click()
                    pg.wait_for_timeout(500)

                if entries.count():
                    entries.first.click()
                    pg.wait_for_timeout(4000)
                    # 严格：只看 alert/toast 类可见元素
                    toasts = []
                    for sel in ['[role="alert"]', '[class*="toast"]', '[class*="Toast"]']:
                        loc = pg.locator(sel)
                        for i in range(loc.count()):
                            el = loc.nth(i)
                            try:
                                if el.is_visible():
                                    t = (el.inner_text() or "").strip()
                                    if t:
                                        toasts.append(t[:200])
                            except Exception:
                                pass
                    rep["toasts"] = toasts
                    rep["preset_error"] = any(
                        ("preset" in t and "not-found" in t) or "未知的 Agent 预设" in t
                        for t in toasts
                    )
                    # 宿主的输入框是 contenteditable 的 div，不是 textarea
                    tx = pg.locator('[role="textbox"][contenteditable="true"]')
                    rep["textarea_count"] = tx.count()
                    rep["textarea_value"] = (tx.first.inner_text() or "")[:100] if tx.count() else None
                    pg.screenshot(path="/tmp/_v-03-session.png")

            rep["console_errors"] = [e for e in errs if "favicon" not in e and "401" not in e][:6]
            b.close()
    finally:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass

    print(json.dumps(rep, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()