#!/usr/bin/env bash
# Build the report on a report data export and force-push the static build to a remote's gh-pages branch.
# Usage: publish.sh <report_data.parquet> [remote name or URL, default origin]
set -euo pipefail

if [[ ! -f $1 ]]; then
    echo "No report data export at $1; materialize report_data first." >&2
    exit 1
fi
export EVIDENCE_VAR__report_data=$(realpath "$1")
build=$(dirname "$0")/build

# Evidence copies its output over build/ without clearing it, so stale files would be published too.
rm -rf "$build"
(cd "$(dirname "$0")" && npm run sources && npm run build)
# Without it, GitHub Pages' Jekyll drops the _app directory holding the report's code.
touch "$build/.nojekyll"

# gh-pages holds only the latest build: a parentless commit made through a throwaway index, so the
# working tree is untouched, and pushed with this repo's own remote config (push URL, relative paths).
# Outside a repo (the Dagster image has no .git), a throwaway one holds the commit; pass a remote URL there.
if ! git rev-parse --git-dir >/dev/null 2>&1; then
    export GIT_DIR=$(mktemp -d)
    git init -q --bare
fi
export GIT_INDEX_FILE=$(mktemp -d)/index
git --work-tree="$build" add -A -f
commit=$(git commit-tree "$(git write-tree)" -m "Publish report")
git push -q -f "${2:-origin}" "$commit:refs/heads/gh-pages"
