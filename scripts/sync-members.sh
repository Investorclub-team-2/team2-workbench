#!/usr/bin/env bash
#
# Invite everyone listed in team/members.txt as a repo collaborator.
# Idempotent: existing collaborators and pending invitations are skipped,
# so it is safe to run repeatedly after editing the member list.
#
# Usage:
#   ./scripts/sync-members.sh              # invite with write access
#   ./scripts/sync-members.sh --dry-run    # show what would happen
#   ./scripts/sync-members.sh --permission admin

set -euo pipefail

PERMISSION="push"
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)    DRY_RUN=1; shift ;;
    --permission) PERMISSION="${2:?--permission needs a value}"; shift 2 ;;
    -h|--help)
      sed -n '3,12p' "$0" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MEMBERS_FILE="$REPO_ROOT/team/members.txt"

command -v gh >/dev/null || { echo "gh CLI not found. Install: brew install gh" >&2; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "Not logged in. Run: gh auth login" >&2; exit 1; }
[[ -f "$MEMBERS_FILE" ]] || { echo "Missing $MEMBERS_FILE" >&2; exit 1; }

# Resolve the repo from the git remote so this keeps working after a transfer to an org.
REPO="$(gh repo view --json nameWithOwner -q .nameWithOwner 2>/dev/null || true)"
[[ -n "$REPO" ]] || { echo "Could not resolve the repo. Run this inside the cloned repo." >&2; exit 1; }

VIEWER="$(gh api user -q .login)"

echo "repo:       $REPO"
echo "permission: $PERMISSION"
[[ $DRY_RUN -eq 1 ]] && echo "mode:       dry-run (nothing will be sent)"
echo

# Pending invitations, one login per line.
PENDING="$(gh api "repos/$REPO/invitations" --paginate -q '.[].invitee.login' 2>/dev/null || true)"

invited=0; skipped=0; failed=0

while IFS= read -r raw; do
  line="${raw%%#*}"                       # strip trailing comment
  user="$(printf '%s' "$line" | tr -d '[:space:]')"
  [[ -z "$user" ]] && continue

  if [[ "$user" == "$VIEWER" ]]; then
    echo "  = $user (본인 — 건너뜀)"; skipped=$((skipped+1)); continue
  fi

  if gh api "repos/$REPO/collaborators/$user" --silent >/dev/null 2>&1; then
    echo "  = $user (이미 collaborator)"; skipped=$((skipped+1)); continue
  fi

  if printf '%s\n' "$PENDING" | grep -qxF "$user"; then
    echo "  = $user (초대 수락 대기 중)"; skipped=$((skipped+1)); continue
  fi

  if [[ $DRY_RUN -eq 1 ]]; then
    echo "  + $user (초대 예정)"; invited=$((invited+1)); continue
  fi

  if gh api "repos/$REPO/collaborators/$user" -X PUT -f "permission=$PERMISSION" --silent >/dev/null 2>&1; then
    echo "  + $user 초대장 발송"; invited=$((invited+1))
  else
    echo "  ! $user 실패 — 아이디 오타이거나 존재하지 않는 계정" >&2; failed=$((failed+1))
  fi
done < "$MEMBERS_FILE"

echo
echo "초대 $invited / 건너뜀 $skipped / 실패 $failed"
[[ $failed -gt 0 ]] && exit 1
exit 0
