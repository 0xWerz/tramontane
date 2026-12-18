#!/bin/bash
# The full-size 60 fps video in under 20 MB: HEVC, two passes, made from the untouched picture (not from the already compressed mp4).
# usage: reel-20mb.sh OUT.mp4 [yuv420p|yuv420p10le] [video kbit/s] [work folder]
set -e; cd "$(dirname "$0")/../.."
OUT="$1"; PIX="${2:-yuv420p}"; KB="${3:-3740}"; W="${4:-art/site/reel}"; LOG="$W/pass-$PIX"
VF="fade=t=in:d=0.5,fade=t=out:st=38.7:d=0.8,format=$PIX"
X="bitrate=$KB:vbv-maxrate=12000:vbv-bufsize=18000:aq-mode=3:rc-lookahead=60:bframes=8:keyint=300:stats=$LOG:log-level=error:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited"
COL=(-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -t 39.5)
ffmpeg -hide_banner -loglevel error -y -i art/site/reel/picture.mp4 -vf "$VF" -an -c:v libx265 -preset slow -x265-params "$X:pass=1" "${COL[@]}" -f null /dev/null
ffmpeg -hide_banner -loglevel error -y -i art/site/reel/picture.mp4 -i video/tramontane-drive.mp4 -filter_complex "[0:v]${VF}[v]" -map "[v]" -map 1:a -c:v libx265 -preset slow -x265-params "$X:pass=2" -tag:v hvc1 "${COL[@]}" -c:a copy -movflags +faststart "$OUT"
