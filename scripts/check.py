#!/usr/bin/env python3
"""
check.py — clarity-ko 가 제대로 서 있는지 본다. 실패가 하나라도 있으면 종료 코드 1.

    python3 check.py                      점검만
    python3 check.py --quiet              실패 줄과 마지막 줄만 찍는다(스킬을 쓸 때 · 갱신 대본이 부름)
    python3 check.py --accept-upstream    영어 원본이 바뀐 것을 확인하고 한국어 짝을 손본 뒤, 적어 둔 모습을 새로 쓴다

영어 원본 clarity 는 고치지 않는다. 읽고 견주기만 한다.
"""

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True     # 영어 원본 폴더에 캐시(__pycache__)를 쓰지 않는다

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
# 영어 원본 clarity 자리: 이 스킬과 나란히 깔렸으면 그곳, 아니면 Claude Code 전역 자리
CLARITY = next(
    (p for p in (SKILL.parent / "clarity", Path.home() / ".claude" / "skills" / "clarity") if (p / "SKILL.md").is_file()),
    Path.home() / ".claude" / "skills" / "clarity",
)

sys.path.insert(0, str(HERE))
import prose_stats_ko  # noqa: E402

QUIET = "--quiet" in sys.argv[1:]

REQUIRED = [
    SKILL / "SKILL.md",
    SKILL / "references" / "interview-ko.md",
    SKILL / "references" / "patterns-ko.md",
    SKILL / "scripts" / "prose_stats_ko.py",
    SKILL / "tests" / "habits.txt",
    SKILL / "tests" / "plain.txt",
    SKILL / "tests" / "contrast.txt",
    SKILL / "tests" / "column.txt",
    SKILL / "tests" / "port.txt",
    SKILL / "tests" / "upstream-lists.json",
    SKILL / "tests" / "human" / "광합성.txt",
    SKILL / "tests" / "human" / "한글.txt",
    SKILL / "tests" / "human" / "인쇄.txt",
    SKILL / "tests" / "register.txt",
    SKILL / "tests" / "endings.txt",
    CLARITY / "SKILL.md",
    CLARITY / "references" / "interview.md",
    CLARITY / "references" / "edit.md",
    CLARITY / "references" / "review.md",
    CLARITY / "references" / "longform.md",
    CLARITY / "references" / "medium.md",
    CLARITY / "scripts" / "strip_markdown.py",
    CLARITY / "scripts" / "prose_stats.py",
]

# (표본, 묶음, 항목, 견줌, 값)
EXPECT = [
    ("habits.txt", "size", "eojeols", ">=", 50),
    ("habits.txt", "high_signal_clusters", "contrastive_pivots", "==", 2),
    ("habits.txt", "high_signal_clusters", "fragment_runs", "==", 1),
    ("habits.txt", "look_here", "vague_attribution", "==", 2),
    ("habits.txt", "look_here", "importance_claims", "==", 2),
    ("habits.txt", "look_here", "stock_closers", ">=", 2),
    ("habits.txt", "look_here", "model_lexis", ">=", 1),
    ("habits.txt", "look_here", "long_contrasts", "==", 0),
    ("port.txt", "high_signal_clusters", "participial_openers", "==", 1),
    ("port.txt", "look_here", "copula_displacement", "==", 1),
    ("port.txt", "look_here", "multi_dash_sentences", "==", 1),
    ("port.txt", "look_here", "model_lexis", "==", 2),
    ("port.txt", "look_here", "stock_closers", "==", 1),
    ("port.txt", "high_signal_clusters", "contrastive_pivots", "==", 1),
    ("human/광합성.txt", "look_here", "importance_claims", "==", 0),
    ("human/광합성.txt", "look_here", "stock_openers", "==", 0),
    ("human/광합성.txt", "look_here", "stock_closers", "==", 0),
    ("human/광합성.txt", "high_signal_clusters", "fragment_runs", "==", 0),
    ("human/한글.txt", "look_here", "importance_claims", "==", 0),
    ("human/한글.txt", "look_here", "stock_openers", "==", 0),
    ("human/한글.txt", "look_here", "stock_closers", "==", 0),
    ("human/한글.txt", "high_signal_clusters", "contrastive_pivots", "==", 0),
    ("human/인쇄.txt", "look_here", "importance_claims", "==", 0),
    ("human/인쇄.txt", "look_here", "stock_openers", "==", 0),
    ("human/인쇄.txt", "look_here", "stock_closers", "==", 0),
    ("human/인쇄.txt", "high_signal_clusters", "contrastive_pivots", "==", 0),
    ("register.txt", "look_here", "importance_claims", "==", 1),
    ("register.txt", "look_here", "stock_openers", "==", 3),
    ("register.txt", "look_here", "stock_closers", "==", 1),
    ("register.txt", "look_here", "signpost_openers", "==", 2),
    ("register.txt", "high_signal_clusters", "fragment_runs", "==", 0),
    ("register.txt", "high_signal_clusters", "contrastive_pivots", "==", 0),
    ("column.txt", "look_here", "importance_claims", "==", 1),
    ("column.txt", "look_here", "stock_openers", "==", 2),
    ("column.txt", "look_here", "stock_closers", "==", 1),
    ("column.txt", "high_signal_clusters", "contrastive_pivots", "==", 1),
    ("contrast.txt", "high_signal_clusters", "contrastive_pivots", "==", 1),
    ("contrast.txt", "look_here", "long_contrasts", "==", 4),
    ("contrast.txt", "look_here", "vague_attribution", "==", 0),
    ("endings.txt", "high_signal_clusters", "same_ending_runs", "==", 1),
    ("endings.txt", "high_signal_clusters", "hedge_booster_same_sentence", "==", 1),
    ("endings.txt", "look_here", "signpost_openers", "==", 3),
    ("endings.txt", "look_here", "translationese", "==", 2),
    ("plain.txt", "size", "eojeols", ">=", 70),
    ("plain.txt", "high_signal_clusters", "contrastive_pivots", "==", 0),
    ("plain.txt", "high_signal_clusters", "fragment_runs", "==", 0),
    ("plain.txt", "high_signal_clusters", "same_ending_runs", "==", 0),
    ("plain.txt", "look_here", "vague_attribution", "==", 0),
    ("plain.txt", "look_here", "importance_claims", "==", 0),
    ("plain.txt", "look_here", "stock_closers", "==", 0),
    ("plain.txt", "look_here", "chatbot_residue", "==", 0),
]

