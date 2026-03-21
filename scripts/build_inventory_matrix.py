from __future__ import annotations

import csv
import re
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
POLICY_EXTS = {'.docx', '.doc', '.pdf', '.ofd'}
FIELDS = ['全行业', '工业', '交通', '建筑']
LEVELS = ['国家级', '省级', '市级']
YEARS = ['2021', '2022', '2023', '2024', '2025']
DIRECT_MUNICIPALITIES = ('北京市', '上海市', '天津市', '重庆市')


@dataclass
class Record:
    inventory_id: str
    file_path: str
    file_name: str
    extension: str
    file_size_bytes: int
    modified_time_utc: str
    source_folder: str
    year: str
    year_confidence: str
    field: str
    field_confidence: str
    level: str
    level_confidence: str
    policy_title: str
    title_confidence: str
    source_verification_status: str
    duplicate_flag: str
    duplicate_group: str
    incomplete_flag: str
    inventory_category: str
    mapping_candidate_status: str
    mapped_slot_id: str
    mapped_seq: str
    notes: str
    extracted_text_snippet: str


def detect_source_dir() -> tuple[Path, str]:
    expected = ROOT / 'existing_policies'
    if expected.exists() and any(p.is_file() for p in expected.rglob('*')):
        return expected, 'existing_policies/'
    return ROOT, '仓库根目录（未发现 existing_policies/，按旧文件现状盘点）'


def list_policy_files(base: Path) -> list[Path]:
    if base == ROOT:
        return sorted(
            [p for p in ROOT.iterdir() if p.is_file() and p.suffix.lower() in POLICY_EXTS],
            key=lambda p: p.name,
        )
    return sorted(
        [p for p in base.rglob('*') if p.is_file() and p.suffix.lower() in POLICY_EXTS],
        key=lambda p: str(p.relative_to(ROOT)),
    )


def extract_docx_text(path: Path) -> str:
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    try:
        with zipfile.ZipFile(path) as zf:
            xml = zf.read('word/document.xml')
        root = ET.fromstring(xml)
        text = ''.join(t.text for t in root.iter(ns + 't') if t.text)
        return re.sub(r'\s+', ' ', text).strip()
    except Exception:
        return ''


def extract_pdf_text(path: Path) -> str:
    try:
        raw = path.read_bytes().decode('latin1', errors='ignore')
    except Exception:
        return ''
    matches = re.findall(r'[\u4e00-\u9fffA-Za-z0-9（）()《》“”、，：\-]{8,}', raw)
    text = ' '.join(matches)
    return re.sub(r'\s+', ' ', text).strip()


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == '.docx':
        return extract_docx_text(path)
    if suffix == '.pdf':
        return extract_pdf_text(path)
    return ''


def normalize_field(raw: str) -> tuple[str, str]:
    if '全行业' in raw:
        return '全行业', '高'
    if '交通' in raw:
        return '交通', '高'
    if '建筑' in raw:
        return '建筑', '高'
    if '工业' in raw:
        return '工业', '高'
    return '待人工确认', '低'


def infer_level(text: str) -> tuple[str, str]:
    text = text.strip()
    national_patterns = [
        r'^国务院办公厅', r'^国务院', r'^国家发展改革委', r'^国家能源局', r'^工业和信息化部',
        r'^住房和城乡建设部', r'^交通运输部', r'^生态环境部', r'^国家发展改革委办公厅',
        r'^国家发展改革委等', r'^工业和信息化部国家发展改革委生态环境部'
    ]
    if any(re.search(pattern, text) for pattern in national_patterns):
        return '国家级', '高'
    if any(text.startswith(m) for m in DIRECT_MUNICIPALITIES):
        return '省级', '高'
    if re.search(r'^[^\s]{1,12}(省|自治区)', text) or text.startswith('新疆生产建设兵团'):
        return '省级', '高'
    if text.startswith('省'):
        return '省级', '低'
    if re.search(r'^[^\s]{1,12}市', text):
        return '市级', '高'
    province_keywords = ['省人民政府', '省政府', '省发展改革委', '省发展和改革委员会', '省交通运输厅', '省生态环境厅', '省住房城乡建设厅', '省能源局', '自治区', '兵团']
    if any(k in text for k in province_keywords):
        return '省级', '中'
    if any(m in text for m in DIRECT_MUNICIPALITIES):
        return '省级', '中'
    if re.search(r'[^\s]{1,12}(省|自治区)', text):
        return '省级', '中'
    city_keywords = ['市人民政府', '市政府', '市发展改革委', '市发展和改革委员会', '市交通运输局', '市住房和城乡建设局', '市政管理局']
    if any(k in text for k in city_keywords):
        return '市级', '中'
    return '待人工确认', '低'


