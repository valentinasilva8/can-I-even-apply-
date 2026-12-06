#!/usr/bin/env bash
# Downloads the FY2026 LCA disclosure files (Q1 to Q4) from the DOL OFLC performance page.
# dol.gov sits behind Akamai, which returns 403 unless the request carries full browser headers.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p raw
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
for q in 1 2 3 4; do
  url="https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q${q}.xlsx"
  curl -sSL --compressed -A "$UA" \
    -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8" \
    -H "Accept-Language: en-US,en;q=0.9" -H "Accept-Encoding: gzip, deflate, br" \
    -H "Sec-Fetch-Mode: navigate" -H "Sec-Fetch-Site: none" -H "Sec-Fetch-User: ?1" \
    -H "Sec-Fetch-Dest: document" -H "Upgrade-Insecure-Requests: 1" \
    -H 'sec-ch-ua: "Chromium";v="131", "Not_A Brand";v="24"' -H "sec-ch-ua-mobile: ?0" \
    -H 'sec-ch-ua-platform: "Windows"' \
    -o "raw/LCA_FY2026_Q${q}.xlsx" \
    -w "Q${q} HTTP %{http_code} %{size_download} bytes %{time_total}s\n" "$url"
done
file raw/*.xlsx
