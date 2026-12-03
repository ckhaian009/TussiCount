#!/bin/bash
# Chuẩn bị và kiểm tra TOÀN BỘ thẻ nhớ mới cho TC-02 (thẻ giả dung lượng hay thẻ lỗi đều lộ ra ở bước này).
#   bash ~/TussiCount_KTX/chung_ket/tools/v3/the_moi.sh
# 1) Tìm thẻ đang cắm (tên "NO NAME"), kiểm tra đúng là thẻ ngoài, hỏi trước khi format.
# 2) Format FAT32 (MBR), tên TC02.
# 3) Ghi đầy thẻ bằng mẫu đã biết, tháo ra gắn lại để Mac đọc thật từ thẻ, đọc lại so từng byte.
set -e
T="$HOME/TussiCount_KTX/chung_ket/tools/v3"
V="${1:-/Volumes/NO NAME}"

[ -d "$V" ] || { echo "Không thấy thẻ ở $V. Cắm lại thẻ rồi chạy lại."; exit 1; }
DEV=$(diskutil info "$V" | awk -F: '/Part of Whole/{gsub(/ /,"",$2); print $2}')
[ -n "$DEV" ] || { echo "Không xác định được ổ của thẻ. Nhắn Claude."; exit 1; }
INFO=$(diskutil info "/dev/$DEV")
VITRI=$(echo "$INFO" | awk -F: '/Device Location/{gsub(/^ +/,"",$2); print $2}')
THAO=$(echo "$INFO" | awk -F: '/Removable Media/{gsub(/^ +/,"",$2); print $2}')
CO=$(echo "$INFO" | awk -F: '/Disk Size/{gsub(/^ +/,"",$2); print $2}')
BYTE=$(echo "$INFO" | sed -n 's/.*Disk Size.*(\([0-9]*\) Bytes).*/\1/p')

echo "Thẻ: /dev/$DEV · $CO · vị trí: $VITRI · tháo rời: $THAO"
if [ "$VITRI" != "External" ] && [ "$THAO" != "Removable" ]; then
  echo "DỪNG: /dev/$DEV không phải thẻ gắn ngoài. Không format. Nhắn Claude."; exit 1; fi
if [ -z "$BYTE" ] || [ "$BYTE" -gt 300000000000 ]; then
  echo "DỪNG: dung lượng không giống thẻ microSD. Không format. Nhắn Claude."; exit 1; fi

read -r -p "Format /dev/$DEV ($CO)? Mọi dữ liệu trên thẻ này sẽ mất. Gõ CO rồi Enter: " OK
[ "$OK" = "CO" ] || { echo "Đã thôi."; exit 0; }

diskutil eraseDisk FAT32 TC02 MBRFormat "/dev/$DEV"
sleep 2
[ -d /Volumes/TC02 ] || { echo "Format xong nhưng không thấy /Volumes/TC02. Nhắn Claude."; exit 1; }
MB=$(( $(df -m /Volumes/TC02 | awk 'NR==2{print $4}') - 64 ))
echo
echo "Ghi đầy $MB MB rồi đọc lại. Thẻ ghi khoảng 10–40 MB/s, nên mất khoảng $(( MB / 900 + 1 ))–$(( MB / 300 + 1 )) phút."
echo "Để máy chạy, không rút thẻ, không cho Mac ngủ (gập máy là dừng)."
caffeinate -i python3 "$T/kiem_the.py" ghi /Volumes/TC02 "$MB"

echo "Tháo thẻ ra rồi gắn lại (bỏ bộ nhớ đệm của Mac)…"
diskutil unmountDisk "/dev/$DEV" >/dev/null
sleep 3
diskutil mountDisk "/dev/$DEV" >/dev/null
sleep 3
[ -d /Volumes/TC02 ] || { echo "Không gắn lại được thẻ. Rút ra cắm lại, rồi chạy: python3 $T/kiem_the.py doc /Volumes/TC02 $MB"; exit 1; }
caffeinate -i python3 "$T/kiem_the.py" doc /Volumes/TC02 "$MB" | tee /tmp/kq_the.txt

if grep -q "^ĐẠT" /tmp/kq_the.txt; then
  rm -f /Volumes/TC02/KT_*.BIN /Volumes/TC02/KIEM_TRA.BIN
  echo
  echo "THẺ MỚI ĐẠT: $MB MB đúng từng byte, đã xóa tệp thử. Eject thẻ, cắm vào TC-02 để ghi thử 3 giờ."
else
  echo
  echo "THẺ MỚI KHÔNG ĐẠT. Không dùng thẻ này. Nhắn Claude ngay."
fi
