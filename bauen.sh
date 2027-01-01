#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir "$tmp/wpprint-1.0.0"
cp -R debian nautilus src wpprint "$tmp/wpprint-1.0.0/"
(cd "$tmp/wpprint-1.0.0" && dpkg-buildpackage -us -uc -A)
deb=wpprint_1.0.0_all.deb
install -m 644 "$tmp/$deb" "./$deb"
sha256sum "$deb" > "$deb.sha256"
