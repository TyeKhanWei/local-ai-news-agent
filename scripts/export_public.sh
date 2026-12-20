#!/bin/bash
# Makes the public copy of this repository: every commit, minus the private files.
# Usage: scripts/export_public.sh <new folder>
#
# - CLAUDE.md, ROADMAP.md and .claude/ are removed from every commit, not only the
#   last one, so no old version of them can be read.
# - Every commit's author and committer address becomes the GitHub noreply address.
# - Commit times stay the same moments but are stored in UTC, so no time zone shows.
#
# Only committed work is copied. The same history always gives the same copy, so a
# later export of new work adds commits on top and goes up with an ordinary push.
set -euo pipefail

target="${1:?Usage: scripts/export_public.sh <new folder>}"
if [ -e "$target" ]; then
    echo "$target already exists: remove it or choose another folder." >&2
    exit 1
fi
project="$(cd "$(dirname "$0")/.." && pwd)"
private_paths="CLAUDE.md ROADMAP.md .claude"
address="157501359+TyeKhanWei@users.noreply.github.com"

git clone --quiet --no-local --single-branch --branch main "$project" "$target"
cd "$target"
git remote remove origin
FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch --force --prune-empty \
    --index-filter "git rm -r --cached --quiet --ignore-unmatch $private_paths" \
    --env-filter "
        export GIT_AUTHOR_EMAIL='$address' GIT_COMMITTER_EMAIL='$address'
        export GIT_AUTHOR_DATE=\"\${GIT_AUTHOR_DATE% *} +0000\"
        export GIT_COMMITTER_DATE=\"\${GIT_COMMITTER_DATE% *} +0000\"
    " -- main >/dev/null
# Drop the backup of the old commits, so the copy holds no trace of them.
git update-ref -d refs/original/refs/heads/main
git reflog expire --expire=now --all
git gc --quiet --prune=now
git config user.email "$address"
echo "Public copy in $target: $(git rev-list --count main) commits, $(git ls-files | wc -l | tr -d ' ') files."
