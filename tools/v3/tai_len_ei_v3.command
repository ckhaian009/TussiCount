#!/bin/bash
# Tải dữ liệu v3 (Mục VI.6) lên Edge Impulse, dự án 1156522, qua Ingestion API — hỏi API key MỘT lần.
#   b1_ir_thuc   : dữ liệu mở (training) tích chập đáp ứng xung thật + ồn huấn luyện (v3-1)
#   b2_am_kho    : hội thoại A-huấn luyện + ồn huấn luyện cắt 1 s (v3-2)
#   b3_ho_A/goc  : tiếng ho A-huấn luyện, bản gốc (v3-3)
#   b3_ho_A/tron : tiếng ho A-huấn luyện, 2 bản trộn ồn (v3-3)
# Không tải nhóm B, đáp ứng xung, ồn nền dạng tệp dài, hay dữ liệu A-hiệu chỉnh.
# Key chỉ nằm trong bộ nhớ của lần chạy; không ghi ra đĩa hay nhật ký. Chạy lại an toàn (bỏ lô đã xong, chặn trùng).
# Cách chạy: nhấp đúp tệp này trong Finder.
set -u
PROJECT_ID=1156522; BATCH=100; PAR=4
cd "$(dirname "$0")/../../du_lieu/ei_v3" || exit 1
GOC=$(pwd)
KEY=$(osascript -e 'try' -e 'text returned of (display dialog "Dán API key của dự án Edge Impulse TussiCount (bắt đầu bằng ei_) rồi bấm Tải lên." default answer "" with hidden answer with title "TussiCount v3 – tải lên Edge Impulse" buttons {"Huỷ", "Tải lên"} default button "Tải lên" cancel button "Huỷ")' -e 'on error' -e 'return ""' -e 'end try' 2>/dev/null)
[ -z "$KEY" ] && { printf "Dán API key (không hiện ký tự) rồi Enter: "; read -r -s KEY; echo; }
KEY=$(printf '%s' "$KEY" | tr -d '[:space:]')
case "$KEY" in ei_*) ;; *) echo "Key không hợp lệ. Dừng."; exit 1 ;; esac
export EI_KEY="$KEY"; unset KEY
api() { printf 'header = "x-api-key: %s"\n' "$EI_KEY" | curl -sS -K - --max-time 60 "$@"; }
R=$(api "https://studio.edgeimpulse.com/v1/api/projects")
printf '%s' "$R" | grep -Eq "\"id\": ?$PROJECT_ID[,}]" || { echo "Key không truy cập được dự án $PROJECT_ID."; printf '%s\n' "$R" | head -c 300; exit 1; }
dem() { api "https://studio.edgeimpulse.com/v1/api/$PROJECT_ID/raw-data/count?category=$1" | grep -Eo '"count": ?[0-9]+' | grep -Eo '[0-9]+'; }
export LOG="$GOC/nhat_ky_tai_len.txt"
ghi() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" | tee -a "$LOG"; }; export -f ghi
TRUOC=$(dem training); ghi "BAT DAU. training truoc khi tai: $TRUOC"
tai_lo() {
  local lo="$1" ten lb f code n tep loi trung thu D
  ten=$(basename "$lo"); D=$(cat "$lo.dir"); lb=${ten%%__*}
  [ -f "$STATE/xong/$ten" ] && return 0
  local args=(); while IFS= read -r f; do args+=(-F "data=@$D/training/$lb/$f;type=audio/wav"); done < "$lo"
  n=$(( ${#args[@]} / 2 ))
  for thu in 1 2 3 4 5; do
    code=$(printf 'header = "x-api-key: %s"\nheader = "x-label: %s"\nheader = "x-disallow-duplicates: 1"\n' "$EI_KEY" "$lb" \
      | curl -sS -K - --max-time 300 -o "$STATE/phan_hoi/$ten.json" -w '%{http_code}' "${args[@]}" "https://ingestion.edgeimpulse.com/api/training/files" 2>>"$LOG")
    loi=$(grep -o '"error"' "$STATE/phan_hoi/$ten.json" 2>/dev/null | wc -l | tr -d ' ')
    trung=$(grep -oi 'already exists' "$STATE/phan_hoi/$ten.json" 2>/dev/null | wc -l | tr -d ' ')
    if [ "$code" = "200" ] && [ $(( loi - trung )) -le 0 ]; then echo "$n $trung" > "$STATE/xong/$ten"; ghi "OK $ten ($n tep, $trung trung) [$(ls "$STATE/xong" | wc -l | tr -d ' ')/$TONG]"; return 0; fi
    ghi "LOI $ten HTTP $code (lan $thu)"; sleep $(( thu * 10 ))
  done; return 1
}
export -f tai_lo
export STATE="$GOC/.tai_len"; mkdir -p "$STATE/lo" "$STATE/xong" "$STATE/phan_hoi"
if [ ! -f "$STATE/lo/.da_tao" ]; then
  i=0
  for D in b1_ir_thuc b2_am_kho b3_ho_A/goc b3_ho_A/tron; do for lb in cough noise; do
    [ -d "$D/training/$lb" ] || continue
    ls "$D/training/$lb" | grep '\.wav$' | LC_ALL=C sort | split -a 3 -l "$BATCH" - "$STATE/lo/${lb}__$(echo $D | tr / -)__"
    for l in "$STATE/lo/${lb}__$(echo $D | tr / -)__"*; do [[ $l == *.dir ]] || echo "$GOC/$D" > "$l.dir"; done
  done; done
  touch "$STATE/lo/.da_tao"
fi
export TONG=$(ls "$STATE/lo" | grep -v '\.dir$' | grep -c '__')
ghi "So lo: $TONG"
ls "$STATE/lo"/*__* | grep -v '\.dir$' | xargs -P "$PAR" -n 1 bash -c 'tai_lo "$1"' _
XONG=$(ls "$STATE/xong" | wc -l | tr -d ' '); MAY=$(find b1_ir_thuc b2_am_kho b3_ho_A -name '*.wav' | wc -l | tr -d ' ')
sleep 5; SAU=$(dem training)
ghi "KET THUC. Lo xong $XONG/$TONG. training: truoc $TRUOC, sau $SAU, tang $((SAU-TRUOC)); tep tren may $MAY."
unset EI_KEY
echo; [ "$XONG" = "$TONG" ] && echo "XONG. Có thể đóng cửa sổ này." || echo "CHƯA XONG: nhấp đúp lại để tải tiếp."
