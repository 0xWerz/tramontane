#!/bin/zsh
# from nothing to game data, for one person: dressed, seated, painted, written
cd /Volumes/External/code/tmp/new-claude/people
export BLENDER_USER_RESOURCES=/Volumes/External/code/tmp/new-claude/people/blender
B=/Applications/Blender.app/Contents/MacOS/Blender
[ "$2" = all ] && nice -n 5 $B -b --python build.py -- $1 > build-$1.log 2>&1 && nice -n 5 $B -b $1.blend --python seat.py -- $1 - > seat-$1.log 2>&1
nice -n 5 $B -b $1-seated.blend --python out.py -- $1 > out-$1.log 2>&1
grep -A8 Traceback out-$1.log | cut -c1-200; grep DONE out-$1.log
