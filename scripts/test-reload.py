#!/usr/bin/env python3
"""保存 → 重启 → 新工作台可用，整条链路。

表单方案的风险点：清单是运行时读的，但卡片是构建期内联进客户端的，
预设也是构建期写进 cordis.patch.yml 的。不构建的话，用户保存完重启，
卡片压根不出现——比报错更糟，因为没有任何提示。

这里验证两件事：
  1. 只有清单、没跑构建时，卡片确实不出现（说明自动构建是必要的）
  2. 走保存接口（会顺手构建）之后重启，卡片出现且点得开、不报预设不存在

用法：python3 scripts/test-reload.py
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from playwright.sync_api import sync_playwright

import shots as S

APP_ID = "reload-probe"
USER_DIR = os.environ.get("DSH_APPS_USER_DIR") or os.path.expanduser("~/.dsh/dsh-apps")
TARGET = None


def app_doc(app_id, name):
    return {
        "id": app_id,
        "name": name,
        "tag": "验证",
        "summary": "验证保存之后重启能不能用起来",
        "persona": "你是重载探针助手，先给结论再展开。取不到数据时说清是权限、未开通还是未采集。",
        "tools": ["fs", "skill"],
        "starters": [
            {
                "label": "看看今天怎么样",
                "prompt": "按最近七天给出整体概览，列出三个关键指标和异常原因。",
            }
        ],
    }


def write_manifest_only():
    """只落清单，不跑构建——模拟「保存了但没构建」的状态。"""
    global TARGET
    os.makedirs(USER_DIR, exist_ok=True)
    TARGET = os.path.join(USER_DIR, "custom-%s.json" % APP_ID)
    with open(TARGET, "w") as f:
        json.dump(
            {"$schema": "./schema/app.v1.json", "version": "1.0.0", "apps": [app_doc(APP_ID, "重载探针")]},
            f,
            ensure_ascii=False,
            indent=2,
        )


def cleanup_manifest():
    if TARGET and os.path.exists(TARGET):
        os.remove(TARGET)
        return True
    return False


def session(report, tag, save_via_api=False):
    """起一次干净服务。

    save_via_api=True 时只做「提交保存」这一件事，然后关掉服务，
    由调用方另起一次 boot 去验证——因为卡片来自构建后的客户端包，
    同一次进程里页面拿的仍是旧包。
    """
    proc, url = S.boot()
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1440, "height": 940})
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(url, wait_until="networkidle")
            pg.wait_for_timeout(3200)
            S.dismiss_dialogs(pg)

            if save_via_api:
                # 从页面里发请求：同源、带 cookie，与点保存按钮走的是同一条路
                r = pg.evaluate(
                    """async (app) => {
                        const res = await fetch('/dsh-apps/save', {
                            method: 'POST',
                            headers: { 'content-type': 'application/json' },
                            body: JSON.stringify({ app }),
                        });
                        return { status: res.status, body: await res.json() };
                    }""",
                    app_doc(APP_ID, "重载探针"),
                )
                report[tag + "_save"] = r
                report[tag + "_console_errors"] = errs
                b.close()
                return

            probe(pg, report, tag)
            report[tag + "_console_errors"] = errs
            b.close()
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        time.sleep(2)


def probe(pg, report, tag):
    """重启后的检查：卡片在不在、点得开、不报预设不存在。"""
    nav = pg.locator('text="工作台"').first
    if nav.count():
        nav.click()
        pg.wait_for_timeout(1800)

    cards = pg.locator("[data-app-id]")
    ids = [cards.nth(i).get_attribute("data-app-id") for i in range(cards.count())]
    report[tag + "_card_ids"] = ids
    report[tag + "_has_probe"] = APP_ID in ids

    card = pg.locator('[data-app-id="%s"]' % APP_ID)
    if not card.count():
        return
    card.first.click()
    pg.wait_for_timeout(1500)
    entries = pg.locator("[data-starter]")
    report[tag + "_entries"] = entries.count()
    if not entries.count():
        return
    entries.first.click()
    pg.wait_for_timeout(4000)
    toasts = []
    for sel in ['[role="alert"]', '[class*="toast"]', '[class*="Toast"]']:
        loc = pg.locator(sel)
        for i in range(loc.count()):
            try:
                el = loc.nth(i)
                if el.is_visible():
                    t = (el.inner_text() or "").strip()
                    if t:
                        toasts.append(t[:160])
            except Exception:
                pass
    report[tag + "_toasts"] = toasts
    report[tag + "_preset_error"] = any(
        ("preset" in t and "not-found" in t) or ("预设" in t and "不存在" in t) for t in toasts
    )
    dock = pg.locator("[data-apps-dock]")
    report[tag + "_dock"] = dock.first.get_attribute("data-apps-dock") if dock.count() else None


def main():
    S.PORT = 5441
    S.LOG = "/tmp/dsh-reload.log"
    report = {}

    try:
        # 1. 只有清单、没有构建 → 重启后卡片不该出现
        write_manifest_only()
        session(report, "manifest_only")

        # 2. 清掉，改走保存接口（它自己会构建）→ 再重启，应该能用了
        cleanup_manifest()
        session(report, "via_api", save_via_api=True)
        session(report, "after_save")
    finally:
        report["cleaned"] = cleanup_manifest()
        # 把构建产物恢复到不含探针的状态
        r = subprocess.run(["node", "scripts/build.mjs"], cwd=S.ROOT, capture_output=True, text=True)
        report["restored"] = r.returncode == 0
        report["restored_summary"] = (r.stdout or "").strip().splitlines()[:2]

    print(json.dumps(report, ensure_ascii=False, indent=2))
    json.dump(report, open("/tmp/dsh-reload.json", "w"), ensure_ascii=False, indent=2)

    save = report.get("via_api_save") or {}
    ok = (
        # 只有清单时卡片不出现（证明自动构建不可省）
        report.get("manifest_only_has_probe") is False
        # 走接口保存成功，并且构建在保存时就跑完了
        and save.get("status") == 200
        and "已内联" in str((save.get("body") or {}).get("built"))
        # 重启后卡片出现、点得开、不报预设不存在
        and report.get("after_save_has_probe") is True
        and report.get("after_save_entries", 0) >= 1
        and report.get("after_save_preset_error") is not True
        and not report.get("after_save_console_errors")
        and report.get("restored")
    )
    print("\n通过" if ok else "\n未通过")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
