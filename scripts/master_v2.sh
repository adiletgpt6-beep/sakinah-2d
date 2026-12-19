#!/usr/bin/env bash
# V2: видео (render_v2.py) + микс (audio_v2.py) → MP4 по спецификации.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p out/v2 out/v2/stems
enc() {
  ffmpeg -y -v error -i "$1" -i build/audio_v2/mix.wav -map 0:v:0 -map 1:a:0 \
    -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
    -r 24 -fps_mode cfr -g 48 -c:a aac -b:a 256k -ar 48000 -ac 2 \
    -movflags +faststart -shortest "$2"
}
enc build/out_v2/master_subs.mp4  out/v2/Sakinah-Day-Toy-KG-V2.mp4
enc build/out_v2/master_clean.mp4 out/v2/Sakinah-Day-Toy-KG-V2_clean.mp4
for s in speech music sfx; do cp build/audio_v2/${s}_stem.wav out/v2/stems/; done
python3 scripts/make_srt_v2.py out/v2/Sakinah-Day-Toy-KG-V2.srt
python3 scripts/cover_v2.py out/v2/Sakinah-Day-Toy-KG-V2_cover.png
