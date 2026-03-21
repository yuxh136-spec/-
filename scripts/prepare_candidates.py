#!/usr/bin/env python3
"""Prepare candidate policy records from a CSV file.

This script is designed for a human-in-the-loop workflow:
- It does NOT search the internet.
- It does NOT verify whether a policy is real.
- It only normalizes, enriches, and flags candidate rows that users already collected.

Main features:
- Read a CSV with partially filled candidate fields.
- Normalize publication dates to YYYYMMDD when possible.
- Sanitize policy titles for safe filename generation.
- Generate a suggested filename based on date + industry + level + title.
- Preserve the original file extension when 原文件名 contains one.
- Flag possible duplicates using a simple rule:
  similar title + same date + same issuing agency.
- Write a cleaned CSV for later review.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import re
from pathlib import Path
from typing import Iterable

# Reuse the same illegal-character rule used by the rename workflow.
ILLEGAL_CHARS_RE = re.compile(r'[\\/:*?"<>|]')
WHITESPACE_RE = re.compile(r'\s+')
NON_DIGIT_RE = re.compile(r'\D+')

# Standard values used across the project.
VALID_INDUSTRIES = {"全行业", "交通业", "建筑业", "工业"}
VALID_LEVELS = {"全国", "省级", "市级"}

# The script accepts rows that may omit some of these fields, but it will create
# them in the output so the cleaned CSV remains stable and easy to review.
OUTPUT_FIELDS = [
    "年份",
    "行业",
    "层级",
    "政策标题",
    "发文机关",
    "发布日期",
    "链接",
    "是否全文",
    "是否附件",
    "关键词命中",
    "初步备注",
    "是否疑似重复",
    "人工复核结论",
    "原文件名",
    "规范化发布日期",
    "日期待人工确认",
    "层级待人工确认",
    "清理后政策标题",
    "建议文件名",
    "重复标记说明",
]

OPTIONAL_INPUT_FIELDS = [
    "年份",
    "行业",
    "层级",
    "政策标题",
    "发文机关",
    "发布日期",
    "链接",
    "是否全文",
    "是否附件",
    "关键词命中",
    "初步备注",
    "是否疑似重复",
    "人工复核结论",
    "原文件名",
]


def read_rows(csv_path: Path) -> list[dict[str, str]]:
    """Read rows from CSV and normalize missing keys to empty strings."""
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV 文件缺少表头。")

        rows: list[dict[str, str]] = []
        for raw_row in reader:
            row = {field: (raw_row.get(field) or "").strip() for field in OPTIONAL_INPUT_FIELDS}
            rows.append(row)
        return rows


def sanitize_filename_part(text: str) -> str:
    """Make a string safe for use inside filenames."""
    cleaned = ILLEGAL_CHARS_RE.sub("-", text)
    cleaned = WHITESPACE_RE.sub(" ", cleaned).strip().strip(".")
    cleaned = re.sub(r"-+", "-", cleaned)
    return cleaned or "未命名政策"


def normalize_date(raw_date: str) -> tuple[str, str]:
    """Return (normalized_date, needs_manual_confirmation).

    Supported examples:
    - 2024-01-15
    - 2024/01/15
    - 2024.01.15
    - 20240115
    - 2024年1月15日

    If the date is incomplete or ambiguous, return an empty normalized date and
    mark it for manual confirmation.
    """
    raw_date = raw_date.strip()
    if not raw_date:
        return "", "是"

    # First try structured matching so formats like “2023年8月9日” can be
    # normalized into 20230809 instead of being treated as ambiguous.
    match = re.search(r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", raw_date)
    if match:
        year, month, day = match.groups()
        month = month.zfill(2)
        day = day.zfill(2)
        if is_valid_ymd(year, month, day):
            return f"{year}{month}{day}", "否"

    digits = NON_DIGIT_RE.sub("", raw_date)
    if len(digits) == 8:
        year = digits[0:4]
        month = digits[4:6]
        day = digits[6:8]
        if is_valid_ymd(year, month, day):
            return f"{year}{month}{day}", "否"

    # Common partial forms such as 2024-01 or 2024年1月 should not be guessed.
    return "", "是"


def is_valid_ymd(year: str, month: str, day: str) -> bool:
    """Lightweight date validation without external dependencies."""
    try:
        year_i = int(year)
        month_i = int(month)
        day_i = int(day)
    except ValueError:
        return False

    if year_i < 1900 or year_i > 2100:
        return False
    if month_i < 1 or month_i > 12:
        return False

    days_in_month = [31, 29 if is_leap_year(year_i) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return 1 <= day_i <= days_in_month[month_i - 1]


def is_leap_year(year: int) -> bool:
    return year % 400 == 0 or (year % 4 == 0 and year % 100 != 0)


def infer_year(row: dict[str, str], normalized_date: str) -> str:
    """Prefer the explicit year; otherwise derive it from the normalized date."""
    year = row.get("年份", "").strip()
    if year:
        return year
    if normalized_date:
        return normalized_date[:4]
    return ""


def normalize_level(level: str) -> tuple[str, str]:
    """Return (normalized_level, needs_manual_confirmation)."""
    level = level.strip()
    if level in VALID_LEVELS:
        return level, "否"
    if not level:
        return "", "是"
    return level, "是"


def normalize_industry(industry: str) -> str:
    """Keep standard values when possible; otherwise preserve the raw value."""
    industry = industry.strip()
    if industry in VALID_INDUSTRIES:
        return industry
    return industry


def extract_suffix(original_filename: str) -> str:
    """Preserve the original extension if present."""
    original_filename = original_filename.strip()
    if not original_filename:
        return ""
    return Path(original_filename).suffix


def build_suggested_filename(
    normalized_date: str,
    industry: str,
    level: str,
    cleaned_title: str,
    original_filename: str,
) -> str:
    """Generate the standardized filename suggested by the project rules."""
    parts = [
        normalized_date or "待确认日期",
        industry or "待确认行业",
        level or "待确认层级",
        cleaned_title or "未命名政策",
    ]
    base_name = "-".join(parts)
    suffix = extract_suffix(original_filename)
    return f"{base_name}{suffix}"


def titles_similar(title_a: str, title_b: str) -> bool:
    """Simple title similarity check using normalized text and sequence ratio."""
    normalized_a = compact_text(title_a)
    normalized_b = compact_text(title_b)
    if not normalized_a or not normalized_b:
        return False
    if normalized_a == normalized_b:
        return True
    ratio = difflib.SequenceMatcher(None, normalized_a, normalized_b).ratio()
    return ratio >= 0.88


def compact_text(text: str) -> str:
    """Remove whitespace and common punctuation noise for rough comparison."""
    text = text.strip()
    text = re.sub(r"[\s\-—_()（）《》【】\[\]：:，,。.;；]", "", text)
    return text


def flag_possible_duplicates(rows: list[dict[str, str]]) -> None:
    """Mark likely duplicates in-place.

    Rule used by request:
    - similar title
    - same normalized date
    - same issuing agency
    """
    for index, current in enumerate(rows):
        matches: list[str] = []
        current_title = current.get("政策标题", "")
        current_date = current.get("规范化发布日期", "")
        current_agency = current.get("发文机关", "")

        if not current_title or not current_date or not current_agency:
            continue

        for other_index, other in enumerate(rows):
            if index == other_index:
                continue

            same_date = current_date == other.get("规范化发布日期", "")
            same_agency = current_agency == other.get("发文机关", "")
            similar_title = titles_similar(current_title, other.get("政策标题", ""))

            if same_date and same_agency and similar_title:
                matches.append(f"第{other_index + 2}行")

        if matches:
            current["是否疑似重复"] = "是"
            current["重复标记说明"] = "可能与" + "、".join(matches) + "重复"
        else:
            current["是否疑似重复"] = current.get("是否疑似重复", "") or "否"
            current["重复标记说明"] = current.get("重复标记说明", "")


def prepare_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Normalize, enrich, and flag rows for output."""
    prepared: list[dict[str, str]] = []

    for row in rows:
        title = row.get("政策标题", "")
        cleaned_title = sanitize_filename_part(title)
        normalized_date, date_needs_confirmation = normalize_date(row.get("发布日期", ""))
        normalized_level, level_needs_confirmation = normalize_level(row.get("层级", ""))
        normalized_industry = normalize_industry(row.get("行业", ""))
        suggested_filename = build_suggested_filename(
            normalized_date=normalized_date,
            industry=normalized_industry,
            level=normalized_level,
            cleaned_title=cleaned_title,
            original_filename=row.get("原文件名", ""),
        )

        prepared_row = {field: row.get(field, "") for field in OPTIONAL_INPUT_FIELDS}
        prepared_row["年份"] = infer_year(row, normalized_date)
        prepared_row["行业"] = normalized_industry
        prepared_row["层级"] = normalized_level
        prepared_row["规范化发布日期"] = normalized_date
        prepared_row["日期待人工确认"] = date_needs_confirmation
        prepared_row["层级待人工确认"] = level_needs_confirmation
        prepared_row["清理后政策标题"] = cleaned_title
        prepared_row["建议文件名"] = suggested_filename
        prepared_row["重复标记说明"] = ""

        # Help reviewers when important fields are missing.
        remarks = [prepared_row.get("初步备注", "").strip()] if prepared_row.get("初步备注", "") else []
        if not title:
            remarks.append("缺少政策标题，待人工补充")
        if not normalized_date:
            remarks.append("发布日期待人工确认")
        if level_needs_confirmation == "是":
            remarks.append("层级待人工确认")
        prepared_row["初步备注"] = "；".join(remarks)

        # Keep the human-review field stable when blank.
        prepared_row["人工复核结论"] = prepared_row.get("人工复核结论", "") or "待核验"
        prepared.append(prepared_row)

    flag_possible_duplicates(prepared)
    return prepared


def write_rows(csv_path: Path, rows: Iterable[dict[str, str]]) -> None:
    """Write cleaned rows using a stable column order."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        for row in rows:
            output_row = {field: row.get(field, "") for field in OUTPUT_FIELDS}
            writer.writerow(output_row)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="整理候选政策记录并生成 cleaned_candidates.csv")
    parser.add_argument("input_csv", type=Path, help="输入 CSV 路径")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("cleaned_candidates.csv"),
        help="输出 CSV 路径，默认 ./cleaned_candidates.csv",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = read_rows(args.input_csv)
    cleaned_rows = prepare_rows(rows)
    write_rows(args.output, cleaned_rows)
    print(f"完成，输出文件: {args.output}")
    print(f"处理记录数: {len(cleaned_rows)}")


if __name__ == "__main__":
    main()
