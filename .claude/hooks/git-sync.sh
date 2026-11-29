#!/usr/bin/env bash
# SessionStart hook: keep the local repo in sync with GitHub, and show handoff messages.
# - Always fetches origin.
# - On a clean `main`: fast-forwards automatically (never creates merges/conflicts).
# - Otherwise: only reports what is new, never touches the working tree.
# - Handoff: lists the open items of docs/handoff/to-<me>.md, read from the working tree, origin/main
#   and the teammate's pushed branches (origin/a/* or origin/b/*), so messages arrive even before a PR is merged.
#   "me" comes from CLAUDE.local.md (Person A = fares, Person B = idriss).

cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/../..}" 2>/dev/null || exit 0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0

json_escape() { sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' -e 's/\t/ /g' | awk '{printf "%s\\n", $0}'; }

MSG=""
add() { MSG="${MSG:+$MSG
}$1"; }

emit() {
  [ -z "$MSG" ] && exit 0
  local m; m=$(printf '%s' "$MSG" | json_escape)
  printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$m" "$m"
  exit 0
}

# ---------- handoff messages ----------
handoff() {
  local me other f refs
  [ -f CLAUDE.local.md ] || return 0
  # Only the "I am ..." line counts: the file also names the teammate ("My teammate Fares (Person A)").
  if grep -q "^I am .*Person A" CLAUDE.local.md; then me=fares; other=b
  elif grep -q "^I am .*Person B" CLAUDE.local.md; then me=idriss; other=a
  else return 0; fi
  f="docs/handoff/to-$me.md"
  refs="origin/main $(git for-each-ref --format='%(refname:short)' "refs/remotes/origin/$other/" 2>/dev/null)"
  # Every version of the file we can see; an item is open only if no version marks it [x].
  local open
  open=$( { [ -f "$f" ] && cat "$f"; for r in $refs; do git show "$r:$f" 2>/dev/null; echo; done; } | awk '
    /^- \[[ xX]\] \*\*[A-Z][0-9]+\*\*/ {
      id = $0; sub(/^- \[[ xX]\] \*\*/, "", id); sub(/\*\*.*/, "", id)
      if ($0 ~ /^- \[[xX]\]/) { done[id] = 1; cur = ""; next }
      if (id in text) { cur = ""; next }
      text[id] = $0; order[++n] = id; cur = id; next
    }
    /^  / && cur != "" { text[cur] = text[cur] "\n" $0; next }
    { cur = "" }
    END { for (i = 1; i <= n; i++) if (!(order[i] in done)) print text[order[i]] }')
  if [ -n "$open" ]; then
    add "handoff: open messages for you in $f (from your teammate):
$open
Tell the user about them. When one is handled, mark it [x] in $f with '-> done <date>: note', then commit + push."
  fi
}

# ---------- git sync ----------
TO=""; command -v timeout >/dev/null 2>&1 && TO="timeout 20"
if ! $TO git fetch --quiet --prune origin 2>/dev/null; then
  add "git-sync: could not reach GitHub (offline?). Working on the local copy — run 'git pull' later."
  handoff; emit
fi

branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null)
if ! git rev-parse --verify --quiet origin/main >/dev/null; then handoff; emit; fi
behind=$(git rev-list --count HEAD..origin/main 2>/dev/null || echo 0)
dirty=$(git status --porcelain --untracked-files=no 2>/dev/null)
log=$(git log --format='  - %h %an: %s' HEAD..origin/main 2>/dev/null | head -10)

if [ "$branch" = "main" ]; then
  ahead=$(git rev-list --count origin/main..HEAD 2>/dev/null || echo 0)
  if [ "$behind" -eq 0 ]; then
    [ "$ahead" -gt 0 ] && add "git-sync: main is up to date, but you have $ahead local commit(s) not pushed yet — run 'git push'."
  elif [ -z "$dirty" ] && git merge --ff-only --quiet origin/main >/dev/null 2>&1; then
    add "git-sync: pulled $behind new commit(s) from GitHub into main:
$log"
  else
    add "git-sync: main has $behind new commit(s) on GitHub but was NOT pulled (uncommitted changes or diverged history). Commit or stash your work, then run 'git pull'.
$log"
  fi
else
  # On a feature branch: report only.
  if [ "$behind" -gt 0 ]; then
    add "git-sync: you are on '$branch'. main has $behind commit(s) not in your branch:
$log
To bring them in: git merge origin/main"
  fi
  if up=$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null); then
    ub=$(git rev-list --count HEAD.."$up" 2>/dev/null || echo 0)
    [ "$ub" -gt 0 ] && add "git-sync: '$up' has $ub new commit(s) — run 'git pull'."
  fi
fi

handoff
emit
