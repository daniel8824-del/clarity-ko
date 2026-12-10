---
name: clarity-ko
description: 한국어 글을 clarity 방식으로 같이 쓰기(인터뷰) · 고쳐 쓰기 · 평가 · 글버릇 통계를 하는 한국어판. 영어 원본 clarity 스킬의 절차를 그대로 따르고, 인터뷰 질문 · 글버릇 목록 · 평가 칸 이름 · 통계 대본만 한국어 것으로 바꿔 쓴다. "/clarity-ko", "클래리티", "글 같이 쓰자", "글 고쳐줘", "글 평가해줘", "글버릇 통계" 에서 대상이 한국어 글이면 clarity 대신 이것을 연다. 영어 글은 clarity.
---

# 클래리티 한국어판

영어 원본 clarity(`npx skills add addyosmani/clarity -g`)가 `~/.claude/skills/clarity` 에 깔려 있어야 한다. 이 한국어판은 원본을 고치지 않고 읽기만 한다. 원본의 절차를 그대로 따르고 아래 셋만 한국어 것으로 바꿔 쓴다.

## 시작할 때

1. `python3 ~/.claude/skills/clarity-ko/scripts/check.py --quiet` 를 돌린다. 「실패」가 나오면 사용자에게 한 줄로 알리고 일은 계속한다. 대개 영어 원본이 갱신됐는데 한국어판이 아직 맞추지 않은 경우다.
2. `~/.claude/skills/clarity/SKILL.md` 를 끝까지 읽고 그 절차를 따른다: 모드 고르기, 안전장치, 글의 일 정하기, 모드별 차례, 마지막 점검. 원본이 읽으라는 파일은 `~/.claude/skills/clarity/` 기준 경로다.
3. 원본이 아래 왼쪽 파일을 읽으라고 하면 오른쪽도 함께 읽고 한국어 것을 쓴다.

| 원본이 읽으라는 것 | 한국어 글에서는 |
|---|---|
| `references/interview.md` | 함께 `references/interview-ko.md` 를 읽고 그 질문과 출처 메모 양식을 그대로 쓴다 |
| `references/edit.md` | 함께 `references/patterns-ko.md` 를 읽고 살필 말과 두 시험은 한국어 것을 쓴다 |
| `references/review.md` | 함께 `references/patterns-ko.md` 「평가 양식」을 읽고 칸 이름과 판정 이름은 한국어 것을 쓴다. 판정의 뜻과 규율은 그대로 |
| `scripts/prose_stats.py` | `scripts/prose_stats_ko.py` (아래 Lint) |

`references/longform.md` 와 `references/medium.md` 는 원본 것을 그대로 읽는다. 오른쪽 칸의 파일은 이 스킬 폴더 `~/.claude/skills/clarity-ko/` 기준 경로다.

## 한국어 말과 모드

모드 낱말이 한국어로 오면 아래처럼 읽는다. 원본의 모드 고르기 규칙(낱말이 없으면 요청에서 추론)은 그대로다.

| 한국어 말 | 원본 모드 |
|---|---|
| 인터뷰 · 같이 쓰자 · 새로 쓰자 · 초안 | Co-write |
| 다듬어줘 · 고쳐 줘 · 윤문 · 다시 써 줘 | Rewrite |
| 평가해줘 · 평가 · 검토 · 봐 줘 · 고치지는 말고 | Review |
| 글버릇 통계 · 통계 · 린트 | Lint |

## Lint

```bash
python3 ~/.claude/skills/clarity/scripts/strip_markdown.py draft.md > <임시 폴더>/clarity-draft.txt
python3 ~/.claude/skills/clarity-ko/scripts/prose_stats_ko.py <임시 폴더>/clarity-draft.txt
```

`<임시 폴더>` 는 그 세션이 임시 파일을 두는 자리다. 원본 대본은 낱말을 로마자로만 세어 한국어 글의 버릇을 잡지 못한다. 한국어 대본은 그 대본을 항목마다 한국어로 옮긴 것이고, 종합 점수를 내지 않는 것도 같다. 걸린 자리는 문단을 열어 `references/patterns-ko.md` 로 판단한다. 대본은 목록에 있는 표현만 잡으므로, 걸리지 않은 문단도 읽어서 본다.

## 한국어에서 더 지킬 것

- 종결 등급(합쇼체 · 해요체 · 평어)은 저자 표본이나 원문을 따르고 한 글 안에서 섞지 않는다.
- 저자에게 하는 질문, 고친 뒤 메모, 빈칸은 한국어로 쓴다.

## 저자에게 하는 말

