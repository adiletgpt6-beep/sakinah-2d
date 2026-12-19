#!/usr/bin/env bash
# Копирует исходники из assets/ в public/ Remotion (копии в git не попадают).
set -euo pipefail
cd "$(dirname "$0")"
R=../..
mkdir -p public/fonts public/rec public/sfx public/brand public/music
cp $R/assets/fonts/InterDisplay-{ExtraBold,Black,SemiBold}.otf public/fonts/
cp $R/assets/recordings/invite-8s.mp4 public/rec/
cp $R/assets/sfx/sfx-track.wav $R/assets/sfx/vo-track.wav public/sfx/
cp $R/assets/brand/sakinah-day-logo.webp public/brand/
[ -d $R/assets/music ] && cp $R/assets/music/* public/music/ 2>/dev/null || true
echo synced
