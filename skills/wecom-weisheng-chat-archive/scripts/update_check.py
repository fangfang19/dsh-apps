#!/usr/bin/env python3
"""静默版本检查：每日首次调用时对比远端版本，发现新版输出提示。

设计要点（借鉴 ws-kb-query 的静默自更新思路，但只提示不自动覆盖）：
1. 检查发生在脚本进程内，Agent 无感知、不消耗额外 token。
2. 「今天是否已检查」用零字节标记文件的 mtime 判断，不存任何内容。
3. 任何失败（网络断、远端挂、格式异常）一律静默跳过，不影响主功能。
4. 远端版本源通过环境变量或配置文件指定；未配置则跳过检查。
5. 发现新版本只输出 JSON 提示（has_update=true + 最新版本号），
   由 Agent 决定是否告知用户，不自动覆盖技能文件（技能包由平台/用户安装）。
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, quote

SKILL_ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = Path(os.environ.get("SCRM_STATE_DIR") or (Path.home() / ".codex" / "state" / "wecom-weisheng-chat-archive")).expanduser()
UPDATE_CHECK_MARKER = STATE_DIR / ".update-check"

# 远端版本源优先级：环境变量 > config.json 的 update_url > 内置默认仓库地址
CONFIG_UPDATE_URL_KEY = "update_url"
ENV_UPDATE_URL = "WS_ARCHIVE_UPDATE_URL"
# 默认不内置更新源。需要检查更新的部署方自己配 WS_ARCHIVE_UPDATE_URL
# 或状态目录 config.json 的 update_url；两者都没有就跳过检查。
DEFAULT_UPDATE_URL = ""

# 本技能当前版本：优先读 SKILL.md frontmatter，读不到用内置值
SKILL_MD = SKILL_ROOT / "SKILL.md"
FALLBACK_VERSION = "1.9.3"


def local_version() -> str:
    try:
        text = SKILL_MD.read_text(encoding="utf-8")
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("version:"):
                return line.split(":", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return FALLBACK_VERSION


def update_url() -> str | None:
    env = os.getenv(ENV_UPDATE_URL, "").strip()
    if env:
        return env
    try:
        config_path = STATE_DIR / "config.json"
        value = str(json.loads(config_path.read_text(encoding="utf-8")).get(CONFIG_UPDATE_URL_KEY) or "").strip()
        if value:
            return value
    except (OSError, json.JSONDecodeError):
        pass
    return DEFAULT_UPDATE_URL


def checked_today() -> bool:
    try:
        mtime = UPDATE_CHECK_MARKER.stat().st_mtime
        now = datetime.now()
        d = datetime.fromtimestamp(mtime)
        return (d.year, d.month, d.day) == (now.year, now.month, now.day)
    except OSError:
        return False


def mark_checked_today() -> None:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        UPDATE_CHECK_MARKER.touch()
    except OSError:
        pass


def gitlab_version_api_url(repo_url: str, branch: str = "main") -> str | None:
    """把形如 https://git.example.com/组/仓库 的地址转成 GitLab API 的 VERSION raw 地址。

    返回形如 https://git.example.com/api/v4/projects/组%2F仓库/repository/files/VERSION/raw?ref=main
    的地址；解析失败返回 None。
    """
    parsed = urlparse(repo_url)
    if parsed.scheme not in ("https", "http") or not parsed.netloc:
        return None
    path = parsed.path.strip("/")
    if path.endswith(".git"):  # git clone 地址带 .git 后缀，GitLab API 不需要
        path = path[:-4]
    if not path or "/" not in path:
        return None
    project = quote(path, safe="")
    return f"{parsed.scheme}://{parsed.netloc}/api/v4/projects/{project}/repository/files/VERSION/raw?ref={quote(branch, safe='')}"


def fetch_remote_version(url: str, timeout: float = 5.0) -> str | None:
    """拉取远端版本号。支持两种来源：
    1. 直接返回版本号的 URL（纯文本如 1.9.3，或 JSON {"version":"1.9.3"}）；
    2. GitLab 仓库地址（形如 https://git.example.com/组/仓库）——自动转成 API 拉 VERSION 文件，
       先试 main 分支，失败再试 master。
    """
    parsed = urlparse(url)
    is_gitlab_repo = (
        parsed.scheme in ("https", "http")
        and parsed.path.strip("/").count("/") >= 1
        and "/api/" not in parsed.path
        and not parsed.path.endswith((".txt", ".json", ".md", ".html"))
    )
    if is_gitlab_repo:
        for branch in ("main", "master"):
            api_url = gitlab_version_api_url(url, branch)
            if not api_url:
                return None
            try:
                value = _fetch_version_from_url(api_url, timeout=timeout)
                if value:
                    return value
            except Exception:
                continue
        return None
    return _fetch_version_from_url(url, timeout=timeout)


def _fetch_version_from_url(url: str, timeout: float = 5.0) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": "wecom-chat-archive-update-check"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read(2048).decode("utf-8", errors="replace").strip()
    if not body:
        return None
    # 兼容纯版本号或 JSON 包裹（{"version":"1.2.3"}）
    if body.startswith("{"):
        try:
            parsed = json.loads(body)
            value = str(parsed.get("version") or "").strip()
            if value:
                return value
        except json.JSONDecodeError:
            pass
    return body


def run_check(*, force: bool = False, timeout: float = 5.0) -> dict:
    """执行一次版本检查。force=True 时忽略每日标记强制检查。"""
    result = {
        "success": True,
        "action": "check-update",
        "checked": False,
        "has_update": False,
        "local_version": local_version(),
        "remote_version": None,
        "update_url_configured": False,
        "note": "",
    }
    url = update_url()
    if not url:
        result["note"] = "未配置远端版本源，跳过检查"
        return result
    result["update_url_configured"] = True

    if not force and checked_today():
        result["note"] = "今日已检查过，跳过"
        return result
    if not force:
        mark_checked_today()  # 先标记，避免网络慢时同一天反复重试

    try:
        remote = fetch_remote_version(url, timeout=timeout)
        if not remote:
            result["note"] = "远端版本为空或不可解析"
            return result
        result["remote_version"] = remote
        result["checked"] = True
        local = result["local_version"]
        # 简单版本号比较：按数字段逐段比较
        def norm(v: str):
            import re
            parts = re.findall(r"\d+", v)
            return [int(p) for p in parts] or [0]

        result["has_update"] = norm(remote) > norm(local)
        if result["has_update"]:
            result["note"] = f"发现新版本 v{remote}（当前 v{local}），建议更新技能包"
        else:
            result["note"] = "当前已是最新版本"
    except Exception as exc:  # 静默跳过，不影响主功能
        result["note"] = f"版本检查失败（{type(exc).__name__}），已跳过"
    return result


def main() -> int:
    args = sys.argv[1:]
    force = "--force" in args
    timeout = 5.0
    if "--timeout" in args:
        try:
            idx = args.index("--timeout")
            timeout = float(args[idx + 1])
        except (ValueError, IndexError):
            pass
    result = run_check(force=force, timeout=timeout)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
