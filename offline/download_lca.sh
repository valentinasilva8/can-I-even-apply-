#!/usr/bin/env bash
# Offline only. Downloads LCA disclosure files (all 4 quarters) for the fiscal years given as arguments.
# Usage: offline/download_lca.sh 2023 2024 2025 2026
# dol.gov sits behind Akamai, which returns 403 unless the request carries full browser headers.
# Files are not cumulative: each quarterly file holds only that quarter's decisions.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p raw
YEARS=("$@")
[ ${#YEARS[@]} -eq 0 ] && YEARS=(2023 2024 2025 2026)
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

url_for() {
  local fy=$1 q=$2
  # The live performance page links FY2026 under /media/ and older years under /sites/dolgov/files/ETA/oflc/pdfs/.
  if [ "$fy" -ge 2026 ]; then
    echo "https://www.dol.gov/media/LCA_Disclosure_Data_FY${fy}_Q${q}.xlsx"
  else
    echo "https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/LCA_Disclosure_Data_FY${fy}_Q${q}.xlsx"
  fi
}

fetch() {
  curl -sSL --compressed -A "$UA" \
    -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8" \
    -H "Accept-Language: en-US,en;q=0.9" -H "Accept-Encoding: gzip, deflate, br" \
    -H "Sec-Fetch-Mode: navigate" -H "Sec-Fetch-Site: none" -H "Sec-Fetch-User: ?1" \
    -H "Sec-Fetch-Dest: document" -H "Upgrade-Insecure-Requests: 1" \
    -H 'sec-ch-ua: "Chromium";v="131", "Not_A Brand";v="24"' -H "sec-ch-ua-mobile: ?0" \
    -H 'sec-ch-ua-platform: "Windows"' \
    -o "$2" -w "$(basename "$2") HTTP %{http_code} %{size_download} bytes %{time_total}s\n" "$1"
}

for fy in "${YEARS[@]}"; do
  for q in 1 2 3 4; do
    out="raw/LCA_FY${fy}_Q${q}.xlsx"
    [ -s "$out" ] && { echo "$out exists, skipping"; continue; }
    fetch "$(url_for "$fy" "$q")" "$out"
  done
  if [ "$fy" -lt 2026 ]; then
    fetch "https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/LCA_Record_Layout_FY${fy}_Q4.pdf" "raw/LCA_Record_Layout_FY${fy}_Q4.pdf"
  else
    fetch "https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/FY26Q4/LCA_Record_Layout_FY${fy}_Q4.pdf" "raw/LCA_Record_Layout_FY${fy}_Q4.pdf"
  fi
done
file raw/*.xlsx
