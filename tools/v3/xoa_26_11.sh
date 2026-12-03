#!/bin/bash
# XÓA VĨNH VIỄN âm thanh ngoài khung 08:30–10:30 của ngày 26/11 (Mục XVII dòng 3 và 5). Không hoàn tác được.
# Chỉ xóa sau khi kiểm tra lại tệp cắt khớp SHA-256 đã ghi.
#   bash ~/TussiCount_KTX/chung_ket/tools/v3/xoa_26_11.sh
set -e
D="$HOME/TussiCount_KTX/chung_ket/du_lieu/2026-11-26"
CAT="$D/nen_0830_1030/nen_2026-11-26_0830-1030.wav"
CAN="de8adae8e00dd45945edcf43c37cc358e2923d51b8513d0ccbc656c1042c0789"

echo "Kiểm tra tệp cắt…"
CO=$(shasum -a 256 "$CAT" | cut -d' ' -f1)
if [ "$CO" != "$CAN" ]; then echo "DỪNG: tệp cắt không khớp SHA-256 đã ghi. Không xóa gì. Nhắn Claude."; exit 1; fi
echo "Tệp cắt khớp ($CO)."

XOA=(
  "$D/cuu_the/fat/GHI_0001.WAV"
  "$D/cuu_the/fat/GHI_0002.WAV"
  "$D/cuu_the/cuu_01_off32356.wav"
  "$D/cuu_the/cuu_02_off34052.wav"
  "$D/cuu_the/cuu_03_off35124.wav"
  "$D/cuu_the/cuu_04_off2166532.wav"
  "$D/cuu_the/dau_32MB.img"
  "$D/thu_chieu/GHI_0001_thu_the_1243-1648.wav"
)
echo
echo "Sẽ XÓA VĨNH VIỄN các tệp sau:"
for f in "${XOA[@]}"; do [ -e "$f" ] && ls -lh "$f" | awk '{print "  " $5 "  " $NF}'; done
echo "Giữ lại: nen_0830_1030/ (tệp cắt, loai_tru.csv, tom_tat.json, SHA256.txt), nhật ký GHI_NH~1.CSV, SHA256.txt, bao_cao.txt."
read -r -p "Gõ XOA (chữ in hoa) rồi Enter để xóa, phím khác để thôi: " OK
[ "$OK" = "XOA" ] || { echo "Đã thôi, không xóa gì."; exit 0; }
for f in "${XOA[@]}"; do [ -e "$f" ] && rm -f "$f"; done
rmdir "$D/thu_chieu" 2>/dev/null || true
{
  echo "$(date '+%Y-%m-%d %H:%M:%S') đã xóa âm thanh ngoài khung 08:30–10:30 ngày 26/11 (Mục XVII dòng 3, 5):"
  for f in "${XOA[@]}"; do echo "  ${f#$D/}"; done
} >> "$D/nhat_ky_xoa.txt"
echo "Đã xóa. Ghi lại ở $D/nhat_ky_xoa.txt"
