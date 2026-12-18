#!/usr/bin/env bash
# Prints next release version (SemVer):
#   no tags yet                  -> 1.0.0
#   commits since last tag:
#     feat! / BREAKING CHANGE    -> major
#     feat                       -> minor
#     anything else              -> patch
#   no commits since last tag    -> current version
set -e

LAST_TAG=$(git describe --tags --abbrev=0 2>/dev/null || true)

if [ -z "$LAST_TAG" ]; then
    echo "1.0.0"
    exit 0
fi

CURRENT=${LAST_TAG#v}
IFS='.' read -r MAJOR MINOR PATCH <<< "$CURRENT"

COMMITS=$(git log "${LAST_TAG}..HEAD" --pretty=%B || true)

if [ -z "$COMMITS" ]; then
    echo "$CURRENT"
    exit 0
fi

if echo "$COMMITS" | grep -qE '^feat!|^fix!|BREAKING CHANGE'; then
    MAJOR=$((MAJOR + 1)); MINOR=0; PATCH=0
elif echo "$COMMITS" | grep -qE '^feat'; then
    MINOR=$((MINOR + 1)); PATCH=0
else
    PATCH=$((PATCH + 1))
fi

echo "${MAJOR}.${MINOR}.${PATCH}"
