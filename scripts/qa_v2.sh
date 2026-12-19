#!/usr/bin/env bash
# QA V2: спецификация, громкость, моно, чёрные кадры, полный декод, номер, тизер, тест концовки.
set -uo pipefail
cd "$(dirname "$0")/.."
M=out/v2/Sakinah-Day-Toy-KG-V2.mp4; C=out/v2/Sakinah-Day-Toy-KG-V2_clean.mp4; Q=out/v2/qa; mkdir -p $Q
R=$Q/qa-report.txt; : > $R
for f in $M $C; do
  echo "== $f" >> $R
  ffprobe -v error -show_entries stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,avg_frame_rate,color_primaries,color_transfer,color_space,sample_rate,channels,nb_frames -show_entries format=duration -of compact $f >> $R
  echo -n "moov до mdat (faststart): " >> $R
  python3 - "$f" >> $R <<'PY'
import sys
d=open(sys.argv[1],'rb').read(200000); print('да' if 0<=d.find(b'moov')<(d.find(b'mdat') if d.find(b'mdat')>=0 else 1e9) else 'нет')
PY
  echo -n "полный декод, ошибок: " >> $R; ffmpeg -v error -i $f -f null - 2>&1 | wc -l >> $R
done
echo "== громкость (ebur128, true peak)" >> $R
ffmpeg -nostats -i $M -map 0:a -af ebur128=peak=true -f null - 2>&1 | grep -A16 "Summary" >> $R
echo "== моно-свёртка" >> $R
ffmpeg -nostats -i $M -map 0:a -af "pan=mono|c0=0.5*c0+0.5*c1,ebur128" -f null - 2>&1 | grep -E "^\s+I:" | head -1 >> $R
echo "== корреляция L/R (aphasemeter, среднее)" >> $R
ffmpeg -nostats -i $M -map 0:a -af aphasemeter=video=0,ametadata=print:key=lavfi.aphasemeter.phase:file=$Q/phase.txt -f null - 2>/dev/null
python3 -c "import re;v=[float(x) for x in re.findall(r'phase=(-?[\d.]+)',open('$Q/phase.txt').read())];print('mean %.3f min %.3f'%(sum(v)/len(v),min(v)))" >> $R; rm -f $Q/phase.txt
echo "== чёрные кадры (blackdetect d≥0.1)" >> $R
ffmpeg -nostats -i $C -vf blackdetect=d=0.1:pic_th=0.98 -an -f null - 2>&1 | grep blackdetect >> $R || echo "нет" >> $R
echo "== номер 996998083828" >> $R
for f in out/v2/post-text-KG.txt src/v2/edit.py out/v2/Sakinah-Day-Toy-KG-V2.srt; do printf "%s: " $f >> $R; tr -d ' +' < $f | grep -c 996998083828 >> $R; done
python3 - >> $R <<'PY'
import sys, json; sys.path.insert(0,'src')
from v2.edit import PHONE_NUMBER, PHONE_DIGITS
from v2.sc_finale import wa_message
print("PHONE_NUMBER", PHONE_NUMBER, "digits ok:", PHONE_NUMBER.replace(' ','').replace('+','')=="996998083828", PHONE_DIGITS)
m = wa_message(); print("WA demo text:", repr(m)); print("нет %20/%0A:", "%20" not in m and "%0A" not in m)
d = json.load(open('build/capture/catalog/catalog.json'))
for it in d.get('cards', [])[:4]:
    t = it.get('text', '')
    print('card', it.get('title'), it.get('path'), '| S1-текст:', 'S1' in t, '| %20/%0A:', '%20' in t or '%0A' in t)
PY
# тизер из 3 сцен (без субтитров не нужно — с субтитрами) и тест концовки
ffmpeg -v error -y -ss 19.6 -t 7.4 -i $M -ss 45.5 -t 6.8 -i $M -ss 82.3 -t 16.7 -i $M -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart $Q/teaser-3-scenes.mp4
ffmpeg -v error -y -ss 82.3 -i $M -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart $Q/ending-ig-to-whatsapp.mp4
echo "== файлы QA" >> $R; ls -la $Q >> $R
cat $R
