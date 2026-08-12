# 스킬 추가·수정하기

## 스킬이란

Claude에게 "이런 상황에서는 이렇게 일해라"를 알려주는 마크다운 파일입니다.
팀이 반복해서 설명하고 있는 것 — 보고서 양식, 조사 절차, 검토 기준 — 이 스킬 후보입니다.

## 1. 브랜치 만들기

```bash
git clone https://github.com/Investorclub-team-2/team2-workbench.git
cd team2-workbench
git config core.hooksPath .githooks    # 클론할 때 한 번 — main 보호 hook
git switch -c skill-<skill-name>
```

`main`에는 직접 푸시할 수 없습니다. 산출물 작업 규칙은 [work/README.md](../work/README.md)를 보세요.

## 2. 스킬 파일 작성

`plugins/team2/skills/<skill-name>/SKILL.md` 로 만듭니다. 폴더명과 `name`은 같아야 합니다.

```markdown
---
name: market-research
description: 시장조사 리서치를 수행할 때 사용. 자료 수집 순서, 출처 검증, 산출물 양식을 다룬다.
---

# 시장조사 절차

## 언제 쓰나
...

## 절차
1. ...
2. ...
```

**규칙**

- 폴더명·`name`: 영어 kebab-case (`market-research`)
- `description`: **한국어로, "언제 쓰는지"를 명확히.** Claude는 이 한 줄만 보고 스킬을 쓸지 결정합니다.
  "시장조사 스킬" 같은 설명은 발동하지 않습니다. "시장조사 리서치를 수행할 때 사용" 처럼 상황을 쓰세요.
- 본문: 조원이 읽고 따라 할 안내문이므로 한국어
- 짧게. 스킬은 참고서가 아니라 체크리스트에 가깝습니다.

## 3. 로컬에서 먼저 테스트 (dev 모드)

커밋 전에 내 클론 경로를 마켓플레이스로 등록하면 즉시 반영됩니다.
Claude Code 안에서:

```
/plugin marketplace add ./team2-workbench
```

수정 후 재시작하면 바로 확인됩니다. 테스트가 끝나면 원격 마켓플레이스로 되돌리세요.

## 4. PR 올리기

```bash
git add .
git commit -m "Add market-research skill"
git push -u origin skill-<skill-name>
gh pr create --fill
```

커밋 메시지와 브랜치명은 **영어**, PR 본문 설명은 한국어로 써도 됩니다.

## 5. 머지 후

조원들에게 알리고, 각자 Claude Code에서:

```
/plugin marketplace update team2-workbench
```

## 버전 올리기

스킬을 추가·변경했으면 `plugins/team2/.claude-plugin/plugin.json`의 `version`을 올립니다.
(스킬 추가 → minor, 문구 수정 → patch)

## 조원 명단 관리 (팀장용)

`team/members.txt`에 GitHub 아이디를 한 줄씩 적고:

```bash
./scripts/sync-members.sh
```

명단에 있는데 아직 초대 안 된 사람만 골라 초대장을 보냅니다. 여러 번 돌려도 안전합니다.
