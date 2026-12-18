#!/bin/bash
# Makes the project cloneable from the website itself: git clone https://tramontane.werz.xyz/
# Git can read a repository from plain files on a web server. This keeps a bare copy of what is committed in .publish/, and copies its files into dist/, next to the game.
# Nothing is ever taken away from dist/: a clone only reads the files the current refs point to, so old ones do no harm.
set -e
cd "$(dirname "$0")/.."
W=.publish/repo.git
if [ ! -d "$W" ]; then
  git init -q --bare "$W"
  git -C "$W" config gc.auto 0                    # never repack on its own: dist/ keeps whatever was copied there
  git -C "$W" config receive.unpackLimit 1000000  # later pushes arrive as single files, each well under the host's 25 MiB limit
  NEW=1
fi
git push -q --force "$W" HEAD:refs/heads/main
git -C "$W" symbolic-ref HEAD refs/heads/main
if [ -n "$NEW" ]; then git -C "$W" repack -a -d -q --max-pack-size=20m; fi  # the first copy goes up as a few big files instead of thousands of small ones
git -C "$W" update-server-info
mkdir -p dist
cp "$W/HEAD" dist/HEAD
rsync -a "$W/info" "$W/objects" dist/
big=$(find dist/objects -type f -size +25M | head -1); if [ -n "$big" ]; then echo "too big for the host: $big"; exit 1; fi
echo "repository copied into dist/: $(git rev-parse --short HEAD), $(du -sh dist/objects | cut -f1)"
