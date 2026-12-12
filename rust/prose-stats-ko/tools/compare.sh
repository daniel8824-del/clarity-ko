#!/usr/bin/env bash
# Parity check: prose_stats_ko.py vs the Rust CLI vs the wasm build (through node), on
# tests/*.txt (7), tests/human/*.txt (3) and the [Claude 초고] draft from the skill-run log.
# Per text: CLI JSON, CLI report, wasm JSON, wasm report. JSON is compared key-sorted;
# reports byte for byte. Exit 0 only when every comparison matches.
set -euo pipefail

crate=$(cd "$(dirname "$0")/.." && pwd)
py_script=${PROSE_STATS_PY:-$HOME/.claude/skills/clarity-ko/scripts/prose_stats_ko.py}
tests=${CLARITY_KO_TESTS:-$HOME/clarity-ko/tests}
run_log=${SKILL_RUN_LOG:-$HOME/clarity-writer/skill-run/2026-12-10-example.md}
out=$crate/target/compare
rm -rf "$out" && mkdir -p "$out/in"
export PYTHONUTF8=1

python3 "$crate/tools/export_lists.py" "$py_script"
cargo build --quiet --release --manifest-path "$crate/Cargo.toml"
# The wasm32 standard library is installed for the rustup toolchain, not Homebrew's rustc.
wasm_tc=$(dirname "$(rustup which cargo)")
PATH=$wasm_tc:$PATH cargo build --quiet --release --lib --target wasm32-unknown-unknown \
  --manifest-path "$crate/Cargo.toml"
bin=$crate/target/release/prose-stats-ko
wasm=$crate/target/wasm32-unknown-unknown/release/prose_stats_ko.wasm
cp "$wasm" "$crate/web/prose_stats_ko.wasm"
echo "wasm: $(wc -c < "$wasm" | tr -d ' ') bytes"

# The draft: the quote block right after the "[Claude 초고]" line, with "> " removed.
draft=$out/in/claude-draft.txt
awk '/^\[Claude 초고\]$/ {on=1; next} on && /^>/ {sub(/^> ?/, ""); print; next} on {exit}' \
  "$run_log" > "$draft"
[ -s "$draft" ] || { echo "no [Claude 초고] block in $run_log"; exit 2; }

same_json() {
  python3 - "$1" "$2" <<'PY'
import json, sys
a, b = (json.dumps(json.load(open(p, encoding="utf-8")), sort_keys=True, ensure_ascii=False)
        for p in sys.argv[1:])
sys.exit(0 if a == b else 1)
PY
}
fail=0
check() { # check <name> <command...>: sets $<name> to same/DIFF
  local name=$1; shift
  if "$@"; then printf -v "$name" same; else printf -v "$name" DIFF; fail=1; fi
}

n=0
printf '%-16s %6s  %-9s %-11s %-9s %-11s %s\n' text eojeol cli-json cli-report wasm-json wasm-report json-bytes
for f in "$tests"/*.txt "$tests"/human/*.txt "$draft"; do
  n=$((n + 1))
  d=$out/$n && mkdir -p "$d"
  python3 "$py_script" "$f" --json > "$d/py.json"
  python3 "$py_script" "$f" > "$d/py.txt"
  "$bin" "$f" --json > "$d/rs.json"
  "$bin" "$f" > "$d/rs.txt"
  node "$crate/tools/wasm_run.mjs" "$wasm" "$f" "$d/wasm.json" "$d/wasm.txt"
  check cj same_json "$d/py.json" "$d/rs.json"
  check cr cmp -s "$d/py.txt" "$d/rs.txt"
  check wj same_json "$d/py.json" "$d/wasm.json"
  check wr cmp -s "$d/py.txt" "$d/wasm.txt"
  bytes=differ
  cmp -s "$d/py.json" "$d/rs.json" && cmp -s "$d/py.json" "$d/wasm.json" && bytes=identical
  eojeol=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["size"]["eojeols"])' "$d/py.json")
  printf '%-16s %6s  %-9s %-11s %-9s %-11s %s\n' "$(basename "$f" .txt)" "$eojeol" "$cj" "$cr" "$wj" "$wr" "$bytes"
done
echo "texts: $n, outputs in $out"
if [ "$fail" -ne 0 ]; then echo "RESULT: DIFF"; exit 1; fi
echo "RESULT: all same"
