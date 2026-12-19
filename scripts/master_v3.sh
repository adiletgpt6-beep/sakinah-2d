#!/usr/bin/env bash
# V3: видео (render_v3.py) + микс (audio_v3.py) → MP4 по спецификации; SRT; короткая версия; лёгкая копия.
set -euo pipefail
cd "$(dirname "$0")/.."
O=out/v3; B=build/out_v3; A=build/audio_v3/mix.wav
mkdir -p $O $O/stems
enc() {  # $1 видео, $2 выход, $3 crf
  ffmpeg -y -v error -i "$1" -i $A -map 0:v:0 -map 1:a:0 \
    -c:v libx264 -preset slow -crf "${3:-17}" -profile:v high -pix_fmt yuv420p \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
    -r 24 -fps_mode cfr -g 48 -c:a aac -b:a 256k -ar 48000 -ac 2 \
    -movflags +faststart -shortest "$2"
}
enc $B/master_subs.mp4  $O/Sakinah-Day-KG-V3.mp4
enc $B/master_clean.mp4 $O/Sakinah-Day-KG-V3-clean.mp4
for s in speech music sfx; do cp build/audio_v3/${s}_stem.wav $O/stems/; done
python3 scripts/make_srt_v3.py $O/Sakinah-Day-KG-V3.srt
python3 scripts/short_v3.py $O/Sakinah-Day-KG-V3.mp4 $O/Sakinah-Day-KG-V3-short.mp4
python3 scripts/cover_v3.py $O/Sakinah-Day-KG-V3-cover.png
# лёгкая копия < 30 000 000 байт
ffmpeg -y -v error -i $O/Sakinah-Day-KG-V3.mp4 -c:v libx264 -preset slow -b:v 1500k -maxrate 1800k -bufsize 3600k -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 128k -ar 48000 -ac 2 -movflags +faststart $O/Sakinah-Day-KG-V3-light.mp4
ls -l $O
