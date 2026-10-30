#!/bin/sh
# First-party CT194 argv recorder. Does not invoke a JVM or interpret properties.
set -eu
case "${CT194_MODE:-}" in
    once|relaunch) ;;
    *) exit 74 ;;
esac
capture=${CT194_CAPTURE:?owned capture directory required}
if [ ! -e "$capture/first.argv" ]; then
    (set -C; printf '%s\000' "$@" > "$capture/first.argv") || exit 75
    if [ "$CT194_MODE" = relaunch ]; then exit 10; fi
    exit 0
fi
if [ "$CT194_MODE" = relaunch ] && [ ! -e "$capture/second.argv" ]; then
    (set -C; printf '%s\000' "$@" > "$capture/second.argv") || exit 75
    exit 0
fi
exit 76
