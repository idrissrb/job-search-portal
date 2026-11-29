#!/usr/bin/env bash
# SessionStart hook: keep the local repo in sync with GitHub.
# - Always fetches origin.
# - On a clean `main`: fast-forwards automatically (never creates merges/conflicts).
# - Otherwise: only reports what is new, never touches the working tree.

cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/../..}" 2>/dev/null || exit 0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0

json_escape() { sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' -e 's/\t/ /g' | awk '{printf "%s\\n", $0}'; }

emit() {
  local msg; msg=$(printf '%s' "$1" | json_escape)
  printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$msg" "$msg"
  exit 0
}

TO=""; command -v timeout >/dev/null 2>&1 && TO="timeout 20"
if ! $TO git fetch --quiet --prune origin 2>/dev/null; then
  emit "git-sync: could not reach GitHub (offline?). Working on the local copy — run 'git pull' later."
fi

branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null)
git rev-parse --verify --quiet origin/main >/dev/null || exit 0
behind=$(git rev-list --count HEAD..origin/main 2>/dev/null || echo 0)
dirty=$(git status --porcelain --untracked-files=no 2>/dev/null)
log=$(git log --format='  - %h %an: %s' HEAD..origin/main 2>/dev/null | head -10)

if [ "$branch" = "main" ]; then
  ahead=$(git rev-list --count origin/main..HEAD 2>/dev/null || echo 0)
  if [ "$behind" -eq 0 ]; then
    [ "$ahead" -gt 0 ] && emit "git-sync: main is up to date, but you have $ahead local commit(s) not pushed yet — run 'git push'."
    exit 0
  fi
  if [ -z "$dirty" ] && git merge --ff-only --quiet origin/main >/dev/null 2>&1; then
    emit "git-sync: pulled $behind new commit(s) from GitHub into main:
$log"
  fi
  emit "git-sync: main has $behind new commit(s) on GitHub but was NOT pulled (uncommitted changes or diverged history). Commit or stash your work, then run 'git pull'.
$log"
fi

# On a feature branch: report only.
msg=""
if [ "$behind" -gt 0 ]; then
  msg="git-sync: you are on '$branch'. main has $behind commit(s) not in your branch:
$log
To bring them in: git merge origin/main"
fi
if up=$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null); then
  ub=$(git rev-list --count HEAD.."$up" 2>/dev/null || echo 0)
  [ "$ub" -gt 0 ] && msg="${msg:+$msg
}git-sync: '$up' has $ub new commit(s) — run 'git pull'."
fi
[ -n "$msg" ] && emit "$msg"
exit 0
