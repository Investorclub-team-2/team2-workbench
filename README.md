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
├─ plugins/team2/                    조원에게 배포되는 스킬
│  ├─ .claude-plugin/plugin.json
│  └─ skills/<skill-name>/SKILL.md
├─ work/                             팀 산출물 — research / analysis / deliverables / meetings
├─ apps/etf-tracker/                 (submodule) ETF-Tracker — Bearjsw/ETF-Tracker fork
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
git submodule update --init            # apps/ 안 submodule(ETF-Tracker) 받기
```

`main`에는 직접 푸시할 수 없습니다. 브랜치를 만들고 PR로 올리세요.
규칙은 **[work/README.md](work/README.md)** 에 있습니다.

## 현재 들어있는 것

| 종류 | 이름 | 설명 |
| :--- | :--- | :--- |
| 스킬 | `team-conventions` | 팀 산출물 규칙 — 출처 라벨링(`[1차]`/`[2차]`/`[추정]`/`unknown`), 언어 정책, 제출 체크리스트 |
| 앱(submodule) | `apps/etf-tracker` | 국내 ETF 보유 변화 Explorer(Next.js+Postgres+Python). 별도 앱이라 셋업은 [Investorclub-team-2/ETF-Tracker](https://github.com/Investorclub-team-2/ETF-Tracker) 자체 README를 따른다 |

**그냥 둘러보기만 할 거라면(데모 모드)** Postgres·Python 설정 없이 아래로 끝남 — `POSTGRES_URL`이 없으면 샘플 데이터로 뜬다:

```bash
cd apps/etf-tracker
npm install
npm run dev
```

실제 ETF 데이터 수집(Postgres·pykrx·KRX 계정)은 위 링크의 앱 README를 따로 참고.

## 스킬 추가하고 싶다면

→ **[docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)**

## 최신 버전 받기

Claude Code 안에서:

```
/plugin marketplace update team2-workbench
```
