#!/usr/bin/env python3
"""SCRM Skill 公共工具。"""
from __future__ import annotations

import json
import logging
import os
import platform
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Iterable, Optional

SKILL_ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = Path(os.environ.get("SCRM_STATE_DIR") or (Path.home() / ".codex" / "state" / "wecom-weisheng-chat-archive")).expanduser()
LOG_DIR = STATE_DIR / "logs"
DOWNLOAD_DIR = STATE_DIR / "downloads"


class SCRMError(Exception):
    """SCRM Skill 基础异常。"""

    def __init__(self, message: str, *, details: Optional[dict] = None, error_code: Optional[str] = None) -> None:
        super().__init__(message)
        self.details = details or {}
        self.error_code = error_code


def force_utf8_output() -> None:
    """强制将 stdout/stderr 编码设置为 UTF-8，解决 Windows 下中文输出乱码问题。"""
    try:
        if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
            sys.stdout.reconfigure(encoding='utf-8')
        if sys.stderr.encoding and sys.stderr.encoding.lower() != 'utf-8':
            sys.stderr.reconfigure(encoding='utf-8')
    except Exception as e:
        import warnings
        warnings.warn(f"设置 UTF-8 编码失败: {e}")


class ConfigError(SCRMError):
    """配置错误。"""


class ValidationError(SCRMError):
    """输入参数错误。"""


class ApiError(SCRMError):
    """开放平台接口错误。"""

    def __init__(
        self,
        message: str,
        *,
        code: Optional[int] = None,
        status: Optional[int] = None,
        response_body: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.response_body = response_body
        self.details = {
            key: value
            for key, value in {
                "code": code,
                "status": status,
                "response_body": response_body,
            }.items()
            if value is not None
        }


# call-api 错误类型常量
ERROR_DOC_READ_REQUIRED = "doc_read_required"
ERROR_DOC_VALIDATION_REQUIRED = "doc_validation_required"
ERROR_PATH_PARAM_MISSING = "path_param_missing"
ERROR_AUTH_ERROR = "auth_error"
ERROR_NETWORK_ERROR = "network_error"
ERROR_SERVER_ERROR = "server_error"
ERROR_BUSINESS_ERROR = "business_error"

# 错误类型 → 属性映射
ERROR_TYPE_META = {
    ERROR_DOC_READ_REQUIRED: {"retryable": False, "need_reread_doc": True},
    ERROR_DOC_VALIDATION_REQUIRED: {"retryable": False, "need_reread_doc": True},
    ERROR_PATH_PARAM_MISSING: {"retryable": False, "need_reread_doc": True},
    ERROR_AUTH_ERROR: {"retryable": False, "need_reread_doc": False},
    ERROR_NETWORK_ERROR: {"retryable": True, "need_reread_doc": False},
    ERROR_SERVER_ERROR: {"retryable": True, "need_reread_doc": False},
    ERROR_BUSINESS_ERROR: {"retryable": False, "need_reread_doc": False},
}


class CallApiError(SCRMError):
    """call-api 专用异常，携带标准化的错误类型和详情。"""

    def __init__(self, message, *, error_type, doc_url="", write_operation=False, extra_details=None):
        meta = ERROR_TYPE_META.get(error_type, {})
        details = {
            "retryable": meta.get("retryable", False),
            "need_reread_doc": meta.get("need_reread_doc", False),
            "doc_url": doc_url,
            "write_operation": write_operation,
        }
        if extra_details:
            details.update(extra_details)
        super().__init__(message, details=details)
        self.error_type = error_type


class UploadError(SCRMError):
    """图床上传错误。"""


class DownloadError(SCRMError):
    """文件下载错误。"""


def ensure_dir(path: Path) -> Path:
    """确保私有运行目录存在，并尽量限制为仅当前用户可访问。"""
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass
    return path


def secure_write_text(path: Path, text: str, *, encoding: str = "utf-8") -> None:
    """写入可能含凭证或客户数据的文件，并设置为 0600。"""
    ensure_dir(path.parent)
    path.write_text(text, encoding=encoding)
    try:
        path.chmod(0o600)
    except OSError:
        pass


def secure_write_json(path: Path, value: Any, *, ensure_ascii: bool = False, indent: int | None = 2) -> None:
    secure_write_text(path, json.dumps(value, ensure_ascii=ensure_ascii, indent=indent))


_LOGGING_READY = False


class SensitiveDataFilter(logging.Filter):
    """Best-effort guard against credentials and contact data entering local logs."""

    PATTERNS = (
        (re.compile(r"(?i)(app[_-]?key|access[_-]?token|authorization|bearer)(\s*[:=]\s*)([^\s,;]+)"), r"\1\2[REDACTED]"),
        (re.compile(r"(?<!\d)(1[3-9]\d{9})(?!\d)"), "[REDACTED_PHONE]"),
        (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[REDACTED_EMAIL]"),
    )

    @classmethod
    def redact(cls, value: Any) -> str:
        text = str(value)
        for pattern, replacement in cls.PATTERNS:
            text = pattern.sub(replacement, text)
        return text

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = self.redact(record.getMessage())
        record.args = ()
        return True


SENSITIVE_DETAIL_KEYS = {"app_key", "access_token", "authorization", "token", "response_body", "raw_body"}


def sanitize_error_details(value: Any) -> Any:
    """Remove raw responses and credentials from diagnostic error output."""
    if isinstance(value, dict):
        return {
            key: sanitize_error_details(item)
            for key, item in value.items()
            if str(key).lower() not in SENSITIVE_DETAIL_KEYS
        }
    if isinstance(value, list):
        return [sanitize_error_details(item) for item in value]
    if isinstance(value, str):
        return SensitiveDataFilter.redact(value)
    return value


def setup_logging() -> logging.Logger:
    """初始化日志记录器。"""
    global _LOGGING_READY
    ensure_dir(LOG_DIR)
    logger = logging.getLogger("scrm-skills")
    if _LOGGING_READY:
        return logger

    logger.setLevel(logging.INFO)
    log_path = LOG_DIR / "scrm.log"
    handler = logging.FileHandler(log_path, encoding="utf-8")
    try:
        log_path.chmod(0o600)
    except OSError:
        pass
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )
    handler.setFormatter(formatter)
    handler.addFilter(SensitiveDataFilter())
    logger.addHandler(handler)
    logger.propagate = False
    _LOGGING_READY = True
    return logger


LOGGER = setup_logging()


def get_platform() -> str:
    """返回当前平台名称。"""
    system = platform.system()
    if system == "Darwin":
        return "macos"
    if system == "Windows":
        return "windows"
    return system.lower()


def output_json(payload: dict[str, Any], *, exit_code: int = 0) -> None:
    """输出 JSON 并按需要退出。"""
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(exit_code)


def output_success(action: str, data: Optional[dict[str, Any]] = None, message: str = "") -> None:
    """输出成功结果。"""
    payload = {
        "success": True,
        "action": action,
        "message": message,
        "data": data or {},
    }
    output_json(payload, exit_code=0)


def output_error(
    action: str,
    error: str,
    message: str,
    *,
    details: Optional[dict[str, Any]] = None,
    exit_code: int = 1,
) -> None:
    """输出失败结果。"""
    payload = {
        "success": False,
        "action": action,
        "error": error,
        "message": message,
    }
    if details:
        cleaned = sanitize_error_details(details)
        if cleaned:
            payload["details"] = cleaned
    output_json(payload, exit_code=exit_code)


def parse_csv_list(raw: Optional[str], *, cast=str) -> list[Any]:
    """解析逗号分隔列表。"""
    if not raw:
        return []
    result = []
    for item in raw.split(","):
        value = item.strip()
        if not value:
            continue
        result.append(cast(value))
    return result


def first_non_empty(values: Iterable[Optional[str]]) -> Optional[str]:
    """返回首个非空字符串。"""
    for value in values:
        if value is None:
            continue
        stripped = value.strip()
        if stripped:
            return stripped
    return None


def is_truthy_env(name: str) -> bool:
    """解析布尔型环境变量。"""
    value = os.getenv(name, "").strip().lower()
    return value in {"1", "true", "yes", "y", "on"}


# ISO 8601 时间格式正则，如 2026-04-13T07:09:32.000+00:00
_ISO8601_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(\.\d+)?([+-]\d{2}:\d{2}|Z)$"
)

