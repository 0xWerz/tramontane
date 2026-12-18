#!/bin/zsh
# Turns the rendered frames into the files the page loads. Short keyframe gaps make the film quick to scrub in both directions.
set -e; cd "${0:a:h}/../.."; O=public/site; A=art/site; X=(-c:v libx264 -preset slow -pix_fmt yuv420p -bf 0 -movflags +faststart -an -color_primaries bt709 -color_trc bt709 -colorspace bt709); Q=(-hide_banner -loglevel error -y)
ffmpeg $Q -framerate 25 -i $A/film-wide/%04d.jpg -vf scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv $X -crf 24 -g 5 -keyint_min 5 -sc_threshold 0 $O/film-wide.mp4
ffmpeg $Q -framerate 25 -i $A/film-wide/%04d.jpg -vf scale=2560:1440:flags=lanczos:out_color_matrix=bt709:out_range=tv $X -crf 26 -g 5 -keyint_min 5 -sc_threshold 0 $O/film-wide-2k.mp4
ffmpeg $Q -framerate 25 -i $A/film-tall/%04d.jpg -vf scale=810:1440:flags=lanczos:out_color_matrix=bt709:out_range=tv $X -crf 25 -g 5 -keyint_min 5 -sc_threshold 0 $O/film-tall.mp4
ffmpeg $Q -framerate 25 -i $A/lap/%04d.jpg -vf scale=1120:630:flags=lanczos:out_color_matrix=bt709:out_range=tv $X -crf 27 -g 4 -keyint_min 4 -sc_threshold 0 $O/lap.mp4
loop() { ffmpeg $Q -framerate 25 -start_number 150 -i ${1}/%04d.jpg -framerate 25 -i ${1}/%04d.jpg -filter_complex "[0]trim=end_frame=25,setpts=PTS-STARTPTS,fps=25,settb=1/25[a];[1]trim=end_frame=150,setpts=PTS-STARTPTS,fps=25,settb=1/25[b];[a][b]xfade=transition=fade:duration=0.96:offset=0,scale=${3}:flags=lanczos:out_color_matrix=bt709:out_range=tv" $X -crf ${4} $O/${2}.mp4; }
loop $A/film-wide-idle idle-wide 1920:1080 24; loop $A/film-wide-idle idle-wide-2k 2560:1440 25; loop $A/end end-wide-2k 2560:1440 25; loop $A/film-tall-idle idle-tall 810:1440 25; loop $A/end end-wide 1920:1080 24; loop $A/endtall end-tall 810:1440 25
magick $A/film-wide-idle/0000.jpg -resize 1920x -quality 84 $O/idle-wide.jpg; magick $A/film-tall-idle/0000.jpg -resize 810x -quality 82 $O/idle-tall.jpg; magick $A/end/0000.jpg -resize 1920x -quality 82 $O/end-wide.jpg; magick $A/endtall/0000.jpg -resize 810x -quality 80 $O/end-tall.jpg; magick $A/stills/0.jpg -quality 84 $O/rear.jpg; magick $A/lap/0244.jpg -resize 1120x -quality 82 $O/lap.jpg
# the car from above, cut out: 48 angles on one sheet
node tools/film/sheet.mjs

