#!/usr/bin/env bash
# Лист V1/V2: одинаковые смысловые кадры рядом. scripts/compare_v1_v2.sh V1.mp4 V2_clean.mp4 out.png
set -euo pipefail
V1=$1; V2=$2; OUT=$3; T=$(mktemp -d)
pairs="лица:34.7:22.5 кисти:14:12.5 семья:38:35.2 чай:74:67.0 финал:84:97.0"
i=0; inputs=""
for p in $pairs; do
  IFS=: read -r name a b <<< "$p"
  ffmpeg -v error -y -ss "$a" -i "$V1" -frames:v 1 -vf "scale=432:768,drawtext=text='V1 $name':x=14:y=14:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.6" "$T/a$i.png"
  ffmpeg -v error -y -ss "$b" -i "$V2" -frames:v 1 -vf "scale=432:768,drawtext=text='V2 $name':x=14:y=14:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.6" "$T/b$i.png"
  ffmpeg -v error -y -i "$T/a$i.png" -i "$T/b$i.png" -filter_complex "hstack=2" "$T/p$i.png"
  inputs="$inputs -i $T/p$i.png"; i=$((i+1))
done
ffmpeg -v error -y $inputs -filter_complex "[0][1][2][3][4]hstack=5" "$OUT"
rm -rf "$T"; echo "$OUT"