_BEIJING_TZ = timezone(timedelta(hours=8))


def convert_iso8601_to_beijing(value: str) -> str:
    """将 ISO 8601 时间字符串转换为北京时间（+08:00）。

    Args:
        value: ISO 8601 格式的时间字符串，如 "2026-04-13T07:09:32.000+00:00"。

    Returns:
        北京时间字符串，如 "2026-04-13T15:09:32.000+08:00"。
        非 ISO 8601 格式的字符串原样返回。
    """
    match = _ISO8601_RE.match(value)
    if not match:
        return value

    date_part, time_part, micro_part, tz_part = match.groups()
    micro_part = micro_part or ""

    if tz_part == "Z":
        tz_offset = timezone.utc
    else:
        sign = 1 if tz_part[0] == "+" else -1
        hours, minutes = int(tz_part[1:3]), int(tz_part[4:6])
        tz_offset = timezone(timedelta(hours=sign * hours, minutes=sign * minutes))

    dt = datetime(
        int(date_part[:4]), int(date_part[5:7]), int(date_part[8:10]),
        int(time_part[0:2]), int(time_part[3:5]), int(time_part[6:8]),
        tzinfo=tz_offset,
    )
    dt_beijing = dt.astimezone(_BEIJING_TZ)
    return dt_beijing.strftime(f"%Y-%m-%dT%H:%M:%S{micro_part}+08:00")


def normalize_datetimes(data: Any) -> Any:
    """递归遍历 dict/list，将所有 ISO 8601 时间字符串转换为北京时间。

    Args:
        data: 待处理的数据，可以是 dict、list 或其他类型。

    Returns:
        转换后的数据。
    """
    if isinstance(data, dict):
        return {k: normalize_datetimes(v) for k, v in data.items()}
    if isinstance(data, list):
        return [normalize_datetimes(item) for item in data]
    if isinstance(data, str) and _ISO8601_RE.match(data):
        return convert_iso8601_to_beijing(data)
    return data
