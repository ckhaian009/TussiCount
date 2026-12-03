#!/bin/bash
# Dùng phần THẬT của thẻ giả dung lượng: tạo một phân vùng FAT32 7,5 GB ở đầu thẻ (phần đọc–ghi đúng),
# bỏ trống phần còn lại, rồi kiểm tra ghi–đọc toàn bộ phân vùng mới.
#   bash ~/TussiCount_KTX/chung_ket/tools/v3/the_cuu.sh [ổ_thẻ] [cỡ_phân_vùng] [tên]
#   Thẻ 32 GB giả (27/11):  the_cuu.sh /Volumes/TC02 7500M TC02
#   Thẻ dự phòng 256 GB:     the_cuu.sh "/Volumes/TÊN_THẺ" 16000M TC02B
# Phép thử 27/11: 32 GB khai báo, đúng đến MB 8038, sai từ đó trở đi → dung lượng thật khoảng 8 GB.
set -e
T="$HOME/TussiCount_KTX/chung_ket/tools/v3"
V="${1:-/Volumes/TC02}"
CO_PV="${2:-7500M}"
TEN="${3:-TC02}"
M="/Volumes/$TEN"
[ -d "$V" ] || { echo "Không thấy thẻ ở $V. Cắm lại thẻ rồi chạy lại."; exit 1; }
DEV=$(diskutil info "$V" | awk -F: '/Part of Whole/{gsub(/ /,"",$2); print $2}')
INFO=$(diskutil info "/dev/$DEV")
VITRI=$(echo "$INFO" | awk -F: '/Device Location/{gsub(/^ +/,"",$2); print $2}')
THAO=$(echo "$INFO" | awk -F: '/Removable Media/{gsub(/^ +/,"",$2); print $2}')
CO=$(echo "$INFO" | awk -F: '/Disk Size/{gsub(/^ +/,"",$2); print $2}')
BYTE=$(echo "$INFO" | sed -n 's/.*Disk Size.*(\([0-9]*\) Bytes).*/\1/p')
echo "Thẻ: /dev/$DEV · $CO · vị trí: $VITRI · tháo rời: $THAO"
if [ "$VITRI" != "External" ] && [ "$THAO" != "Removable" ]; then echo "DỪNG: không phải thẻ gắn ngoài."; exit 1; fi
if [ -z "$BYTE" ] || [ "$BYTE" -gt 300000000000 ]; then echo "DỪNG: dung lượng không giống thẻ microSD."; exit 1; fi

read -r -p "Chia lại /dev/$DEV: phân vùng $TEN $CO_PV, phần còn lại để trống? Mọi dữ liệu trên thẻ sẽ mất. Gõ CO: " OK
[ "$OK" = "CO" ] || { echo "Đã thôi."; exit 0; }
diskutil partitionDisk "/dev/$DEV" 2 MBR FAT32 "$TEN" "$CO_PV" "Free Space" TRONG R
sleep 3
[ -d "$M" ] || { echo "Không thấy $M sau khi chia. Nhắn Claude."; exit 1; }
diskutil list "/dev/$DEV"

MB=$(( $(df -m "$M" | awk 'NR==2{print $4}') - 64 ))
echo
echo "Kiểm tra $MB MB (khoảng $(( MB / 600 + 1 )) phút). Không gập máy, không rút thẻ."
caffeinate -i python3 "$T/kiem_the.py" ghi "$M" "$MB"
diskutil unmountDisk "/dev/$DEV" >/dev/null; sleep 3
diskutil mountDisk "/dev/$DEV" >/dev/null; sleep 3
[ -d "$M" ] || { echo "Không gắn lại được. Rút ra cắm lại rồi chạy: python3 $T/kiem_the.py doc $M $MB"; exit 1; }
caffeinate -i python3 "$T/kiem_the.py" doc "$M" "$MB" | tee /tmp/kq_the.txt
if grep -q "^ĐẠT" /tmp/kq_the.txt; then
  rm -f "$M"/KT_*.BIN
  echo; echo "PHÂN VÙNG $CO_PV ĐẠT. Eject thẻ. Sáng mai cắm vào TC-02 ghi thử 3 giờ."
else
  echo; echo "PHÂN VÙNG $CO_PV VẪN KHÔNG ĐẠT. Nhắn Claude."
fi
