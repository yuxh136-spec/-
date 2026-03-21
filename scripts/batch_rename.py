#!/usr/bin/env python3
"""Batch rename files from a CSV mapping without overwriting existing files.

Expected CSV columns:
- 原文件名
- 新文件名

Behavior:
- Sanitizes illegal filename characters.
- Preserves the original file extension if the new filename omits one.
- Avoids overwriting existing files by appending (2), (3), ...
- Can work in-place or across directories.
"""

from __future__ import annotations

import argparse
import csv
import re
import shutil
from pathlib import Path
from typing import Iterable

ILLEGAL_CHARS_RE = re.compile(r'[\\/:*?"<>|]')
WHITESPACE_RE = re.compile(r'\s+')


def sanitize_filename(name: str) -> str:
    """Remove illegal filename characters and normalize whitespace."""
    cleaned = ILLEGAL_CHARS_RE.sub("-", name)
    cleaned = WHITESPACE_RE.sub(" ", cleaned).strip().strip(".")
    cleaned = re.sub(r"-+", "-", cleaned)
    return cleaned or "untitled"


def ensure_extension(new_name: str, original_name: str) -> str:
    """Preserve the original suffix if the new filename has no suffix."""
    new_path = Path(new_name)
    original_suffix = Path(original_name).suffix
    if new_path.suffix:
        return new_name
    return f"{new_name}{original_suffix}"


def dedupe_path(target: Path) -> Path:
    """Append numbered suffixes if the target path already exists."""
    if not target.exists():
        return target

    stem = target.stem
    suffix = target.suffix
    parent = target.parent
    counter = 2
    while True:
        candidate = parent / f"{stem}({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def read_rows(csv_path: Path) -> Iterable[dict[str, str]]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"原文件名", "新文件名"}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV 缺少必要列: {', '.join(sorted(missing))}")
        yield from reader


def build_target_name(raw_new_name: str, raw_old_name: str) -> str:
    candidate = ensure_extension(raw_new_name.strip(), raw_old_name.strip())
    path = Path(candidate)
    sanitized_stem = sanitize_filename(path.stem)
    sanitized_suffix = path.suffix
    return f"{sanitized_stem}{sanitized_suffix}"


def process(csv_path: Path, source_dir: Path, target_dir: Path, move: bool) -> int:
    target_dir.mkdir(parents=True, exist_ok=True)
    processed = 0

    for row in read_rows(csv_path):
        old_name = (row.get("原文件名") or "").strip()
        new_name = (row.get("新文件名") or "").strip()

        if not old_name or not new_name:
            print(f"[跳过] 映射不完整: {row}")
            continue

        source_path = source_dir / old_name
        if not source_path.exists():
            print(f"[跳过] 未找到源文件: {source_path}")
            continue

        final_name = build_target_name(new_name, old_name)
        target_path = dedupe_path(target_dir / final_name)

        if move:
            shutil.move(str(source_path), str(target_path))
            action = "移动"
        else:
            shutil.copy2(source_path, target_path)
            action = "复制"

        processed += 1
        print(f"[{action}] {source_path.name} -> {target_path.name}")

    return processed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="按 CSV 映射批量重命名文件")
    parser.add_argument("csv", type=Path, help="映射 CSV 路径，需包含‘原文件名’和‘新文件名’列")
    parser.add_argument("--source-dir", type=Path, default=Path("."), help="源文件目录，默认当前目录")
    parser.add_argument("--target-dir", type=Path, default=Path("renamed"), help="输出目录，默认 ./renamed")
    parser.add_argument("--move", action="store_true", help="默认复制；加此参数后改为移动")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    count = process(args.csv, args.source_dir, args.target_dir, args.move)
    print(f"完成，处理文件数: {count}")


if __name__ == "__main__":
    main()
