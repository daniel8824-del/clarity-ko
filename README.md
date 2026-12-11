# clarity-ko

[addyosmani/clarity](https://github.com/addyosmani/clarity) 의 한국어판 에이전트 스킬입니다. A Korean companion skill for Addy Osmani's Clarity writing skill.

clarity 는 글을 대신 써 주는 스킬이 아니라, 저자에게 먼저 묻고 저자의 재료로 글을 짓게 하는 스킬입니다. 사실이나 경험을 지어내지 않고, 빈자리는 `[TK: 질문]`(한국어판에서는 `[빈칸: 질문]`)으로 남깁니다. clarity-ko 는 그 절차를 그대로 따르면서 한국어 글에 필요한 네 가지만 바꿉니다.

- 인터뷰 질문과 출처 메모 양식을 한국어 문구로 고정합니다.
- 고쳐 쓰기 · 평가 때 살필 글버릇 목록을 한국어 표현으로 둡니다.
- 평가 양식의 칸 이름을 한국어로 씁니다.
- 원본의 글버릇 통계 대본은 로마자 낱말만 세어 한국어 글을 읽지 못합니다. 그 대본을 항목마다 한국어로 옮긴 통계 대본을 넣었습니다.

## 설치

### claude.ai 채팅

1. claude.ai 설정에서 코드 실행을 켭니다(스킬이 글버릇 통계 대본을 돌립니다).
2. Customize → Plugins → Add → Add marketplace → Add from a repository 에 `daniel8824-del/clarity-ko` 를 넣습니다.
3. 목록에 나온 clarity-ko 를 설치합니다. 영어 원본 clarity 의 필요한 파일이 함께 들어 있어 따로 깔 것은 없습니다.
4. 새 채팅에서 「같이 쓰자」, 「다듬어줘」, 「평가해줘」, 「글버릇 통계」라고 말합니다.

Claude Code 에서는 `/plugin install clarity-ko --marketplace daniel8824-del/clarity-ko` 로도 깔 수 있습니다.

### 클래리티 글쓰기 앱

같은 스킬로 가운데 원고와 옆 대화를 나눠 쓰는 앱입니다: https://claude.ai/artifact/DnFEZQKZH4jCrGdYXvQgwR

링크로 열기만 하면 다른 계정에서는 Claude 를 부를 수 없어 기능이 꺼집니다. 열린 화면의 「…」 → 「복제」로 자기 사본을 만들어 쓰세요.

### Claude Code 전역(맥, 자동 갱신)

clarity-ko 는 영어 원본의 절차 문서를 읽어 쓰므로 두 스킬을 함께 깝니다. Claude Code 전역(`~/.claude/skills`) 기준입니다.

```bash
npx skills add addyosmani/clarity -g
npx skills add daniel8824-del/clarity-ko -g
```

## 쓰는 법

```txt
/clarity-ko interview <주제>     먼저 묻고, 답을 재료로 함께 씁니다
/clarity-ko rewrite draft.md     있는 초안을 고칩니다
/clarity-ko review draft.md      고치지 않고 평가만 합니다
/clarity-ko lint draft.md        글버릇 통계를 냅니다
```

「클래리티로 이 글 평가해 줘」처럼 말로 불러도 됩니다. 「같이 쓰자 · 고쳐 줘 · 평가해 줘 · 글버릇 통계」를 각각 위 네 모드로 읽습니다. 영어 글에는 원본 `/clarity` 를 씁니다.

## 원본과 다른 점

통계 대본은 원본의 목록 열셋(완곡 · 강조 · 문두 접속 · 첫머리 · 맺음 · 낱말 · 대비 등)마다 한국어 짝을 두었고, 그 대응은 `scripts/prose_stats_ko.py` 의 `PORT` 에 적혀 있습니다. 원본처럼 종합 점수를 내지 않고, 걸린 자리는 문단을 읽고 판단할 자리로만 보여 줍니다.

원본에 없는 것이 몇 가지 있습니다. 한국어 「~가 아니라」는 사실을 견주는 평범한 문장에도 흔해서, 짧은 대구 공식과 긴 대비를 나눠 보여 줍니다. 「가장 중요한 것은」 같은 중요성 표현과 「연구에 따르면」 같은 출처 표현은 같은 문장에 숫자나 「~때문에」가 없을 때만 겁니다. 같은 문장 끝 연속, 조각 문장 연속, 번역투, 연결어미 뒤 쉼표는 한국어에만 둔 항목입니다.

대본은 목록에 있는 굳은 표현만 잡습니다. 말을 바꿔 쓴 버릇은 놓치므로, 걸리지 않은 문단도 읽어서 봅니다.

## 원본이 갱신되면

```bash
python3 ~/.claude/skills/clarity-ko/scripts/check.py
```

이 점검은 원본의 통계 목록 · 출력 항목 · 문서 넷(스킬 본문, 인터뷰, 고쳐 쓰기, 평가)이 `tests/upstream-lists.json` 에 적어 둔 모습과 같은지 봅니다. 바뀌었으면 어느 목록이나 문서가 바뀌었는지 짚어 줍니다. 한국어판을 맞춘 뒤 `--accept-upstream` 으로 새 모습을 적습니다. 한국어 통계 대본이 `tests/` 의 표본에서 정해 둔 답을 내는지도 함께 봅니다. 표본은 버릇을 넣은 글과 사람이 쓴 글입니다.

### 자동 갱신(맥)

`scripts/update_upstream.sh` 는 두 스킬을 갱신하고 점검을 돌립니다. 한국어판이 따라가야 할 것이 생기면 맥 알림을 띄우고 `~/.local/state/clarity-ko/upstream-changed.txt` 에 바뀐 것을 적습니다. 매일 아침 돌리려면 아래 파일을 `~/Library/LaunchAgents/com.example.clarity-update.plist` 로 저장하고 `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.example.clarity-update.plist` 로 올립니다. `<HOME>` 은 자기 홈 폴더 경로로 바꿉니다.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.example.clarity-update</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/zsh</string>
    <string><HOME>/.claude/skills/clarity-ko/scripts/update_upstream.sh</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>9</integer><key>Minute</key><integer>20</integer></dict>
</dict>
</plist>
```

끄려면 `launchctl bootout gui/$(id -u)/com.example.clarity-update` 를 돌리고 그 파일을 지웁니다.

## 원작과 라이선스

clarity-ko 는 Addy Osmani 의 [clarity](https://github.com/addyosmani/clarity)(MIT)를 바탕으로 합니다. `references/interview-ko.md` 와 `references/patterns-ko.md` 는 원본의 `references/interview.md` · `edit.md` · `review.md` 를 한국어로 옮기고 한국어 표현을 더한 것이고, `scripts/prose_stats_ko.py` 는 원본의 `scripts/prose_stats.py` 를 한국어로 옮긴 것입니다. 라이선스는 MIT 이고 원작자의 저작권 표기를 `LICENSE` 에 함께 둡니다.

`tests/human/` 의 세 글은 한국어 위키백과에서 가져온 것이라 CC BY-SA 4.0 을 따릅니다. 출처는 `tests/human/SOURCES.md` 에 있습니다.
