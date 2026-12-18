#!/bin/zsh
# Four standard views of the current build on one sheet: look.sh name
cd "${0:a:h}/.."; OUT=${1:-sheet}; for a in "chase at=1220&auto=.6&hud0=1" "front at=1220&hud0=1&eye=2.6,.95,4.6&look=0,.45,.3&fov=.6" "rear at=1575&hud0=1&eye=-2.3,.9,-4.6&look=.1,.45,-.3&fov=.6" "cockpit at=1220&auto=.6&view=3&hud0=1"; do set -- ${=a}; node tools/shot.mjs art/shots/n-$1.png "$2" 4 | head -2; done; magick montage art/shots/n-chase.png art/shots/n-front.png art/shots/n-rear.png art/shots/n-cockpit.png -tile 2x -geometry 1000x+4+4 art/shots/$OUT.jpg
