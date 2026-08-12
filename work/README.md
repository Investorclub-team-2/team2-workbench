# work — 팀 산출물

조원 4명이 각자 터미널에서 작업한 결과물이 여기에 쌓입니다.
`plugins/` 가 "어떻게 일할지"라면, `work/` 는 "무엇을 만들었는지"입니다.

## 폴더

| 폴더 | 담는 것 |
| :--- | :--- |
| `research/` | 조사 원자료, 출처 메모, 수집한 수치 |
| `analysis/` | 분석 과정과 중간 결과 |
| `deliverables/` | 제출본 — 보고서, 발표자료 원고 |
| `meetings/` | 회의록, 결정 사항 |

## 파일 이름

```
YYYY-MM-DD_주제_작성자.md
```

예: `2026-08-14_반도체-시장규모_김태훈.md`

날짜와 작성자를 넣는 이유는 검색 때문이 아니라 **충돌을 막기 위해서**입니다.
파일 하나에 주인이 분명하면 두 사람이 같은 줄을 고칠 일이 없습니다.

## 충돌을 막는 규칙 세 가지

1. **한 파일은 한 사람.** 남의 파일을 고쳐야 하면 먼저 말하고, PR로 제안하세요.
2. **작업 시작 전에 최신을 받으세요.** `git switch main && git pull`
3. **브랜치를 오래 들고 있지 마세요.** 하루 안에 PR을 올리는 걸 기준으로 하세요.
   오래 묵을수록 병합이 어려워집니다.

## 작업 흐름

```bash
git switch main && git pull          # 최신 받기
git switch -c research-<주제>         # 브랜치 만들기
# ... 작업 ...
git add work/research/2026-08-14_주제_이름.md
git commit -m "Add semiconductor market sizing research"
git push -u origin research-<주제>
gh pr create --fill                  # PR 올리기
```

**main에는 직접 푸시할 수 없습니다.** pre-push hook이 막습니다.
아직 hook을 설정하지 않았다면 레포 루트에서 한 번:

```bash
git config core.hooksPath .githooks
```

## 브랜치 이름

| 작업 | 이름 |
| :--- | :--- |
| 조사 | `research-<주제>` |
| 분석 | `analysis-<주제>` |
| 제출본 | `deliv-<주제>` |
| 회의록 | `notes-<날짜>` |
| 스킬 추가 | `skill-<이름>` |

## 숫자를 쓸 때

`team-conventions` 스킬의 출처 라벨 규칙이 여기에도 그대로 적용됩니다.
`[1차]` / `[2차]` / `[추정]` / `unknown` 없는 숫자는 PR에서 되돌려집니다.