def build_record(path: Path, source_folder: str, idx: int) -> Record:
    rel = path.relative_to(ROOT).as_posix()
    stem = path.stem
    text = extract_text(path)
    year_match = re.match(r'^(20\d{2})', path.name)
    year = year_match.group(1) if year_match else '待人工确认'
    year_confidence = '高' if year_match else '低'

    field, field_confidence = normalize_field(path.name)

    title_part = stem
    if year_match:
        title_part = re.sub(r'^20\d{2}(?:-\d{1,2}){0,2}\s*-?', '', title_part)
    title_part = re.sub(r'^(全行业|工业|交通业|交通|建筑业|建筑)-?', '', title_part).strip('- ').strip()

    notes = []
    if '关于印发.docx' in path.name and text:
        m = re.search(r'([^。\n]{5,120}?关于印发《[^》]+》的通知)', text)
        if m:
            title_part = m.group(1)
            notes.append('标题根据正文前段补全')
    elif path.name.endswith('关于印发.docx') and text:
        m = re.search(r'([^。\n]{5,120}?关于印发[^。\n]{1,80})', text)
        if m:
            title_part = m.group(1)
            notes.append('标题根据正文前段补全')
    elif title_part == '' and text:
        title_part = text[:80]
        notes.append('标题根据正文片段提取')

    title_confidence = '高'
    if title_part != stem and ('补全' in ' '.join(notes) or text):
        title_confidence = '中'
    if title_part == stem or not title_part:
        title_confidence = '中'
    if not title_part:
        title_part = '待人工确认'
        title_confidence = '低'

    level_text = f'{title_part} {text[:200]}'.strip()
    level, level_confidence = infer_level(level_text or path.name)

    if rel == '2022-08-30-工业-省发展改革委等关于印发进一步推进电能替代工作实施方案的通知.docx':
        notes.append('可判断为省级，但具体省份缺失')
    if rel == '2023-全行业-北京市可再生能源替代行动方案.pdf':
        notes.append('文件名仅含年份，缺少月日')
    if rel == '2023-10-25-全行业国家发展改革委等四部门关于促进炼油行业绿色创新高质量发展的指导意见.docx':
        field = '待人工确认'
        field_confidence = '低'
        notes.append('文件名中行业分隔不规范，且标题更接近工业领域')

    incomplete_reasons = []
    for label, value in [('年份', year), ('领域', field), ('层级', level), ('政策标题', title_part)]:
        if value == '待人工确认':
            incomplete_reasons.append(f'{label}待人工确认')
    if rel == '2022-08-30-工业-省发展改革委等关于印发进一步推进电能替代工作实施方案的通知.docx':
        incomplete_reasons.append('具体省份待人工确认')
    if rel == '2023-全行业-北京市可再生能源替代行动方案.pdf':
        incomplete_reasons.append('发布日期缺少月日')

    return Record(
        inventory_id=f'INV-{idx:03d}',
        file_path=rel,
        file_name=path.name,
        extension=path.suffix.lower(),
        file_size_bytes=path.stat().st_size,
        modified_time_utc=str(int(path.stat().st_mtime)),
        source_folder=source_folder,
        year=year,
        year_confidence=year_confidence,
        field=field,
        field_confidence=field_confidence,
        level=level,
        level_confidence=level_confidence,
        policy_title=title_part,
        title_confidence=title_confidence,
        source_verification_status='已有库存文件（来源待核）',
        duplicate_flag='否',
        duplicate_group='',
        incomplete_flag='是' if incomplete_reasons else '否',
        inventory_category='信息不完整文件' if incomplete_reasons else '已有库存文件（来源待核）',
        mapping_candidate_status='待处理',
        mapped_slot_id='',
        mapped_seq='',
        notes='；'.join(notes + incomplete_reasons),
        extracted_text_snippet=(text[:160] if text else ''),
    )


def normalize_title_for_dupe(title: str) -> str:
    title = title.replace('等四部门', '等部门').replace('办公室', '').replace('办公厅', '')
    return re.sub(r'[\s《》“”"、，,：:（）()\-]', '', title)


