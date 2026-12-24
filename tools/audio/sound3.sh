#!/bin/zsh
# Puts the new lines where they are said. usage: sound3.sh <folder with the cut takes> <public/assets/snd>
# a, b: the two in the car, close and dry with a little of the cabin. c, f4 to f6: outside, no walls. f1 to f3, t1: a small tape recorder. r: the radio.
set -e; I=${1:?where the takes are}; O=${2:?where public/assets/snd is}; J=()
quiet() { case $1 in a59|a61|a68|a69|a70|a71|a72|a73|a74|b17|b18|b19|b29|b34|b38|b39|b40|b43|b44|b45|c3|f5) echo -23;; a25|a32|a35|a60|b20) echo -18;; *) echo -20;; esac }
car="highpass=f=75,lowpass=f=15000,equalizer=f=240:t=q:w=1:g=1.2,aecho=0.92:0.5:7|13:0.12|0.06"; out="highpass=f=80,lowpass=f=14000"
tape="highpass=f=190,lowpass=f=6200,equalizer=f=1900:t=q:w=1.1:g=3,acompressor=threshold=-24dB:ratio=3.5:attack=6:release=140,vibrato=f=5.3:d=0.012,vibrato=f=0.7:d=0.05,asoftclip=type=tanh:threshold=0.75"
one() { n=$1; f=$I/$n.wav; l=$(quiet $n); case $n in
  f1|f2|f3|t1) ffmpeg -v error -y -i $f -f lavfi -i "anoisesrc=c=pink:a=0.010:r=48000,highpass=f=900,lowpass=f=6500" -filter_complex "[0:a]aresample=48000,$tape,loudnorm=I=-20:TP=-3[v];[v][1:a]amix=inputs=2:duration=first:normalize=0,afade=t=in:d=0.03" -ac 1 -ar 48000 -b:a 80k $O/say_$n.mp3;;
  r*) ffmpeg -v error -y -i $f -af "highpass=f=320,highpass=f=280,lowpass=f=3100,lowpass=f=3600,acompressor=threshold=-26dB:ratio=6:attack=3:release=90,loudnorm=I=-19:TP=-3" -ac 1 -ar 32000 -b:a 64k $O/say_$n.mp3;;
  c*|f*) ffmpeg -v error -y -i $f -af "$out,loudnorm=I=$l:TP=-3" -ac 1 -ar 48000 -b:a 96k $O/say_$n.mp3;;
  *) ffmpeg -v error -y -i $f -af "$car,loudnorm=I=$l:TP=-3" -ac 1 -ar 48000 -b:a 96k $O/say_$n.mp3;; esac }
for f in $I/*.wav; do one ${f:t:r} & J+=1; if (( ${#J} % 6 == 0 )); then wait; fi; done; wait
ls -la $O/say_*.mp3 | awk '{s+=$5} END {print NR" files, "s/1000" kB"}'
