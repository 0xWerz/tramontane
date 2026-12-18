#!/bin/bash
# The plain driving video: a full-quality file for any device, and one under 20 MB made from the untouched picture with the newer HEVC format.
set -e; cd "$(dirname "$0")/../.."; D=art/site/drive; S="${1:-42}"; F=$(echo "$S - 0.6" | bc); A=$(echo "$S - 1.5" | bc); KB=$(echo "(19500000 * 8 / $S - 168000) / 1000" | bc)
SND="atrim=start=0.095,asetpts=PTS-STARTPTS,apad=pad_dur=0.2,afade=t=in:d=0.3,afade=t=out:st=$A:d=1.4,loudnorm=I=-16:TP=-1.5:LRA=11"; PIC="fade=t=in:d=0.3,fade=t=out:st=$F:d=0.5"; COL=(-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -t "$S")
ffmpeg -hide_banner -loglevel error -y -i $D/picture.mp4 -i $D/sound.webm -filter_complex "[0:v]${PIC}[v];[1:a]${SND}[a]" -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 20 -maxrate 20M -bufsize 40M -profile:v high -pix_fmt yuv420p "${COL[@]}" -c:a aac -b:a 160k -ar 48000 -movflags +faststart video/tramontane-driving.mp4
X="bitrate=$KB:vbv-maxrate=12000:vbv-bufsize=18000:aq-mode=3:rc-lookahead=50:bframes=8:keyint=300:stats=$D/pass:log-level=error:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited"
ffmpeg -hide_banner -loglevel error -y -i $D/picture.mp4 -vf "${PIC},format=yuv420p10le" -an -c:v libx265 -preset medium -x265-params "$X:pass=1" "${COL[@]}" -f null /dev/null
ffmpeg -hide_banner -loglevel error -y -i $D/picture.mp4 -i video/tramontane-driving.mp4 -filter_complex "[0:v]${PIC},format=yuv420p10le[v]" -map "[v]" -map 1:a -c:v libx265 -preset medium -x265-params "$X:pass=2" -tag:v hvc1 "${COL[@]}" -c:a copy -movflags +faststart video/tramontane-driving-20mb.mp4
ls -la video
