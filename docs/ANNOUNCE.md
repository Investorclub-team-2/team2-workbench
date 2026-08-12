# 조원 배포용 안내 메시지

조원들은 초대를 수락하기 전까지 이 레포를 볼 수 없습니다.
따라서 아래 내용을 **카톡/슬랙에 그대로 붙여** 보내야 합니다.

---

## 짧은 버전 (카톡용)

```
[2조 공용 작업환경 세팅 안내]

1) GitHub 초대 수락
   github.com/notifications 또는 메일함에서 team2-workbench 초대 수락

2) 터미널에서 설치 (처음 한 번만)
   맥:      brew install git gh node
            npm install -g @anthropic-ai/claude-code
   윈도우:  winget install OpenJS.NodeJS.LTS
            winget install Git.Git
            winget install GitHub.cli
            npm install -g @anthropic-ai/claude-code
            → 설치 후 PowerShell 창을 새로 열어야 함

3) GitHub 로그인
   gh auth login
   → GitHub.com / HTTPS / Yes / Login with a web browser 순으로 선택
   → 브라우저에 뜬 8자리 코드 입력

   확인:  gh auth status
   "Logged in to github.com account 본인아이디" 나오면 OK

4) 작업 폴더 받기
   git clone https://github.com/Investorclub-team-2/team2-workbench.git
   cd team2-workbench
   git config core.hooksPath .githooks     ← 빠뜨리지 마세요

5) Claude Code에 팀 스킬 붙이기
   claude 실행 후, 프롬프트 안에서:
   /plugin marketplace add Investorclub-team-2/team2-workbench
   /plugin install team2@team2-workbench
   → /exit 후 claude 다시 실행

확인:  /plugin 쳤을 때 team2가 enabled면 성공

※ main에는 직접 푸시 못 합니다. 브랜치 만들고 PR 올리세요.
   자세한 건 레포의 work/README.md
```

---

## 자주 막히는 곳

**`gh auth login`에서 브라우저 인증이 안 될 때**
회사·학교 네트워크에서 막히는 경우가 있습니다. 토큰 방식으로 우회합니다.

1. github.com/settings/tokens → Generate new token (classic)
2. 스코프 `repo` 하나만 체크 → 생성 → 토큰 복사
3. 터미널에서:
   ```bash
   gh auth login --with-token
   ```
   실행 후 토큰을 붙여넣고 Enter, 그다음 Ctrl+D

**`repository not found`**
초대를 아직 수락하지 않았거나, 다른 GitHub 계정으로 로그인돼 있습니다.
`gh auth status`로 어느 계정인지 확인하세요. 계정을 바꾸려면 `gh auth switch`.

**윈도우에서 `gh: command not found`**
PowerShell 창을 새로 열면 대부분 해결됩니다. 안 되면 재부팅.

**`git config core.hooksPath .githooks`를 안 하면**
main에 실수로 직접 푸시해서 남의 작업을 덮어쓸 수 있습니다.
클론할 때마다 한 번씩 필요하고, 아래로 확인됩니다:
```bash
git config core.hooksPath      # .githooks 가 출력되면 정상
```

---

## 팀장 확인용

**초대 수락 여부는 invitations 목록으로만 확인됩니다.**

```bash
gh api repos/Investorclub-team-2/team2-workbench/invitations \
  -q '.[] | "아직 수락 안 함: \(.invitee.login)"'
```

여기 이름이 남아 있으면 아직 수락 전이고, 목록이 비면 전원 수락한 것입니다.

`collaborators` 엔드포인트는 쓰지 마세요. **수락하지 않은 사람도 함께 반환하기 때문에**
전원 참여한 것처럼 보입니다.

아무도 안 남았는지 한 줄로 보려면:

```bash
gh api repos/Investorclub-team-2/team2-workbench/invitations -q 'length'
# 0 이면 전원 수락 완료
```