failures = []


def note(ok, text):
    if not (ok and QUIET):
        print(("  ok   " if ok else "  FAIL ") + text)
    if not ok:
        failures.append(text)


def check_frontmatter():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    note(bool(m), "SKILL.md 에 frontmatter 가 있다")
    if not m:
        return
    front = m.group(1)
    note(bool(re.search(r"^name: clarity-ko$", front, re.M)), "name 이 clarity-ko 다")
    note(bool(re.search(r"^description: \S", front, re.M)), "description 이 있다")


def check_files():
    for path in REQUIRED:
        # npx skills 는 clarity-ko 를 ~/.agents/skills 로 가는 링크로 깔기도 해서 두 스킬의 부모 폴더가 다를 수 있다.
        base = next((d for d in (SKILL.parent, CLARITY.parent) if path.is_relative_to(d)), None)
        note(path.is_file(), f"파일이 있다: {path.relative_to(base) if base else path}")


def check_linked_paths():
    """SKILL.md 와 references 가 백틱으로 가리킨 자기 폴더 안 경로가 실제로 있는지."""
    for doc in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]:
        for rel in re.findall(r"`((?:\.\./)*(?:references|scripts)/[\w./-]+)`", doc.read_text(encoding="utf-8")):
            own = (doc.parent / rel) if rel.startswith("..") else (SKILL / rel)
            upstream = CLARITY / rel
            note(own.is_file() or upstream.is_file(), f"{doc.name} 이 가리킨 {rel} 이 있다")


def size_of(value):
    return value if isinstance(value, (int, float)) else len(value)


def check_lint():
    cache = {}
    for sample, group, key, op, want in EXPECT:
        if sample not in cache:
            text = (SKILL / "tests" / sample).read_text(encoding="utf-8")
            cache[sample] = prose_stats_ko.analyze(text)
        got = size_of(cache[sample][group][key])
        ok = got == want if op == "==" else got >= want
        note(ok, f"{sample} {key} {op} {want} (나온 값 {got})")


# 한국어판이 따라 옮긴 영어 문서. 내용이 바뀌면 한국어판을 맞춰 봐야 한다.
UPSTREAM_DOCS = ["SKILL.md", "references/interview.md", "references/edit.md", "references/review.md"]
KOREAN_OF = {
    "SKILL.md": "SKILL.md(모드와 읽을 문서의 대응 표)",
    "references/interview.md": "references/interview-ko.md",
    "references/edit.md": "references/patterns-ko.md",
    "references/review.md": "references/patterns-ko.md 「평가 양식」",
}

UPSTREAM_LISTS = [
    "HEDGES", "HEDGE_PHRASES", "BOOSTERS", "SIGNPOSTS", "CLOSERS", "OPENER_PHRASES", "LEXIS",
    "CONTRASTIVE", "COPULA", "FALSE_AGENCY", "PARTICIPIAL_HEADS", "TRIAD", "CHATBOT",
]


def upstream_now():
    spec = importlib.util.spec_from_file_location("clarity_prose_stats", CLARITY / "scripts" / "prose_stats.py")
    up = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(up)

    def items(value):
        if hasattr(value, "pattern"):
            return [value.pattern]
        return sorted(x.pattern if hasattr(x, "pattern") else x for x in value)

    docs = {rel: hashlib.sha256((CLARITY / rel).read_bytes()).hexdigest()[:16] for rel in UPSTREAM_DOCS}

    extra = sorted(n for n in dir(up) if n.isupper() and isinstance(getattr(up, n), (list, set))
                   and n not in UPSTREAM_LISTS and n not in prose_stats_ko.ENGLISH_ONLY)
    return {
        "lists": {n: items(getattr(up, n)) for n in UPSTREAM_LISTS if hasattr(up, n)},
        "keys": {g: sorted(v) for g, v in up.analyze("x. y.").items()},
        "docs": docs,
    }, extra


