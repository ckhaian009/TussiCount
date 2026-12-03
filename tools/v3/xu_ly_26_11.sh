#!/bin/bash
# Xử lý dữ liệu 26/11: lấy lại quyền thư mục, cất tệp thử chiều, cắt tiếng ồn nền 08:30–10:30.
# Không xóa tệp nào. Chạy:  bash ~/TussiCount_KTX/chung_ket/tools/v3/xu_ly_26_11.sh
set -e
G="$HOME/TussiCount_KTX/chung_ket/du_lieu"
T="$HOME/TussiCount_KTX/chung_ket/tools/v3"

echo "== Bước 1/3: lấy lại quyền thư mục 2026-11-26"
echo "   Gõ mật khẩu Mac khi được hỏi (chữ không hiện ra là bình thường), rồi Enter."
sudo chown -R "$USER":staff "$G/2026-11-26"

echo "== Bước 2/3: cất bản ghi thử thẻ chiều nay vào 2026-11-26/thu_chieu"
mkdir -p "$G/2026-11-26/thu_chieu"
if [ -f "$G/2026-11-26_chieu/GHI_0001.wav" ]; then
  mv "$G/2026-11-26_chieu/GHI_0001.wav" "$G/2026-11-26/thu_chieu/GHI_0001_thu_the_1243-1648.wav"
  rmdir "$G/2026-11-26_chieu" 2>/dev/null || true
fi
ls -l "$G/2026-11-26/thu_chieu"

echo "== Bước 3/3: cắt tiếng ồn nền (khoảng 1–2 phút)"
python3 "$T/cat_nen.py" \
  "$G/2026-11-26/cuu_the/fat/GHI_0001.WAV" \
  "$G/2026-11-26/cuu_the/fat/GHI_NH~1.CSV" \
  "$G/2026-11-26/nen_0830_1030"
echo
echo "== Nhật ký firmware buổi sáng:"
cat "$G/2026-11-26/cuu_the/fat/GHI_NH~1.CSV"
echo
echo "Gửi toàn bộ phần chữ từ dòng '== Bước 3/3' trở xuống cho Claude."
