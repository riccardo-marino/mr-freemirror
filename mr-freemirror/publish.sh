#!/bin/sh
# MR FreeMirror for Freenet • Autore: Riccardo Marino · Laboratorio: SenzaDistanza.it • GPL-2.0-or-later
# Use with a dedicated local-mode Freenet node. Never bundle the signing key.
set -eu
umask 077
if [ "$#" -ne 4 ]; then
 echo "Usage: sh publish.sh publish|update KEY PORT index.html|--wp" >&2
 exit 2
fi
case "$1" in publish|update) ;; *) exit 2;; esac
case "$2" in ''|-*|*[!a-zA-Z0-9_-]*) exit 2;; esac
case "$3" in ''|*[!0-9]*) exit 2;; esac
unset FREENET_NODE_URL
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
if [ "$4" = "--wp" ]; then
 wp freemirror export > "$temp/index.html"
else
 cp -- "$4" "$temp/index.html"
fi
grep -q '^<!doctype html>' "$temp/index.html"
grep -q '<article>' "$temp/index.html"
grep -q '</body></html>' "$temp/index.html"
fdev --address 127.0.0.1 --port "$3" website "$1" "$temp" --key "$2" --timeout 40
