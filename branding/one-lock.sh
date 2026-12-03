#!/bin/sh
# Keep authentication and input grabs in xsecurelock.
set -eu
export XSECURELOCK_BACKGROUND_COLOR='#202038'
export XSECURELOCK_AUTH_BACKGROUND_COLOR='#252442'
export XSECURELOCK_AUTH_FOREGROUND_COLOR='#f4f4ff'
export XSECURELOCK_AUTH_WARNING_COLOR='#ff9fba'
export XSECURELOCK_FONT='Inter-17'
export XSECURELOCK_DISCARD_FIRST_KEYPRESS=1
if command -v mpv >/dev/null && [ -r /usr/share/oneos/lock.png ]; then
    export XSECURELOCK_SAVER=saver_mpv
    export XSECURELOCK_IMAGE_DURATION_SECONDS=inf
    export XSECURELOCK_VIDEOS_FLAGS='--no-config --vo=x11 --hwdec=no --panscan=1.0'
    case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in
        es*) export XSECURELOCK_LIST_VIDEOS_COMMAND='printf "%s\n" /usr/share/oneos/lock-es.png' ;;
        *) export XSECURELOCK_LIST_VIDEOS_COMMAND='printf "%s\n" /usr/share/oneos/lock.png' ;;
    esac
fi
exec xsecurelock