def check_port(accept):
    """영어 원본을 옮긴 것이 맞는지: 목록마다 한국어 짝이 있는가, 출력 항목이 다 있는가, 원본이 바뀌었는가."""
    now, extra = upstream_now()
    for name in UPSTREAM_LISTS:
        targets = prose_stats_ko.PORT.get(name, [])
        filled = bool(targets) and all(getattr(prose_stats_ko, t, None) for t in targets)
        note(filled, f"영어 {name} 의 한국어 짝이 있고 비어 있지 않다: {', '.join(targets) or '없음'}")
    note(not extra, "영어 원본에 옮김 표에 없는 새 목록이 없다" + (f"(새 목록: {', '.join(extra)})" if extra else ""))
    ko = prose_stats_ko.analyze("가. 나.")
    for group, keys in now["keys"].items():
        for key in keys:
            name = prose_stats_ko.KEY_RENAMES.get(key, key)
            note(name in ko.get(group, {}), f"영어 출력 항목 {group}.{key} 이 한국어 출력에 있다({name})")
    snap_path = SKILL / "tests" / "upstream-lists.json"
    if accept:
        snap_path.write_text(json.dumps(now, ensure_ascii=False, indent=1), encoding="utf-8")
        note(True, "영어 원본의 지금 모습을 새로 적었다")
        return
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    changed = []
    for name in UPSTREAM_LISTS:
        old, new = set(snap["lists"].get(name, [])), set(now["lists"].get(name, []))
        if old != new:
            changed.append(f"{name} 더해짐 {sorted(new - old)} 빠짐 {sorted(old - new)}")
    if snap["keys"] != now["keys"]:
        changed.append("출력 항목이 바뀜")
    for rel in UPSTREAM_DOCS:
        if snap.get("docs", {}).get(rel) != now["docs"][rel]:
            changed.append(f"영어 문서 {rel} 의 내용이 바뀜 → {KOREAN_OF[rel]} 을 맞춰 본다")
    note(not changed, "영어 원본의 목록과 문서가 적어 둔 모습과 같다" + ("".join(f"\n         {c}" for c in changed) + "\n         한국어 짝을 손본 뒤 --accept-upstream" if changed else ""))


def check_plugin():
    # claude.ai 묶음판(plugin/)이 지금 SKILL.md, references, 원본 clarity 로 새로 만든 것과 같은지 본다
    target = SKILL / "plugin"
    if not target.is_dir():
        return
    spec = importlib.util.spec_from_file_location("build_plugin", HERE / "build_plugin.py")
    bp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bp)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        try:
            bp.build(Path(tmp))
            diff = bp.same_tree(Path(tmp), target)
        except SystemExit as e:
            diff = [str(e)]
    note(not diff, "claude.ai 묶음판 plugin/ 이 최신이다" + ("" if not diff else f" ({'; '.join(diff[:3])} · python3 scripts/build_plugin.py 로 다시 만들 것)"))


def check_rust():
    # 앱 안 통계(러스트 웹어셈블리)가 읽는 목록 rust/prose-stats-ko/data/lists.json 이 지금 파이썬 대본의 목록과 같은지 본다(cargo 없이)
    data = SKILL / "rust" / "prose-stats-ko" / "data" / "lists.json"
    if not data.is_file():
        return
    spec = importlib.util.spec_from_file_location("export_lists", SKILL / "rust" / "prose-stats-ko" / "tools" / "export_lists.py")
    ex = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ex)
    mspec = importlib.util.spec_from_file_location("prose_stats_ko_now", HERE / "prose_stats_ko.py")
    mod = importlib.util.module_from_spec(mspec)
    mspec.loader.exec_module(mod)
    now = {n: ex.plain(v, n) for n, v in vars(mod).items() if n.isupper() and not n.startswith("_")}
    saved = json.loads(data.read_text(encoding="utf-8")).get("constants", {})
    changed = sorted(k for k in set(now) | set(saved) if now.get(k) != saved.get(k))
    note(not changed, "앱 안 러스트 통계의 목록이 파이썬 대본과 같다" + ("" if not changed else f" (다름: {', '.join(changed[:5])} · rust/prose-stats-ko 에서 bash tools/compare.sh 로 다시 빌드할 것)"))


def main():
    check_frontmatter()
    check_files()
    check_linked_paths()
    check_lint()
    check_port("--accept-upstream" in sys.argv[1:])
    check_plugin()
    check_rust()
    if not QUIET:
        print()
    print(f"실패 {len(failures)}" if failures else "모두 통과")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
