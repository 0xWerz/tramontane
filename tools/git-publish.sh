#!/bin/bash
# Makes the project cloneable from the website itself: git clone https://tramontane.werz.xyz/
# Git can read a repository from plain files on a web server. This keeps a bare copy of what is committed in .publish/, and copies its files into dist/, next to the game.
# Nothing is ever taken away from dist/: a clone only reads the files the current refs point to, so old ones do no harm.
# Clone it from the site with: git clone https://tramontane.werz.xyz/   (or from GitHub: https://github.com/0xWerz/tramontane)
set -e
cd "$(dirname "$0")/.."
W=.publish/loose.git
if [ ! -d "$W" ]; then
  git init -q --bare "$W"
  git -C "$W" config gc.auto 0                    # never repack: dist/ keeps whatever was copied there
  git -C "$W" config receive.unpackLimit 1000000  # every object arrives as its own file, each well under the host's 25 MiB limit
fi
git -C "$W" config maintenance.auto false && git -C "$W" config receive.autogc false   # newer versions of git tidy up after a push whatever gc.auto says
# Every object is a plain file, so a clone never asks for something that is not there. Git's built-in HTTP library on macOS loses its place when
# the site answers "not found" partway through a clone over HTTP/2, which the usual packed layout makes it do; this layout avoids that altogether.
git push -q --force "$W" HEAD:refs/heads/main
git -C "$W" symbolic-ref HEAD refs/heads/main
mkdir -p "$W/objects/info"; : > "$W/objects/info/http-alternates"; : > "$W/objects/info/alternates"   # there are none, and saying so beats a "not found"
git -C "$W" update-server-info
mkdir -p dist
cp "$W/HEAD" dist/HEAD
rsync -a "$W/info" "$W/objects" dist/
big=$(find dist/objects -type f -size +25M | head -1); if [ -n "$big" ]; then echo "too big for the host: $big"; exit 1; fi
echo "repository copied into dist/: $(git rev-parse --short HEAD), $(du -sh dist/objects | cut -f1)"
