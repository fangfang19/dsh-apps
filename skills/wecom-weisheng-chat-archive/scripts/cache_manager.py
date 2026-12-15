#!/usr/bin/env python3
"""Safely inspect or purge files created under the Skill state directory."""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

from utils import STATE_DIR


DEFAULT_AREAS = ("cache", "query-cache", "downloads")
OPTIONAL_AREAS = ("logs",)


def validate_state_root(path: Path) -> Path:
    state = path.resolve()
    home = Path.home().resolve()
    if state == Path(state.anchor) or state == home or len(state.parts) < 3:
        raise ValueError("拒绝在文件系统根目录、用户主目录或过宽目录中执行缓存清理")
    return state


def is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def locked(path: Path, area: Path) -> bool:
    return any((parent / ".lock").exists() for parent in (path.parent, *path.parents) if is_within(parent, area))


def candidates(areas: list[Path], cutoff: float) -> tuple[list[Path], int]:
    files: list[Path] = []
    skipped = 0
    try:
        state = validate_state_root(STATE_DIR)
    except ValueError as exc:
        parser.error(str(exc))
    for area in areas:
        if not is_within(area, state) or area == state or not area.exists():
            continue
        for path in area.rglob("*"):
            if path.is_symlink():
                skipped += 1
                continue
            if not path.is_file() or path.name == ".lock":
                continue
            try:
                if path.stat().st_mtime <= cutoff and not locked(path, area):
                    files.append(path)
                elif locked(path, area):
                    skipped += 1
            except OSError:
                skipped += 1
    return files, skipped


def remove_empty_directories(areas: list[Path]) -> int:
    removed = 0
    for area in areas:
        if not area.exists():
            continue
        directories = sorted((path for path in area.rglob("*") if path.is_dir() and not path.is_symlink()), key=lambda item: len(item.parts), reverse=True)
        for path in directories:
            try:
                path.rmdir()
                removed += 1
            except OSError:
                pass
    return removed


def main() -> int:
    parser = argparse.ArgumentParser(description="清理本 Skill 创建的缓存；不会删除 config.json")
    parser.add_argument("--older-than-days", type=float, default=7, help="清理最后修改时间早于指定天数的文件；默认 7 天")
    parser.add_argument("--all", action="store_true", help="清理所有年龄的缓存文件")
    parser.add_argument("--include-logs", action="store_true", help="同时清理日志；默认保留日志")
    parser.add_argument("--dry-run", action="store_true", help="仅列出统计，不删除")
    args = parser.parse_args()
    if args.older_than_days < 0:
        parser.error("--older-than-days 不能小于 0")

    state = STATE_DIR.resolve()
    area_names = list(DEFAULT_AREAS) + (list(OPTIONAL_AREAS) if args.include_logs else [])
    areas = [(state / name).resolve() for name in area_names]
    cutoff = time.time() + 1 if args.all else time.time() - args.older_than_days * 86400
    files, skipped = candidates(areas, cutoff)
    bytes_total = sum(path.stat().st_size for path in files if path.exists())
    deleted = 0
    if not args.dry_run:
        for path in files:
            try:
                path.unlink()
                deleted += 1
            except OSError:
                skipped += 1
        removed_directories = remove_empty_directories(areas)
    else:
        removed_directories = 0
    result = {
        "success": True,
        "dry_run": args.dry_run,
        "state_dir": str(state),
        "areas": area_names,
        "matched_files": len(files),
        "deleted_files": deleted,
        "matched_bytes": bytes_total,
        "removed_empty_directories": removed_directories,
        "skipped_locked_or_unreadable": skipped,
        "config_preserved": True,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