def assign_duplicates(records: list[Record]) -> None:
    groups = defaultdict(list)
    for record in records:
        key = (record.year, normalize_title_for_dupe(record.policy_title))
        groups[key].append(record)
    dup_index = 1
    for members in groups.values():
        if len(members) < 2:
            continue
        group_id = f'DUP-{dup_index:02d}'
        dup_index += 1
        for record in members:
            record.duplicate_flag = '是'
            record.duplicate_group = group_id
            record.inventory_category = '疑似重复文件'
            record.notes = '；'.join(filter(None, [record.notes, f'疑似与同组文件重复：{group_id}']))


def rank_record(record: Record) -> tuple[int, int, int]:
    duplicate_penalty = 1 if record.duplicate_flag == '是' else 0
    incomplete_penalty = 1 if record.incomplete_flag == '是' else 0
    confidence_score = {'高': 0, '中': 1, '低': 2}.get(record.title_confidence, 2) + {'高': 0, '中': 1, '低': 2}.get(record.level_confidence, 2)
    return (duplicate_penalty, incomplete_penalty, confidence_score)


def build_master_matrix(records: list[Record]) -> list[dict[str, str]]:
    slot_rows = []
    eligible = [r for r in records if r.year in YEARS and r.field in FIELDS and r.level in LEVELS]
    groups = defaultdict(list)
    for record in eligible:
        groups[(record.year, record.field, record.level)].append(record)
    for members in groups.values():
        members.sort(key=lambda r: (rank_record(r), r.file_name))

    chosen = {}
    for key, members in groups.items():
        for seq, record in enumerate(members[:2], start=1):
            chosen[(key[0], key[1], key[2], seq)] = record
            record.mapping_candidate_status = '已映射'
            record.mapped_slot_id = f'{key[0]}-{key[1]}-{key[2]}-{seq:02d}'
            record.mapped_seq = str(seq)

    for year in YEARS:
        for field in FIELDS:
            for level in LEVELS:
                for seq in (1, 2):
                    slot_id = f'{year}-{field}-{level}-{seq:02d}'
                    mapped = chosen.get((year, field, level, seq))
                    slot_rows.append({
                        'slot_id': slot_id,
                        'year': year,
                        'field': field,
                        'level': level,
                        'seq': str(seq),
                        'slot_status': '已填入旧库存（来源待核）' if mapped else '待补充',
                        'mapped_inventory_id': mapped.inventory_id if mapped else '',
                        'mapped_file_path': mapped.file_path if mapped else '',
                        'mapped_policy_title': mapped.policy_title if mapped else '',
                        'mapped_source_status': mapped.source_verification_status if mapped else '',
                        'mapping_confidence': '待确认' if mapped and (mapped.incomplete_flag == '是' or mapped.duplicate_flag == '是') else ('初步可用' if mapped else ''),
                        'notes': mapped.notes if mapped else '',
                    })
    return slot_rows


def mark_unmapped(records: list[Record]) -> None:
    for record in records:
        if record.mapping_candidate_status == '待处理':
            if record.year in YEARS and record.field in FIELDS and record.level in LEVELS:
                record.mapping_candidate_status = '可映射但未进入前2序号'
            else:
                record.mapping_candidate_status = '待确认'


def write_inventory(records: list[Record], path: Path) -> None:
    fields = list(Record.__dataclass_fields__.keys())
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for record in records:
            writer.writerow(record.__dict__)


def write_matrix(rows: list[dict[str, str]], path: Path) -> None:
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    source_dir, source_label = detect_source_dir()
    files = list_policy_files(source_dir)
    records = [build_record(path, source_label, idx) for idx, path in enumerate(files, start=1)]
    assign_duplicates(records)
    matrix_rows = build_master_matrix(records)
    mark_unmapped(records)
    write_inventory(records, ROOT / 'inventory.csv')
    write_matrix(matrix_rows, ROOT / 'master_matrix.csv')

    stats = {
        'inventory_total': len(records),
        'classifiable_total': sum(1 for r in records if all(v != '待人工确认' for v in (r.year, r.field, r.level, r.policy_title))),
        'incomplete_total': sum(1 for r in records if r.incomplete_flag == '是'),
        'duplicate_total': sum(1 for r in records if r.duplicate_flag == '是'),
        'matrix_filled_total': sum(1 for row in matrix_rows if row['slot_status'] == '已填入旧库存（来源待核）'),
    }
    print(stats)


if __name__ == '__main__':
    main()
