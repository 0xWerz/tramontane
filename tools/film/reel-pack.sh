#!/bin/bash
# Joins picture and sound into two files: one for quality, one small enough for any chat app.
set -e; cd "$(dirname "$0")/../.."; R=art/site/reel; O=video; mkdir -p "$O"
SND="atrim=start=0.095,asetpts=PTS-STARTPTS,apad=pad_dur=0.2,afade=t=in:d=0.5,afade=t=out:st=37.6:d=1.9,loudnorm=I=-16:TP=-1.5:LRA=11"; PIC="fade=t=in:d=0.5,fade=t=out:st=38.7:d=0.8"
ENDS=(-color_primaries bt709 -color_trc bt709 -colorspace bt709 -pix_fmt yuv420p -movflags +faststart -t 39.5)
ffmpeg -hide_banner -loglevel error -y -i "$R/picture.mp4" -i "$R/sound.webm" -filter_complex "[0:v]${PIC}[v];[1:a]${SND}[a]" -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 20 -maxrate 14M -bufsize 28M -profile:v high "${ENDS[@]}" -c:a aac -b:a 192k -ar 48000 "$O/tramontane-drive.mp4"
ffmpeg -hide_banner -loglevel error -y -i "$R/picture.mp4" -i "$R/sound.webm" -filter_complex "[0:v]${PIC},fps=30,scale=1280:720:flags=lanczos[v];[1:a]${SND}[a]" -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 23 -maxrate 2900k -bufsize 5800k -profile:v high "${ENDS[@]}" -c:a aac -b:a 128k -ar 48000 "$O/tramontane-drive-small.mp4"
