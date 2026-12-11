#!/usr/bin/env python3
"""
build_plugin.py — claude.ai 채팅에서 저장소로 바로 설치하는 플러그인 묶음판을 만든다.

    python3 scripts/build_plugin.py            plugin/ 을 새로 만든다
    python3 scripts/build_plugin.py --check    새로 만든 것과 저장소의 plugin/ 이 같은지만 본다(다르면 종료 코드 1)

맥에서 쓰는 설치(npx skills, ~/.claude/skills 의 clarity 와 clarity-ko)는 그대로 둔다.
claude.ai 에는 원본 clarity 가 따로 깔려 있지 않으므로, 원본의 필요한 파일(MIT)을 skills/clarity-ko/original/ 에 함께 넣고
SKILL.md 의 이 맥 경로를 스킬 폴더 안 상대 경로로 바꾼다. 원본 SKILL.md 는 CLARITY.md 로 이름을 바꿔 넣는다:
SKILL.md 라는 이름이 둘이면 스킬 찾는 도구가 원본을 따로 된 스킬로 읽을 수 있어서다.
"""

import filecmp
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parent.parent
CLARITY = next((p for p in (REPO.parent / "clarity", Path.home() / ".claude" / "skills" / "clarity") if (p / "SKILL.md").is_file()),
               Path.home() / ".claude" / "skills" / "clarity")

ORIGINAL = {"SKILL.md": "CLARITY.md", "LICENSE": "LICENSE", "references/interview.md": "references/interview.md",
            "references/edit.md": "references/edit.md", "references/review.md": "references/review.md",
            "references/longform.md": "references/longform.md", "references/medium.md": "references/medium.md",
            "scripts/strip_markdown.py": "scripts/strip_markdown.py"}
KOREAN = ["LICENSE", "references/interview-ko.md", "references/patterns-ko.md", "scripts/prose_stats_ko.py"]

# (바꿀 글, 바뀔 글): 하나라도 없으면 멈춘다(SKILL.md 가 바뀌어 이 표를 손볼 때라는 뜻)
SWAPS = [
    ("영어 원본 clarity(`npx skills add addyosmani/clarity -g`)가 `~/.claude/skills/clarity` 에 깔려 있어야 한다. 이 한국어판은 원본을 고치지 않고 읽기만 한다.",
     "영어 원본 clarity(addyosmani/clarity, MIT)의 필요한 파일을 이 스킬 폴더의 `original/` 에 함께 넣었다(원본 SKILL.md 는 `original/CLARITY.md`). 따로 설치할 것은 없다. 이 한국어판은 원본을 고치지 않고 읽기만 한다."),
    ("1. `python3 ~/.claude/skills/clarity-ko/scripts/check.py --quiet` 를 돌린다. 「실패」가 나오면 사용자에게 한 줄로 알리고 일은 계속한다. 대개 영어 원본이 갱신됐는데 한국어판이 아직 맞추지 않은 경우다.\n2. `~/.claude/skills/clarity/SKILL.md` 를 끝까지 읽고 그 절차를 따른다: 모드 고르기, 안전장치, 글의 일 정하기, 모드별 차례, 마지막 점검. 원본이 읽으라는 파일은 `~/.claude/skills/clarity/` 기준 경로다.\n3. ",
     "1. 이 스킬 폴더의 `original/CLARITY.md` 를 끝까지 읽고 그 절차를 따른다: 모드 고르기, 안전장치, 글의 일 정하기, 모드별 차례, 마지막 점검. 원본이 읽으라는 `references/…` 와 `scripts/…` 는 `original/references/…`, `original/scripts/…` 에 있다.\n2. "),
    ("오른쪽 칸의 파일은 이 스킬 폴더 `~/.claude/skills/clarity-ko/` 기준 경로다.",
     "왼쪽 칸은 `original/` 안, 오른쪽 칸은 이 스킬 폴더 바로 아래 경로다."),
    ("python3 ~/.claude/skills/clarity/scripts/strip_markdown.py draft.md > <임시 폴더>/clarity-draft.txt\npython3 ~/.claude/skills/clarity-ko/scripts/prose_stats_ko.py <임시 폴더>/clarity-draft.txt",
     "python3 <이 스킬 폴더>/original/scripts/strip_markdown.py draft.md > <임시 폴더>/clarity-draft.txt\npython3 <이 스킬 폴더>/scripts/prose_stats_ko.py <임시 폴더>/clarity-draft.txt"),
]
CUT_FROM = "\n## 영어 원본이 갱신되면\n"

PLUGIN_JSON = {
    "name": "clarity-ko",
    "description": "한국어 글을 같이 쓰고(인터뷰), 다듬고, 평가하고, 글버릇 통계를 내는 clarity 한국어판. 영어 원본 addyosmani/clarity 를 함께 담았다.",
    "author": {"name": "daniel8824-del", "url": "https://github.com/daniel8824-del/clarity-ko"},
    "homepage": "https://github.com/daniel8824-del/clarity-ko",
    "license": "MIT",
}


def build(out: Path):
    skill = out / "skills" / "clarity-ko"
    for src, dst in ORIGINAL.items():
        (skill / "original" / dst).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CLARITY / src, skill / "original" / dst)
    for rel in KOREAN:
        (skill / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, skill / rel)
    text = (REPO / "SKILL.md").read_text(encoding="utf-8")
    for old, new in SWAPS:
        if text.count(old) != 1:
            raise SystemExit(f"SKILL.md 에서 바꿀 글을 못 찾음(build_plugin.py SWAPS 를 손볼 것): {old[:40]}…")
        text = text.replace(old, new)
    if CUT_FROM not in text:
        raise SystemExit("「영어 원본이 갱신되면」 절을 못 찾음")
    text = text.split(CUT_FROM)[0].rstrip() + "\n"
    left = [l for l in text.splitlines() if "~/.claude" in l or "check.py" in l or "original/SKILL.md" in l]
    if left:
        raise SystemExit("맥 경로가 남음:\n" + "\n".join(left))
    (skill / "SKILL.md").write_text(text, encoding="utf-8")
    (out / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (out / ".claude-plugin" / "plugin.json").write_text(json.dumps(PLUGIN_JSON, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def same_tree(a: Path, b: Path) -> list:
    diff = []
    files = lambda root: {p.relative_to(root) for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    fa, fb = files(a), files(b)
    diff += [f"없음: {p}" for p in sorted(fa - fb)] + [f"남는 파일: {p}" for p in sorted(fb - fa)]
    diff += [f"다름: {p}" for p in sorted(fa & fb) if not filecmp.cmp(a / p, b / p, shallow=False)]
    return diff


def main():
    target = REPO / "plugin"
    if "--check" in sys.argv[1:]:
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp))
            diff = same_tree(Path(tmp), target) if target.is_dir() else ["plugin/ 이 없음"]
        print("\n".join(diff) if diff else "plugin/ 이 최신")
        sys.exit(1 if diff else 0)
    if target.exists():
        shutil.rmtree(target)
    build(target)
    print(f"만듦: {target}")


if __name__ == "__main__":
    main()
