#!/usr/bin/env python3
"""表单保存的界面级验证。

真起 dsh web，打开「+ 创建」→ 填写表单 → 点保存，
检查返回结果与落盘文件，最后把临时文件删掉。

用法：python3 scripts/test-form-ui.py
产出：/tmp/dsh-form-ui.json（结果摘要）
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from playwright.sync_api import sync_playwright

import shots as S

APP_ID = "ui-probe-app"


def main():
    S.PORT = 5435
    S.LOG = "/tmp/dsh-form-ui.log"
    proc, url = S.boot()
    print("服务已起", flush=True)

    report = {}
    user_dir = os.environ.get("DSH_APPS_USER_DIR") or os.path.expanduser("~/.dsh/dsh-apps")
    target = os.path.join(user_dir, "custom-%s.json" % APP_ID)

    # 上一次跑挂了（超时被杀）时 finally 不一定执行完，探针文件会留在用户目录。
    # 带着它跑，第一次保存就撞 409，后面的断言全跟着错。
    # 所以开跑前先清干净，不依赖上一轮的收尾。
    if os.path.exists(target):
        os.remove(target)
        print("已清掉上一轮残留的探针文件", flush=True)

    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page(viewport={"width": 1440, "height": 940})
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(url, wait_until="networkidle")
            pg.wait_for_timeout(3200)
            S.dismiss_dialogs(pg)

            nav = pg.locator('text="工作台"').first
            if nav.count():
                nav.click()
                pg.wait_for_timeout(1800)

            pg.locator("text=+ 创建").first.click()
            pg.wait_for_timeout(1000)

            # 故意先点保存，验证空表单会被拦下并给出提示
            pg.locator("[data-save]").click()
            pg.wait_for_timeout(500)
            report["empty_blocked"] = pg.locator("[data-err]").count() > 0
            report["empty_err_count"] = pg.locator("[data-err]").count()
            report["saved_on_empty"] = pg.locator("[data-save-result]").count() > 0

            def fill(sel, text):
                # 空表单点保存后，六条校验提示会插进表单，整块内容往下推。
                # 这时立刻点下一个输入框，Playwright 算位置时元素还在动，
                # 会一直重试到超时。先等提示渲染完、布局稳定下来。
                pg.locator(sel).first.wait_for(state="visible", timeout=10000)
                pg.wait_for_timeout(200)
                el = pg.locator(sel).first
                el.click()
                el.fill(text)
                pg.wait_for_timeout(120)

            fill('[data-field="id"]', APP_ID)
            fill('[data-field="name"]', "界面探针")
            fill('[data-field="tag"]', "验证")
            fill('[data-field="summary"]', "验证表单能不能把定义写进清单目录")
            fill('[data-field="persona"]', "你是探针助手，先给结论再展开。取不到数据时说清是权限、未开通还是未采集。")
            fill('[data-starter-label="0"]', "看看今天的情况")
            fill('[data-starter-prompt="0"]', "按最近七天给出整体概览，列出三个关键指标和异常原因。")
            pg.wait_for_timeout(400)

            report["err_after_fill"] = pg.locator("[data-err]").count()
            report["save_disabled"] = pg.locator("[data-save]").is_disabled()

            pg.locator("[data-save]").click()
            pg.wait_for_timeout(1600)

            res = pg.locator("[data-save-result]")
            report["result_status"] = res.first.get_attribute("data-save-result") if res.count() else None
            report["result_text"] = (res.first.inner_text() or "").strip() if res.count() else None
            report["saved_file_exists"] = os.path.exists(target)
            if report["saved_file_exists"]:
                doc = json.load(open(target))
                report["saved_app"] = doc["apps"][0]["id"]
                report["saved_starters"] = len(doc["apps"][0]["starters"])

            # 重名再存一次，应该被 409 拦住
            fill('[data-field="id"]', APP_ID)
            fill('[data-field="name"]', "重复探针")
            fill('[data-field="tag"]', "验证")
            fill('[data-field="summary"]', "第二次提交同一份 id 应该被拒绝掉")
            fill('[data-field="persona"]', "你是探针助手，先给结论再展开。这里只验证 id 冲突。")
            fill('[data-starter-label="0"]', "再试一次")
            fill('[data-starter-prompt="0"]', "随便问一句，只要够十个字就能通过前端校验。")
            pg.wait_for_timeout(300)
            pg.locator("[data-save]").click()
            pg.wait_for_timeout(1600)
            res2 = pg.locator("[data-save-result]")
            report["dup_status"] = res2.first.get_attribute("data-save-result") if res2.count() else None
            report["dup_text"] = (res2.first.inner_text() or "").strip() if res2.count() else None

            report["console_errors"] = [
                # 重名提交必然 409，浏览器会把这次请求记成一条资源加载失败。
                # 这是预期内的，不算缺陷；其它错误照旧报出来。
                e for e in errs if "status of 409" not in e
            ]
            b.close()
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        if os.path.exists(target):
            os.remove(target)
            report["cleaned"] = True
        else:
            report["cleaned"] = False
        # 保存时自动跑过构建，探针工作台已经内联进 lib/client.js 了。
        # 只删清单不重建，产物里会留一条不存在的工作台卡片，
        # 后面跑界面测试就会多出一张点不开的卡。这里把产物还原。
        subprocess.run(
            ["node", os.path.join(S.HERE, "build.mjs")],
            cwd=os.path.dirname(S.HERE),
            capture_output=True,
        )
        report["rebuilt"] = True

    print(json.dumps(report, ensure_ascii=False, indent=2))
    json.dump(report, open("/tmp/dsh-form-ui.json", "w"), ensure_ascii=False, indent=2)

    ok = (
        report.get("empty_blocked")
        and not report.get("saved_on_empty")
        and report.get("result_status") == "200"
        and report.get("saved_file_exists")
        and report.get("dup_status") == "409"
        and not report.get("console_errors")
        and report.get("cleaned")
    )
    print("\n通过" if ok else "\n未通过")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
