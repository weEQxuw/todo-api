#!/usr/bin/env bash
# Usage: make_changelog.sh <since_tag_or_dash> <version>
set -e
SINCE=$1
VERSION=$2

echo "## [v${VERSION}] - $(date +%Y-%m-%d)"
echo ""
if [ -n "$SINCE" ] && [ "$SINCE" != "-" ]; then
    git log "${SINCE}..HEAD" --pretty=format:"- %s (%h)"
else
    git log --pretty=format:"- %s (%h)"
fi
echo ""
