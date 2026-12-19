#!/usr/bin/env bash
# QA: ffprobe, громкость (EBU R128 + true peak), контакт-листы каждые 2 с и вокруг склеек.
set -euo pipefail
cd "$(dirname "$0")/.."
V=${1:-out/Sakinah-Day-Toy-KG.mp4}; Q=out/qa; mkdir -p $Q
{
  echo "== ffprobe $V"
  ffprobe -v error -show_entries stream=codec_name,profile,width,height,pix_fmt,color_space,color_transfer,color_primaries,r_frame_rate,avg_frame_rate,sample_rate,channels,bit_rate:format=duration,size -of default=nw=1 "$V"
  echo "== faststart (moov до mdat?)"
  python3 - "$V" <<'PY'
import sys,struct
f=open(sys.argv[1],'rb'); order=[]
while True:
    h=f.read(8)
    if len(h)<8: break
    sz,t=struct.unpack('>I4s',h); order.append(t.decode())
    if sz==1: sz=struct.unpack('>Q',f.read(8))[0]; f.seek(sz-16,1)
    else: f.seek(sz-8,1)
print(order, 'OK' if order.index('moov')<order.index('mdat') else 'NO')
PY
  echo "== loudness"
  ffmpeg -nostats -i "$V" -filter_complex ebur128=peak=true -f null - 2>&1 | grep -A16 "Summary"
} > $Q/report.txt
cat $Q/report.txt
# каждые 2 с
ffmpeg -v error -y -i "$V" -vf "fps=1/2,scale=216:384,tile=11x4" -frames:v 1 $Q/sheet_every2s.png
# вокруг склеек: −2 кадра, склейка, +2 кадра
python3 - "$V" $Q <<'PY'
import sys,subprocess
sys.path.insert(0,'src')
from timeline.edit import SHOTS
v,q=sys.argv[1:]
ts=[]
for _,a,_,_ in SHOTS[1:]:
    ts += [a-2/24, a, a+2/24]
sel='+'.join(f"eq(n\\,{round(t*24)})" for t in ts)
subprocess.run(['ffmpeg','-v','error','-y','-i',v,'-vf',f"select='{sel}',scale=216:384,tile=6x7",'-frames:v','1','-fps_mode','vfr',f'{q}/sheet_cuts.png'],check=True)
PY
echo sheets: $Q/sheet_every2s.png $Q/sheet_cuts.png
