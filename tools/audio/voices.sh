#!/bin/zsh
# Puts the spoken lines where they are said: the two in the car close and dry with a little of the cabin, the announcer through a small loudspeaker. usage: voices.sh <folder with the cut takes> <public/assets/snd>
set -e; I=${1:?where the takes are}; O=${2:?where public/assets/snd is}
for f in $I/[ab]*.wav; do n=${f:t:r}; ffmpeg -v error -y -i $f -af "highpass=f=75,lowpass=f=15000,equalizer=f=240:t=q:w=1:g=1.2,aecho=0.92:0.5:7|13:0.12|0.06,loudnorm=I=-20:TP=-3" -ac 1 -ar 48000 -b:a 96k $O/say_$n.mp3 & done
ffmpeg -v error -y -i $I/radio0.wav -af "highpass=f=320,highpass=f=280,lowpass=f=3100,lowpass=f=3600,acompressor=threshold=-26dB:ratio=6:attack=3:release=90,loudnorm=I=-19:TP=-3" -ac 1 -ar 32000 -b:a 64k $O/say_radio0.mp3 &
wait; ls -la $O/say_* | awk '{s+=$5; print $5,$9} END {print s/1000" kB"}'
