from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INVENTORY_PATH = ROOT / 'inventory.csv'
MATRIX_PATH = ROOT / 'master_matrix.csv'
PRIORITY_PATH = ROOT / 'priority_processing_list.csv'

SOURCE_CONFIRMED = {'已确认官方正文页', '已确认官方附件页'}

MANUAL = {
    'INV-001': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.ndrc.gov.cn/xwdt/tzgg/202109/t20210929_1298126.html?code=&state=12',
        'source_url_type': '国家发展改革委正文页',
        'source_note': '国家发展改革委通知公告原文页。',
        'recommended_action': '保留当前落位，后续仅需人工复核主题相关性。',
        'retain_decision': '保留',
    },
    'INV-002': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://swj.hebei.gov.cn/system/2021/12/31/030135382.shtml',
        'source_url_type': '河北省机关事务管理局正文页',
        'source_note': '省级主管部门正式发布页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-003': {
        'field': '全行业',
        'field_confidence': '中',
        'policy_title': '江苏省发展改革委等关于印发进一步推进电能替代工作实施方案的通知',
        'title_confidence': '中',
        'incomplete_flag': '否',
        'inventory_category': '已有库存文件（来源待核）',
        'source_verification_status': '待人工补源',
        'source_url': 'https://www.ndrc.gov.cn/fggz/zcssfz/dffz/202208/t20220829_1334064.html',
        'source_url_type': '国家发展改革委地方动态页（非原始发文页）',
        'source_note': '已从正文片段与国家发展改革委地方动态确认系江苏省文件，但原始江苏省发改委正式发文页暂未检到。',
        'problem_type': '来源待核 / 落位待确认',
        'priority_level': 'P0',
        'priority_rank': '1',
        'recommended_action': '保留为 2022-全行业-省级 候选，继续补江苏省原始发文页；未补到前不要视为已验证。',
        'retain_decision': '待确认保留',
    },
    'INV-004': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.gov.cn/zhengce/zhengceku/2022-07/13/content_5700752.htm',
        'source_url_type': '中国政府网国务院部门文件页',
        'source_note': '中国政府网收录的正式政策全文页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-005': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.mee.gov.cn/xxgk2018/xxgk/xxgk10/202208/t20220802_990575.html',
        'source_url_type': '生态环境部正文页',
        'source_note': '部委联合印发文件的正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-006': {
        'source_verification_status': '已确认官方附件页',
        'source_url': 'https://hunan.gov.cn/hnszf/xxgk/wjk/szbm/szfzcbm_19689/sfzhggwyh_19690/gfxwj_19691/202210/29048516/files/26bdeaf604ca481d9c3d30c611c72097.pdf',
        'source_url_type': '湖南省政府官方PDF附件',
        'source_note': '湖南省政府公开的正式PDF附件。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-007': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.yinchuan.gov.cn/xxgk/bmxxgkml/ycsszglj_38951/xxgkml_38954/zdgz_38964/202209/t20220923_3791443.html',
        'source_url_type': '银川市政府部门正文页',
        'source_note': '银川市政管理局正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-008': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.qingdao.gov.cn/zwgk/zdgk/fgwj/zcwj/szfgw/2022gw/qzbz_2022/202209/t20220923_6405161.shtml',
        'source_url_type': '青岛市政府办公厅正文页',
        'source_note': '青岛市政府正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-009': {
        'source_verification_status': '待人工补源',
        'source_url': 'https://jtyst.jiangsu.gov.cn/art/2023/2/10/art_41904_10746791.html',
        'source_url_type': '江苏省交通运输厅新闻发布页（非正式全文）',
        'source_note': '已确认系官方发布消息，但当前仅检到“正式印发”新闻页，尚未检到正式方案全文/附件。',
        'problem_type': '来源待核',
        'priority_level': 'P1',
        'priority_rank': '4',
        'recommended_action': '继续补正式方案全文或附件；未补到前保留落位但标注待核。',
        'retain_decision': '待确认保留',
    },
    'INV-010': {
        'field': '工业',
        'field_confidence': '高',
        'incomplete_flag': '否',
        'inventory_category': '疑似重复文件',
        'mapping_candidate_status': '不落位（与INV-012重复）',
        'mapped_slot_id': '',
        'mapped_seq': '',
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.ndrc.gov.cn/xxgk/zcfb/tz/202310/t20231025_1361500.html',
        'source_url_type': '国家发展改革委正文页',
        'source_note': '与 INV-012 对应同一官方来源。',
        'problem_type': '疑似重复 / 尚未正常落位',
        'priority_level': 'P0',
        'priority_rank': '2',
        'duplicate_with_inventory_id': 'INV-012',
        'duplicate_basis': '标题近同、发布日期相同（2023-10-25）、正文同为发改能源〔2023〕1364号，且当前文件名行业分隔错误。',
        'recommended_action': '按重复件处理，保留 INV-012，INV-010 可从矩阵候选中剔除。',
        'retain_decision': '可剔除',
    },
    'INV-011': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.zhoukou.gov.cn/page_pc/zwgk/jcxxgk/zfwj/zzb/2023/article13bf6217e8c34541bada9efaca26c238.html',
        'source_url_type': '周口市政府正文页',
        'source_note': '周口市人民政府办公室正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-012': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.ndrc.gov.cn/xxgk/zcfb/tz/202310/t20231025_1361500.html',
        'source_url_type': '国家发展改革委正文页',
        'source_note': '与 INV-010 重复组中保留此条。',
        'duplicate_with_inventory_id': 'INV-010',
        'duplicate_basis': '标题近同、发布日期相同（2023-10-25）、正文同源。',
        'recommended_action': '作为重复组主记录保留。',
        'retain_decision': '保留（重复组主记录）',
    },
    'INV-013': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://hunan.gov.cn/hnszf/szf/hnzb_18/c102939/202401/szfbgtwj_98720_88_1qqcuhkgvehermhkrrgnckumddvqsemgdhcscguemrbsvtvegftmrskmsnbgghgvhubedm/202401/t20240116_32626453.html',
        'source_url_type': '湖南省政府办公厅正文页',
        'source_note': '湖南省政府办公厅正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-014': {
        'incomplete_flag': '否',
        'inventory_category': '已有库存文件（来源待核）',
        'source_verification_status': '已确认官方附件页',
        'source_url': 'https://fgw.beijing.gov.cn/fgwzwgk/2024zcwj/bwqtwj/202306/W020240625642005217796.pdf',
        'source_url_type': '北京市发展改革委官方PDF附件',
        'source_note': '已确认官方PDF；另有北京市发展改革委 2023-06-28 解读页可辅助核对发布时间。',
        'recommended_action': '可稳定保留；如后续需要精确发布日期，可再回补发文页。',
        'retain_decision': '保留',
    },
    'INV-015': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.fujian.gov.cn/zwgk/zfxxgk/szfwj/jgzz/hjnyzcwj/202411/t20241107_6563151.htm',
        'source_url_type': '福建省政府正文页',
        'source_note': '福建省人民政府正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-016': {
        'source_verification_status': '待人工补源',
        'source_url': 'https://www.xjakt.gov.cn/xjakt/c104905/202403/f4e7906896fe47bdaf3857e17a2e9bf2.shtml',
        'source_url_type': '政府转载全文页（非国务院原始页）',
        'source_note': '已检到地方政府转载全文，但暂未检到国务院/中国政府网原始公开页。',
        'problem_type': '来源待核',
        'priority_level': 'P1',
        'priority_rank': '5',
        'recommended_action': '继续补中国政府网或国务院办公厅原始来源；未补到前保持落位待确认。',
        'retain_decision': '待确认保留',
    },
    'INV-017': {
        'source_verification_status': '待人工补源',
        'source_url': 'https://xy.xinji.gov.cn/article-details/hbprovince_statute/188eb197-8bdc-4434-bfee-09dcc1e96c30',
        'source_url_type': '河北法规库镜像页（非省政府原始页）',
        'source_note': '已检到辛集市法规库镜像全文，暂未检到河北省人民政府原始公开页。',
        'problem_type': '来源待核',
        'priority_level': 'P1',
        'priority_rank': '6',
        'recommended_action': '继续补河北省政府原始发文页；未补到前保持落位待确认。',
        'retain_decision': '待确认保留',
    },
    'INV-018': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.nanyang.gov.cn/2024/10-15/661389.html',
        'source_url_type': '南阳市政府正文页',
        'source_note': '南阳市人民政府正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-019': {
        'source_verification_status': '已确认官方附件页',
        'source_url': 'https://sthjt.zj.gov.cn/module/download/downfile.jsp?classid=-1&filename=2503241358590824516.pdf',
        'source_url_type': '浙江省生态环境厅官方PDF附件',
        'source_note': '浙江省生态环境厅正式附件页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-020': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.suzhou.gov.cn/szsrmzf/szfgfxwjk/202505/ec3a06cf26354d7aaf7c1baa556054c7.shtml',
        'source_url_type': '苏州市政府规范性文件库正文页',
        'source_note': '苏州市人民政府规范性文件库正式公开页。',
        'recommended_action': '保留当前落位；如需精确文件形成日期，可再核对文首页。',
        'retain_decision': '保留',
    },
    'INV-021': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.gz.gov.cn/zt/js12218mmhjgzxdhcyxlt/tdgzlfzgzylc/content/post_10392923.html',
        'source_url_type': '广州市政府正文页',
        'source_note': '广州市人民政府办公厅正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-022': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.gov.cn/zhengce/zhengceku/202507/content_7030863.htm',
        'source_url_type': '中国政府网国务院部门文件页',
        'source_note': '中国政府网正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-023': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.gov.cn/zhengce/zhengceku/202511/content_7047475.htm',
        'source_url_type': '中国政府网国务院部门文件页',
        'source_note': '中国政府网正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
    'INV-024': {
        'source_verification_status': '已确认官方正文页',
        'source_url': 'https://www.beijing.gov.cn/zhengce/zhengcefagui/202602/t20260202_4484521.html',
        'source_url_type': '首都之窗政策文件页',
        'source_note': '北京市政策文件正式公开页。',
        'recommended_action': '保留当前落位。',
        'retain_decision': '保留',
    },
}


