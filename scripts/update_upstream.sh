#!/bin/zsh
# 영어 원본 clarity 와 한국어판 clarity-ko 를 저장소에서 갱신하고, 한국어판이 따라가야 할 것이 생겼는지 본다.
# 예약 작업(README 「자동 갱신」)으로 매일 부르거나 손으로 돌린다.
# 갱신 도구가 스킬 폴더를 통째로 새로 쓰므로 기록은 스킬 폴더 밖(STATE)에 둔다.
set -u
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
export PYTHONDONTWRITEBYTECODE=1    # 파이썬 캐시를 어느 폴더에도 쓰지 않는다
SKILL="$HOME/.claude/skills/clarity-ko"
STATE="${CLARITY_KO_STATE:-$HOME/.local/state/clarity-ko}"
LOG="$STATE/update.log"
FLAG="$STATE/upstream-changed.txt"
LOCK="$HOME/.agents/.skill-lock.json"
mkdir -p "$STATE"

commit() {
  python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["skills"][sys.argv[2]]["commit"][:7])' "$LOCK" "$1" 2>/dev/null
}

{
  echo "=== $(date '+%Y-%m-%d %H:%M:%S')"
  before="clarity $(commit clarity), clarity-ko $(commit clarity-ko)"
  cd "$HOME"
  npx --yes skills update clarity clarity-ko -g -y < /dev/null
  echo "갱신 끝 코드 $?, 판 $before → clarity $(commit clarity), clarity-ko $(commit clarity-ko)"
} >> "$LOG" 2>&1

out=$(python3 "$SKILL/scripts/check.py" --quiet 2>&1)
rc=$?
echo "$out" >> "$LOG"

if [ $rc -ne 0 ]; then
  { echo "$(date '+%Y-%m-%d %H:%M')  영어 원본이 바뀌어 한국어판을 맞춰야 합니다."; echo "$out"; } > "$FLAG"
  osascript -e 'display notification "영어 원본이 바뀌었습니다. 한국어판을 맞춰 주세요." with title "clarity-ko"' >/dev/null 2>&1
else
  rm -f "$FLAG"
fi
exit 0
