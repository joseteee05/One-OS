#!/bin/sh
# The polkit action points at this exact executable.
exec /usr/bin/python3 -I /usr/lib/oneos/one_updates.py "$@"
