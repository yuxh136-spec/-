#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MANIFEST="$ROOT_DIR/download_manifest_2021_全行业.csv"
mkdir -p   "$ROOT_DIR/downloaded_policies/2021/全行业/国家级"   "$ROOT_DIR/downloaded_policies/2021/全行业/省级"   "$ROOT_DIR/downloaded_policies/2021/全行业/市级"

curl_common=(curl -L --fail --retry 2 --connect-timeout 20 --max-time 120 -A 'Mozilla/5.0')

"${curl_common[@]}"   'https://www.gov.cn/zhengce/2021-10/24/content_5644613.htm'   -o "$ROOT_DIR/downloaded_policies/2021/全行业/国家级/中共中央_国务院_关于完整准确全面贯彻新发展理念做好碳达峰碳中和工作的意见.html"

"${curl_common[@]}"   'https://app.www.gov.cn/govdata/gov/202110/26/477466/article.html'   -o "$ROOT_DIR/downloaded_policies/2021/全行业/国家级/国务院关于印发2030年前碳达峰行动方案的通知.html"

"${curl_common[@]}"   'https://fzggw.zj.gov.cn/art/2021/7/7/art_1229123366_2310220.html'   -o "$ROOT_DIR/downloaded_policies/2021/全行业/省级/浙江省节能降耗和能源资源优化配置十四五规划.html"

"${curl_common[@]}"   'https://fzggw.zj.gov.cn/art/2021/6/23/art_1229539890_4669625.html'   -o "$ROOT_DIR/downloaded_policies/2021/全行业/省级/浙江省可再生能源发展十四五规划.html"

echo "下载完成后，请人工检查页面是否含正式附件链接；如有，应再按附件原始格式（PDF/DOC/DOCX/OFD）补充下载。"
echo "当前 manifest 位于: $MANIFEST"