EXTRA_COLUMNS = [
    'problem_type', 'priority_level', 'priority_rank',
    'source_url', 'source_url_type', 'source_note',
    'duplicate_with_inventory_id', 'duplicate_basis',
    'recommended_action', 'retain_decision', 'slot_stability'
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def apply_manual_updates(inventory: list[dict[str, str]]) -> None:
    for row in inventory:
        for col in EXTRA_COLUMNS:
            row.setdefault(col, '')
        row.setdefault('problem_type', '')
        row.setdefault('priority_level', '')
        row.setdefault('priority_rank', '')
        row.setdefault('source_url', '')
        row.setdefault('source_url_type', '')
        row.setdefault('source_note', '')
        row.setdefault('duplicate_with_inventory_id', '')
        row.setdefault('duplicate_basis', '')
        row.setdefault('recommended_action', '')
        row.setdefault('retain_decision', '')
        row.setdefault('slot_stability', '')
        updates = MANUAL.get(row['inventory_id'], {})
        row.update(updates)

        if row['inventory_id'] == 'INV-003':
            row['notes'] = '已根据正文片段和国家发改委地方动态补齐为江苏省综合性电能替代实施方案；原始江苏省发改委发文页待补。'
        if row['inventory_id'] == 'INV-010':
            row['notes'] = '与 INV-012 属同一文件的误命名副本；文件名行业分隔错误。'
        if row['inventory_id'] == 'INV-012':
            row['notes'] = '重复组主记录，保留用于 2023-工业-国家级 槽位。'
        if row['inventory_id'] == 'INV-014':
            row['notes'] = '已补到北京市发展改革委官方PDF，文件本身可稳定保留；如需精确发布日期，可再核对配套发文页。'


def remap_inventory(inventory: list[dict[str, str]]) -> None:
    mapping = {
        'INV-003': ('已映射', '2022-全行业-省级-02', '2'),
        'INV-006': ('已映射', '2022-全行业-省级-01', '1'),
        'INV-010': ('不落位（与INV-012重复）', '', ''),
        'INV-012': ('已映射', '2023-工业-国家级-01', '1'),
    }
    for row in inventory:
        if row['inventory_id'] in mapping:
            row['mapping_candidate_status'], row['mapped_slot_id'], row['mapped_seq'] = mapping[row['inventory_id']]

    for row in inventory:
        has_problem = row['problem_type'].strip()
        source_confirmed = row['source_verification_status'] in SOURCE_CONFIRMED
        if row['mapped_slot_id'] and row['retain_decision'].startswith('保留') and source_confirmed and not has_problem:
            row['slot_stability'] = '稳定可保留'
        elif row['mapped_slot_id'] and row['retain_decision'] != '可剔除':
            row['slot_stability'] = '落位待确认'
        elif row['retain_decision'] == '可剔除':
            row['slot_stability'] = '不占位'


def rebuild_matrix(inventory: list[dict[str, str]], matrix: list[dict[str, str]]) -> None:
    by_slot = {row['mapped_slot_id']: row for row in inventory if row['mapped_slot_id']}
    for row in matrix:
        inv = by_slot.get(row['slot_id'])
        if inv:
            row['slot_status'] = '已填入旧库存（已处理）'
            row['mapped_inventory_id'] = inv['inventory_id']
            row['mapped_file_path'] = inv['file_path']
            row['mapped_policy_title'] = inv['policy_title']
            row['mapped_source_status'] = inv['source_verification_status']
            row['mapping_confidence'] = '稳定可保留' if inv['slot_stability'] == '稳定可保留' else '待确认'
            row['notes'] = inv['recommended_action']
            row['source_url'] = inv['source_url']
            row['source_url_type'] = inv['source_url_type']
            row['slot_stability'] = inv['slot_stability']
            row['recommended_action'] = inv['recommended_action']
        else:
            row['slot_status'] = '待补充'
            row['mapped_inventory_id'] = ''
            row['mapped_file_path'] = ''
            row['mapped_policy_title'] = ''
            row['mapped_source_status'] = ''
            row['mapping_confidence'] = ''
            row['notes'] = ''
            row['source_url'] = ''
            row['source_url_type'] = ''
            row['slot_stability'] = ''
            row['recommended_action'] = ''


def build_priority_list(inventory: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    selected = [r for r in inventory if r['problem_type'] or r['source_verification_status'] == '待人工补源']
    selected.sort(key=lambda r: (r['priority_rank'] or '999', r['inventory_id']))
    for row in selected:
        rows.append({
            'priority_rank': row['priority_rank'] or '',
            'priority_level': row['priority_level'] or ('P1' if row['source_verification_status'] == '待人工补源' else ''),
            'inventory_id': row['inventory_id'],
            'problem_type': row['problem_type'] or ('来源待核' if row['source_verification_status'] == '待人工补源' else ''),
            'year': row['year'],
            'field': row['field'],
            'level': row['level'],
            'policy_title': row['policy_title'],
            'mapped_slot_id': row['mapped_slot_id'],
            'source_verification_status': row['source_verification_status'],
            'duplicate_with_inventory_id': row['duplicate_with_inventory_id'],
            'duplicate_basis': row['duplicate_basis'],
            'recommended_action': row['recommended_action'],
            'source_url': row['source_url'],
        })
    return rows


def main() -> None:
    inventory = read_csv(INVENTORY_PATH)
    matrix = read_csv(MATRIX_PATH)

    apply_manual_updates(inventory)
    remap_inventory(inventory)
    rebuild_matrix(inventory, matrix)
    priority_rows = build_priority_list(inventory)

    inventory_fields = list(inventory[0].keys())
    matrix_fields = list(matrix[0].keys())
    for col in ['source_url', 'source_url_type', 'slot_stability', 'recommended_action']:
        if col not in matrix_fields:
            matrix_fields.append(col)

    write_csv(INVENTORY_PATH, inventory, inventory_fields)
    write_csv(MATRIX_PATH, matrix, matrix_fields)
    write_csv(PRIORITY_PATH, priority_rows, list(priority_rows[0].keys()))

    confirmed_sources = sum(1 for r in inventory if r['source_verification_status'] in SOURCE_CONFIRMED)
    pending_sources = sum(1 for r in inventory if r['source_verification_status'] == '待人工补源')
    removable_duplicates = sum(1 for r in inventory if r['retain_decision'] == '可剔除')
    stable_slots = sum(1 for r in matrix if r.get('slot_stability') == '稳定可保留')
    print({
        'confirmed_sources': confirmed_sources,
        'pending_sources': pending_sources,
        'removable_duplicates': removable_duplicates,
        'stable_slots': stable_slots,
        'priority_items': len(priority_rows),
    })


if __name__ == '__main__':
    main()
