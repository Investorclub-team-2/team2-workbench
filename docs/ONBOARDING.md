# 조원 온보딩 가이드

2조 공용 Claude Code 환경을 내 터미널에 연결하는 방법입니다.
**맥·윈도우 명령이 동일합니다.** 설치 스크립트나 심볼릭 링크가 필요 없습니다.

Claude Code가 이미 깔려 있으면 2분, 처음이면 10분쯤 걸립니다.

---

## 0단계 — 사전 준비 (처음 한 번만)

### 맥

```bash
# Homebrew가 없다면 먼저: https://brew.sh
brew install git gh node
npm install -g @anthropic-ai/claude-code
```

### 윈도우

**PowerShell**을 열고:

```powershell
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Git.Git -e
winget install --id GitHub.cli -e
npm install -g @anthropic-ai/claude-code
```

설치 후 **PowerShell 창을 새로 열어야** `git`, `gh`, `claude` 명령이 인식됩니다.

WSL을 쓴다면 WSL 안에서 `apt`로 git·gh·node를 깔고 위 npm 명령을 실행하세요.

---

## 1단계 — GitHub 로그인

이 레포는 **private**이라 인증이 필요합니다.

> 먼저 팀장에게 **GitHub 유저네임**을 알려주고, 메일로 온 collaborator 초대를 **수락**하세요.
> 초대를 수락하지 않으면 2단계에서 레포를 못 찾습니다.

터미널에서:

```bash
gh auth login
```

선택지는 이렇게 답합니다:

| 질문 | 답 |
| :--- | :--- |
| What account do you want to log into? | **GitHub.com** |
| What is your preferred protocol? | **HTTPS** |
| Authenticate Git with your GitHub credentials? | **Yes** |
| How would you like to authenticate? | **Login with a web browser** |

브라우저가 열리면 화면에 뜬 8자리 코드를 입력하고 승인합니다.

확인:

```bash
gh auth status
```

`✓ Logged in to github.com account <내아이디>` 가 나오면 성공입니다.

---

## 2단계 — 마켓플레이스 등록

Claude Code를 실행합니다.

```bash
claude
```

이제부터는 **터미널이 아니라 Claude Code 프롬프트 안에서** 입력합니다.

```
/plugin marketplace add Investorclub-team-2/team2-workbench
```

> 실패하면 전체 URL로 시도하세요:
> `/plugin marketplace add https://github.com/Investorclub-team-2/team2-workbench.git`

---

## 3단계 — 플러그인 설치

```
/plugin install team2@team2-workbench
```

설치가 끝나면 Claude Code를 한 번 재시작합니다 (`/exit` 후 `claude` 다시 실행).

---

## 4단계 — 설치 확인

Claude Code 안에서:

```
/plugin
```

`team2`가 목록에 **enabled** 상태로 보이면 성공입니다.

실제로 스킬이 붙었는지 확인하려면 Claude에게 물어보세요:

```
team-conventions 스킬 내용 알려줘
```

출처 라벨링 규칙(`[1차]`/`[2차]`/`[추정]`/`unknown`)을 설명하면 정상입니다.

---

## 5단계 — 작업용으로 클론하기

여기까지는 **스킬을 받아 쓰는** 설정이었습니다.
팀 산출물(조사·분석·발표자료)을 이 레포에 올리려면 클론이 하나 더 필요합니다.

```bash
cd ~
git clone https://github.com/Investorclub-team-2/team2-workbench.git
cd team2-workbench
git config core.hooksPath .githooks
```

마지막 줄이 중요합니다. **`main`에 실수로 직접 푸시하는 걸 막아주는 hook을 켜는 설정**이고,
사람마다 클론할 때 한 번씩 해줘야 합니다. 맥·윈도우 모두 동일합니다.

제대로 걸렸는지 확인:

```bash
git config core.hooksPath        # .githooks 가 출력되면 정상
```

### API 키 (valuepick 스킬을 쓸 때만)

`valuechain`은 키 없이 동작하지만, `valuepick`으로 재무 스코어링을 하려면 **각자 키를 발급**해야 합니다.
키는 개인별로 발급되고 레포에 공유할 수 없습니다.

```bash
cp .env.example .env
```

`.env` 를 열어 발급받은 키를 채웁니다.

| 키 | 필요도 | 발급처 |
| :--- | :--- | :--- |
| `DART_API_KEY` | **필수** | https://opendart.fss.or.kr — 가입 → 오픈API → 인증키 신청 |
| `ECOS_API_KEY` | 선택 | https://ecos.bok.or.kr — 가입 → 오픈API → 인증키 신청 |
| `FRED_API_KEY` | 선택 | https://fredaccount.stlouisfed.org |

스크립트를 돌리기 전에 환경변수로 읽힙니다:

```bash
set -a; . ./.env; set +a
```

밸류에이션에 쓰는 Yahoo Finance는 키가 필요 없고 `pip install yfinance` 만 하면 됩니다.

**`.env` 는 절대 커밋하지 마세요.** `.gitignore` 에 걸려 있지만, `git add -A` 전에 한 번 확인하는 습관을 들이세요.

작업 폴더와 규칙은 `work/README.md`에 있습니다.
Claude Code를 이 폴더에서 실행하면 레포의 `CLAUDE.md`를 자동으로 읽습니다.

```bash
cd ~/team2-workbench
claude
```

---

## 최신 버전 받기

누가 스킬을 추가하거나 고쳤을 때, Claude Code 안에서:

```
/plugin marketplace update team2-workbench
```

그 뒤 Claude Code를 재시작하면 반영됩니다.
**팀 작업 시작할 때 한 번씩 돌려주는 걸 습관으로 하세요.**

---

## 내 기존 설정은 어떻게 되나요?

**아무것도 건드리지 않습니다.**

- 팀 플러그인은 `~/.claude/plugins/` 아래에 격리 설치됩니다
- 개인 `~/.claude/CLAUDE.md`, `settings.json`, 개인 커맨드는 그대로입니다
- 되돌리고 싶으면 `/plugin uninstall team2@team2-workbench` 한 줄이면 끝입니다

---

## 문제 해결

| 증상 | 해결 |
| :--- | :--- |
| `repository not found` | collaborator 초대를 수락했는지, `gh auth status`가 성공인지 확인 |
| `gh: command not found` (윈도우) | PowerShell 창을 새로 열기. 그래도 안 되면 재부팅 |
| 마켓플레이스는 추가됐는데 스킬이 안 붙음 | Claude Code 재시작. 그래도면 `/plugin`에서 `team2`가 enabled인지 확인 |
| 인증을 계속 요구함 | `gh auth setup-git` 실행 후 재시도 |
| 업데이트했는데 옛날 내용 | Claude Code 완전 종료 후 재실행 (`/exit` → `claude`) |

그래도 안 되면 팀 채널에 **실행한 명령 + 에러 메시지 전문**을 그대로 붙여서 올려주세요.
