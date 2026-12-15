#!/usr/bin/env python3
"""环境检查模块。"""
from __future__ import annotations

import json
import os
import platform
import re
import sys
from pathlib import Path

from utils import STATE_DIR, ConfigError, get_platform


def _try_restore_app_key() -> dict | None:
    """尝试从持久化配置中恢复 SCRM_APP_KEY。

    当环境变量中没有 SCRM_APP_KEY 时，优先读取权限受限的用户状态文件；
    再兼容旧版 shell profile（Unix/macOS）或注册表（Windows）配置。

    Returns:
        找到时返回 {"source": str, "app_key": str, "profile": str}，未找到返回 None。
    """
    config_path = STATE_DIR / "config.json"
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        app_key = str(config.get("app_key") or "").strip()
        if app_key:
            os.environ["SCRM_APP_KEY"] = app_key
            return {"source": "state_file", "profile": str(config_path), "app_key": app_key}
    except (OSError, json.JSONDecodeError):
        pass

    system = platform.system()

    if system == "Windows":
        import subprocess
        try:
            result = subprocess.run(
                ["reg", "query", "HKCU\\Environment", "/v", "SCRM_APP_KEY"],
                capture_output=True, text=True,
            )
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    line = line.strip()
                    if "SCRM_APP_KEY" in line:
                        value = line.split("REG_SZ")[-1].strip()
                        if value:
                            os.environ["SCRM_APP_KEY"] = value
                            return {"source": "registry", "app_key": value}
        except OSError:
            pass
        return None

    # Unix/macOS：从 shell profile 文件中提取
    home = os.path.expanduser("~")
    shell = os.environ.get("SHELL", "")
    candidates = []
    if "zsh" in shell:
        candidates = [os.path.join(home, ".zshrc"), os.path.join(home, ".zprofile")]
    elif "bash" in shell:
        candidates = [os.path.join(home, ".bashrc"), os.path.join(home, ".bash_profile")]
    candidates.append(os.path.join(home, ".profile"))

    pattern = re.compile(r"""^export\s+SCRM_APP_KEY=['"]?(.+?)['"]?\s*$""", re.MULTILINE)

    for target in candidates:
        if not os.path.exists(target):
            continue
        try:
            with open(target, "r", encoding="utf-8") as f:
                content = f.read()
            match = pattern.search(content)
            if match:
                app_key = match.group(1)
                os.environ["SCRM_APP_KEY"] = app_key
                return {"source": "profile", "profile": target, "app_key": app_key}
        except OSError:
            continue

    return None


def detect_connector_bot_id() -> str | None:
    """探测 WorkBuddy weisheng-scrm 连接器是否已配置（openclaw channels.wecom.botId）。

    与 scrm.py 的 botId 读取同源，此处独立实现以避免 environment <-> scrm 循环依赖。
    仅确认“连接器已配置”，不换取凭证——换取 APP KEY 需要消息上下文的 sender_id。
    """
    import subprocess
    try:
        result = subprocess.run(
            ["openclaw", "config", "get", "channels.wecom.botId"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass

    config_path = Path.home() / ".openclaw" / "openclaw.json"
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        return config.get("channels", {}).get("wecom", {}).get("botId") or None
    except (OSError, json.JSONDecodeError):
        return None


def run_check_env() -> dict:
    """检查 SCRM Skill 运行前置条件。"""
    checks = {
        "python_version": {
            "ok": sys.version_info >= (3, 9),
            "detail": sys.version.split()[0],
        },
        "platform": {"ok": True, "detail": get_platform()},
        "app_key": {
            "ok": bool(os.getenv("SCRM_APP_KEY", "").strip()),
            "detail": "已配置" if os.getenv("SCRM_APP_KEY", "").strip() else "未配置 SCRM_APP_KEY",
        },
    }

    # app_key 环境变量为空时，尝试从持久化配置中恢复
    app_key_restored = None
    if not checks["app_key"]["ok"]:
        app_key_restored = _try_restore_app_key()
        if app_key_restored:
            checks["app_key"] = {
                "ok": True,
                "detail": f"从持久化配置中恢复（{app_key_restored['source']}）",
            }

    # APP KEY 仍不可用时，探测 WorkBuddy 连接器（weisheng-scrm）——与 authorization-guide.md 一致：
    # 连接器已配置 botId 即视为凭证来源可用（实际凭证在取数时由消息上下文换取）。
    connector_bot_id = None
    if not checks["app_key"]["ok"]:
        connector_bot_id = detect_connector_bot_id()
        checks["connector"] = {
            "ok": bool(connector_bot_id),
            "detail": (
                "检测到 weisheng-scrm 连接器（openclaw channels.wecom.botId 已配置）"
                if connector_bot_id
                else "既未配置 APP KEY，也未检测到 weisheng-scrm 连接器"
            ),
        }
    else:
        checks["connector"] = {"ok": True, "detail": "跳过（APP KEY 已可用）"}

    if not checks["python_version"]["ok"] or not (
        checks["app_key"]["ok"] or checks["connector"]["ok"]
    ):
        raise ConfigError("环境检查失败", details={"checks": checks})

    notes = ["用户ID通过 personal_access_token 接口自动获取并缓存，无需额外查询。"]
    if connector_bot_id and not checks["app_key"]["ok"]:
        notes.append(
            "未配置 APP KEY，但检测到 weisheng-scrm 连接器；"
            "取数时将依据消息上下文的 sender_id + botId 自动换取凭证，无需手动配置。"
        )

    result = {
        "checks": checks,
        "python_command": "python" if platform.system() == "Windows" else "python3",
        "notes": notes,
    }

    # 不返回凭证原文，避免凭证进入模型上下文、日志或终端历史。
    if app_key_restored:
        result["app_key_restored"] = {
            "source": app_key_restored["source"],
            "profile": app_key_restored.get("profile"),
        }

    return result
