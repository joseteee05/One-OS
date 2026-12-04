#!/bin/sh
# Keep authentication and input grabs in xsecurelock.
set -eu
export XSECURELOCK_BACKGROUND_COLOR='#102557'
export XSECURELOCK_AUTH_BACKGROUND_COLOR='#142a61'
export XSECURELOCK_AUTH_FOREGROUND_COLOR='#f4f8ff'
export XSECURELOCK_AUTH_WARNING_COLOR='#ffa9bc'
export XSECURELOCK_FONT='Inter-19'
export XSECURELOCK_SHOW_DATETIME=1
export XSECURELOCK_SHOW_HOSTNAME=0
export XSECURELOCK_DISCARD_FIRST_KEYPRESS=1
if command -v mpv >/dev/null && [ -r /usr/share/oneos/lock.png ]; then
    export XSECURELOCK_SAVER=saver_mpv
    export XSECURELOCK_IMAGE_DURATION_SECONDS=inf
    export XSECURELOCK_VIDEOS_FLAGS='--no-config --vo=x11 --hwdec=no --panscan=1.0'
    case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in
        ca*) export XSECURELOCK_LIST_VIDEOS_COMMAND='printf "%s\n" /usr/share/oneos/lock-ca.png' ;;
        es*) export XSECURELOCK_LIST_VIDEOS_COMMAND='printf "%s\n" /usr/share/oneos/lock-es.png' ;;
        *) export XSECURELOCK_LIST_VIDEOS_COMMAND='printf "%s\n" /usr/share/oneos/lock.png' ;;
    esac
fi
exec xsecurelock
