# team2-workbench

This repo is a **Claude Code plugin marketplace** for 2조. It ships team skills to every
member's terminal via `/plugin marketplace add` — there is no install script and nothing
here should ever write into a user's `~/.claude`.

## Layout

| Path | Purpose |
| :--- | :--- |
| `.claude-plugin/marketplace.json` | Marketplace manifest. Lists the plugins this repo serves. |
| `plugins/team2/.claude-plugin/plugin.json` | Plugin manifest. Bump `version` on every content change. |
| `plugins/team2/skills/<name>/SKILL.md` | One team skill per directory. Directory name must equal frontmatter `name`. |
| `plugins/team2/agents/<name>.md` | One subagent per file. Filename stem must equal frontmatter `name`. |
| `plugins/team2/assets/<topic>/` | Images, CSS, and other files a skill or agent references. Paths are documented relative to the plugin root — never absolute. |
| `work/` | Team deliverables — `research/`, `analysis/`, `deliverables/`, `meetings/`. See `work/README.md`. |
| `.githooks/pre-push` | Blocks direct pushes to `main`. Enabled per clone with `git config core.hooksPath .githooks`. |
| `team/members.txt` | Team GitHub usernames, one per line. |
| `scripts/sync-members.sh` | Idempotent collaborator invites driven by `members.txt`. |
| `docs/` | Onboarding and contribution guides, written for teammates to follow. |

## Working in this repo

Four people work here from their own terminals, so `main` moves only through pull requests.
GitHub's branch protection is unavailable on this plan, so the `pre-push` hook is the guard —
never suggest bypassing it casually, and never commit directly to `main`.

Start every task from a fresh `main`:

```bash
git switch main && git pull
git switch -c <research|analysis|deliv|notes|skill>-<topic>
```

One file has one owner. Before editing a file someone else created, say so in the PR rather
than silently rewriting it — that is how this team avoids conflicts, not by locking.

Any number written into `work/` carries a `[1차]` / `[2차]` / `[추정]` / `unknown` label with it.
An unlabeled number is an incomplete deliverable, not a stylistic choice.

## Rules

- **Skill frontmatter `description` is the trigger.** Write it in Korean and state *when to use
  the skill*, not what it is. A description that only names the topic will not fire.
- **Directory name must match `name`** in the frontmatter, or the skill will not load.
- Bump `version` in `plugin.json` whenever skills change — teammates pull updates by version.
- Never add machine-specific absolute paths to a skill. Teammates run macOS and Windows.
  Use an env var with a documented fallback, and degrade gracefully when the path is missing.
- Keep skills short. They are checklists, not manuals. Agents may be longer — they carry a
  persona, so the detail is the point.
- Asset filenames stay ASCII. Korean filenames normalize differently on macOS and Windows and
  break for half the team.
- The four `investor-*` agents embed real account figures from teammates. Keep this repo private
  and do not copy those tables into anything public.

## Language

- Code, commit messages, branch names, this file: **English**
- Skills, `docs/`, README, anything a teammate reads and follows: **Korean**
- `[1차]` / `[2차]` / `[추정]` / `unknown` are literal tokens. Never translate them.

## Verifying a change

Register the local clone as a marketplace and restart Claude Code:

```
/plugin marketplace add ./team2-workbench
```

Confirm the skill loads before opening a PR. Do not rely on the manifest being well-formed —
a malformed `marketplace.json` fails silently for every teammate at once.