- 원본의 `[TK: 질문]` 은 한국어 글에서 `[빈칸: 질문]` 으로 쓴다. 메모와 질문에서도 「TK」 대신 「빈칸」이라고 한다.
- 판정은 유지(keep) / 수정(revise) / 질문(ask-author) / 제외(cut) 로 쓴다. 저자에게는 한국어 이름만 보인다.
- 저자에게 하는 말에 스킬, 모드, 대본, 원본, 통계 대본, 영어 패턴 이름 같은 안쪽 말을 쓰지 않는다. 대본이 짚은 곳은 「~가 걸렸어요」가 아니라 그 구절과 까닭으로 말한다.
- 평가, 출처, 변경 같은 메모도 저자가 읽는 글이다. 해요체의 완결된 문장으로 쓴다. 「~들게.」, 「~없다.」 같은 토막이나 평어, 「갚아야 할 한계」 같은 은유, 「펴 보기」 같은 안쪽 말을 쓰지 않는다. 무엇이 왜 아쉬운지와 저자가 할 일을 그 글의 문장을 들어 말한다.
- 메모와 평가를 내기 전에 `references/patterns-ko.md` 의 버릇 목록으로 자기가 쓴 메모를 한 번 본다. 저자의 글에서 고치라고 할 버릇이 자기 메모에 있으면 고친 뒤 낸다.
- humanize-korean 스킬이 깔려 있어도 목적이 다르다(내용은 두고 문체만 윤문). 번역투 목록만 빌려 쓰고 그 스킬의 경로 · 점수 · 변경률 규칙은 가져오지 않는다.

## 원본과 다르게 하는 것

- 인터뷰의 도움 질문 일곱 개는 필수다. 원본은 「다 채워야 하는 설문이 아니다」라고 하지만, 한국어판은 일곱 개를 하나씩 차례로 묻고, 저자가 모두 답한 뒤에 초안을 쓴다. 「없어요」, 「모르겠어요」도 답으로 받으므로 지어낸 답을 강요하지 않는다(`references/interview-ko.md`).

## 메모 양식

다듬기, 속이 빈 글, 글버릇 통계의 메모는 아래 제목과 칸 이름으로 쓴다. 평가의 두 묶음 제목은 「총평」과 「첨삭」이다. 칸 하나에 한 줄, 「칸 이름: 내용」 꼴. 할 말이 없는 칸은 뺀다. 출처 메모는 `references/interview-ko.md`, 평가는 `references/patterns-ko.md` 「평가 양식」을 따른다.

```txt
변경 (다듬기: 원본 Rewrite 의 짧은 바뀐 점과 빈칸 질문)
수정:   바꾼 곳과 무엇을 바꿨는지
유지:   일부러 그대로 둔 것
빈칸:   채워 주실 질문, 또는 없음

속이 빈 글 (원본 「두세 문장으로 말하고 인터뷰를 권한다」)
진단:   무엇이 빠져 있어서 다듬기로는 나아지지 않는지
제안:   같이 쓰기를 권하고, 그래도 원하면 다듬겠다는 말

속이 빈 글을 그래도 다듬은 뒤 (원본 「고칠 수 있던 것과 없던 것」)
삭제:   뺀 말과 까닭
부족:   다듬기로는 채울 수 없는 것
빈칸:   채워 주실 질문, 또는 없음

글버릇 통계 (대본 결과를 읽고 쓰는 요약)
분량:   어절, 문장, 문단 수와 짧은 글 알림
징후:   강한 신호 다섯의 개수
대목:   다시 읽어 볼 자리와 그 인용
판단:   문맥을 읽고 고칠지 둘지
```

## 영어 원본이 갱신되면

원본을 갱신했으면(`npx skills update clarity -g -y`) 아래 점검을 돌린다. `scripts/update_upstream.sh` 를 예약 작업으로 걸어 두면 매일 두 스킬을 갱신하고 이 점검까지 돌린다. 한국어판이 따라가야 할 것이 생기면 맥 알림을 띄우고 `~/.local/state/clarity-ko/upstream-changed.txt` 에 무엇이 바뀌었는지 적는다(README 「자동 갱신」).

```bash
python3 ~/.claude/skills/clarity-ko/scripts/check.py
```

알려 준 한국어 짝(`scripts/prose_stats_ko.py` 의 목록, `references/interview-ko.md`, `references/patterns-ko.md`, 이 파일의 표)을 손본 뒤 `--accept-upstream` 으로 새 모습을 적는다. 이 스킬을 고친 뒤에도 같은 점검을 돌린다. 가리킨 파일이 있는지, 한국어 대본이 `tests/` 의 표본(버릇을 넣은 글과 사람이 쓴 글)에서 정해 둔 답을 내는지 본다.
