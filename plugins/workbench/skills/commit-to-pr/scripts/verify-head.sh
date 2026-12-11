#!/bin/sh
# Confirm the source branch immediately before publishing PR metadata.
set -eu

stop() {
    echo "PR paused: $1" >&2
    exit 1
}

[ "$#" -eq 3 ] || stop "expected remote, branch and full commit ID."
ref=refs/heads/$2
git check-ref-format "$ref" || stop "invalid branch."
url=$(git remote get-url --push --all -- "$1") || stop "unknown push remote."
case "$url" in
    ''|*'
'*) stop "expected one push URL." ;;
esac

# ls-remote can reinterpret a relative push path as a configured remote.
resolved=$(git ls-remote --get-url -- "$url") || stop "could not resolve the push destination."
[ "$resolved" = "$url" ] || stop "ambiguous push destination."

# ls-remote patterns also match ref suffixes. Require the entire record.
live=$(git ls-remote --refs --exit-code -- "$url" "$ref") || {
    case $? in
        2) stop "source branch is missing." ;;
        *) stop "could not query the push destination." ;;
    esac
}
[ "$live" = "$(printf '%s\t%s' "$3" "$ref")" ] || stop "remote head differs from the intended commit."
[ "$(git symbolic-ref -q HEAD)" = "$ref" ] &&
    [ "$(git rev-parse --verify HEAD)" = "$3" ] || stop "local branch or commit changed."
