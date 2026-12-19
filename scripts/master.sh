#!/usr/bin/env bash
# Финальная сборка: видео (render_all) + микс (audio.py) → MP4 по спецификации.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p out out/stems
enc() { # $1 видео-исходник, $2 выход
  ffmpeg -y -v error -i "$1" -i build/audio/mix.wav -map 0:v:0 -map 1:a:0 \
    -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
    -r 24 -fps_mode cfr -g 48 -c:a aac -b:a 256k -ar 48000 -ac 2 \
    -movflags +faststart -shortest "$2"
}
enc build/out/master_subs.mp4  out/Sakinah-Day-Toy-KG.mp4
enc build/out/master_clean.mp4 out/Sakinah-Day-Toy-KG_clean.mp4
for s in speech music sfx; do cp build/audio/${s}_stem.wav out/stems/; done
python3 scripts/make_srt.py out/Sakinah-Day-Toy-KG.srt
python3 scripts/cover.py out/Sakinah-Day-Toy-KG_cover.png
