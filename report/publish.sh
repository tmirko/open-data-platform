#!/usr/bin/env bash
# Build the report on a report data export and force-push the static build to a remote's gh-pages branch.
# Usage: publish.sh <report_data.parquet> [remote name or URL, default origin]
set -euo pipefail

if [[ ! -f $1 ]]; then
    echo "No report data export at $1; materialize report_data first." >&2
    exit 1
fi
export EVIDENCE_VAR__report_data=$(realpath "$1")
remote=${2:-origin}
url=$(git remote get-url "$remote" 2>/dev/null || realpath -e "$remote" 2>/dev/null || echo "$remote")

cd "$(dirname "$0")"
# Evidence copies its output over build/ without clearing it, so stale files would be published too.
rm -rf build
npm run sources
npm run build
# Without it, GitHub Pages' Jekyll drops the _app directory holding the report's code.
touch build/.nojekyll

# gh-pages holds only the latest build, so it is a fresh single commit each time.
git -C build init -q -b gh-pages
git -C build add -A
git -C build commit -q -m "Publish report"
git -C build push -q -f "$url" gh-pages
rm -rf build/.git
