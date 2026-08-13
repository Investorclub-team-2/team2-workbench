# team2-workbench

2조 공용 Claude Code 작업 환경입니다.
팀 스킬·슬래시 커맨드·서브에이전트를 이 레포 하나로 배포하고, 각자 터미널에서 동일하게 씁니다.

## 조원이라면 여기부터

→ **[docs/ONBOARDING.md](docs/ONBOARDING.md)** (맥·윈도우 공통, 약 5분)

요약하면 Claude Code 안에서 두 줄입니다:

```
/plugin marketplace add Investorclub-team-2/team2-workbench
/plugin install team2@team2-workbench
```

## 이 레포가 하는 일

이 레포는 **Claude Code 플러그인 마켓플레이스**입니다.
설치 스크립트도, 심볼릭 링크도 없습니다. 맥과 윈도우에서 같은 명령이 그대로 동작하고,
각자의 개인 `~/.claude` 설정은 전혀 건드리지 않습니다.

## 구조

```
team2-workbench/
├─ .claude-plugin/marketplace.json   마켓플레이스 정의
├─ plugins/team2/                    조원에게 배포되는 스킬·에이전트
│  ├─ .claude-plugin/plugin.json
│  ├─ skills/<skill-name>/SKILL.md
│  ├─ agents/<agent-name>.md         서브에이전트
│  └─ assets/                        에이전트가 쓰는 이미지·CSS
├─ work/                             팀 산출물 — research / analysis / deliverables / meetings
├─ apps/ae-match/                    (submodule) AE 매치 — 투자성향 테스트와 5인 AE 리포트
├─ apps/etf-tracker/                 (submodule) ETF-Tracker — 국내 ETF 보유 변화 Explorer
├─ .githooks/pre-push                main 직접 푸시 차단
├─ team/members.txt                  조원 GitHub 아이디 명단
├─ scripts/sync-members.sh           명단대로 collaborator 초대
└─ docs/                             온보딩·기여 가이드
```

`plugins/`는 **어떻게 일할지**, `work/`는 **무엇을 만들었는지**입니다.

## 산출물 작업

```bash
git clone https://github.com/Investorclub-team-2/team2-workbench.git
cd team2-workbench
git config core.hooksPath .githooks   # main 보호 hook 켜기 — 클론할 때 한 번
git submodule update --init --recursive   # apps/ 안 서비스 받기
```

`main`에는 직접 푸시할 수 없습니다. 브랜치를 만들고 PR로 올리세요.
규칙은 **[work/README.md](work/README.md)** 에 있습니다.

## 현재 들어있는 것

| 종류 | 이름 | 설명 |
| :--- | :--- | :--- |
| 스킬 | `team-conventions` | 팀 산출물 규칙 — 출처 라벨링(`[1차]`/`[2차]`/`[추정]`/`unknown`), 언어 정책, 제출 체크리스트 |
| 스킬 | `investor-agents` | 투자 리포트에 4인 성향별 의견을 붙일 때 — 카톡풍 코멘트 카드, 최종 투자의견, 추천 종목 양식 |
| 스킬 | `investor-data-contract` | 4인 에이전트가 종목 판단·목표가 계산에 쓰는 시세·재무 API 입력 규격 |
| 에이전트 | 🦊 `investor-seongwon` | 적극투자형 71.6 — 상대가치(PER·PBR)·이익 사이클·수급 |
| 에이전트 | 🐢 `investor-taehoon` | 적극투자형 62.2 — 자산군 배분·보수·환율 |
| 에이전트 | 🐆 `investor-jihoon` | 적극투자형 77.9 — 성장률·시장 크기·비대칭 손익 |
| 에이전트 | 🦔 `investor-minseo` | 위험중립형 59.2 — 하방 위험·집중도·회복 산술 |

### 4인 투자 에이전트

조원 4명의 실제 투자성향 테스트 결과와 계좌 내역을 바탕으로 만든 서브에이전트입니다.
같은 종목을 놓고 서로 반대할 수 있고, 그게 목적입니다.

리포트에 쓰려면 `investor-agents` 스킬을 부르세요. 네 명을 병렬로 띄워 본문 중간에 코멘트를 달고,
말미에 각자 최종 투자의견·목표가·추천 종목을 냅니다.
카드 미리보기: `plugins/team2/assets/investor-agents/demo.html`

## apps — 팀이 만든 서비스

| 이름 | 무엇 | 주소 |
| :--- | :--- | :--- |
| `apps/ae-match` | 투자성향 테스트 → 관심 종목 → AE 5명이 각자 다르게 보는 리포트 | https://ae-match.vercel.app |
| `apps/etf-tracker` | 국내 ETF 보유 종목 변화 Explorer | — |

서브모듈이라 이 레포에는 커밋 포인터만 들어 있습니다. 안에서 작업하려면 그 폴더에서 따로 커밋하고,
바깥에서 포인터를 갱신해 PR로 올립니다.

```bash
cd apps/ae-match && git pull && cd ../..
git add apps/ae-match && git commit -m "apps: bump ae-match"
```

## 스킬 추가하고 싶다면

→ **[docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)**

## 최신 버전 받기

Claude Code 안에서:

```
/plugin marketplace update team2-workbench
```
