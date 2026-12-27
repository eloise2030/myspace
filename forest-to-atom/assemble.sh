#!/bin/bash
# assemble.sh FRAMES_DIR AUDIO.wav OUT.mp4 : zoom (63 s) + rewind (5 s) + forest end card (5 s) @24fps
set -e; F=$1; A=$2; O=$3; HERE=$(cd "$(dirname "$0")"; pwd); T=$(mktemp -d)
python3 - "$F" "$T" <<'P'
import sys,os
F,T=map(os.path.abspath,sys.argv[1:]);N=1512;i=0
def ln(a):
    global i;os.symlink(a,f'{T}/z_{i:05d}.jpg');i+=1
for k in range(N):ln(f'{F}/f_{k:05d}.jpg')
# rewind: 120 frames x 8 sub-frames, blended by ffmpeg into motion blur
i=0
def lr(a):
    global i;os.symlink(a,f'{T}/r_{i:05d}.jpg');i+=1
M=120*8
for k in range(M):
    u=(k+1)/M;e=u*u*u*(u*(6*u-15)+10);lr(f'{F}/f_{round((N-1)*(1-e)):05d}.jpg')
i=0
for k in range(1,121):os.symlink(f'{F}/n_{k:05d}.jpg',f'{T}/e_{k-1:05d}.jpg')
P
cat > $T/s.ass <<S
[Script Info]
PlayResX: 1920
PlayResY: 1080
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,BorderStyle
Style: A,Pretendard,78,&H00FFFFFF,&H64101808,&H00000000,1,0,0,5,0,0,0,1
Style: B,Pretendard,36,&H00FFFFFF,&H64101808,&H00000000,0,0,0,5,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Text
Dialogue: 0,0:01:08.30,0:01:13.00,A,{\pos(960,560)\fad(900,0)}숲의 초록은, 원자에서 시작됩니다
Dialogue: 0,0:01:09.10,0:01:13.00,B,{\pos(960,650)\fad(900,0)}500 m에서 0.00000000000002 m까지
S
ffmpeg -loglevel error -stats -y -framerate 24 -i $T/z_%05d.jpg -framerate 192 -i $T/r_%05d.jpg -framerate 24 -i $T/e_%05d.jpg -i "$A" -filter_complex \
"[1]tmix=frames=8,fps=24[r];[2]eq=brightness=-0.05[e];[0]setsar=1[z];[r]setsar=1[r1];[e]setsar=1[e1];[z][r1][e1]concat=n=3:v=1,unsharp=5:5:0.35:3:3:0,ass=$T/s.ass:fontsdir=${FONTDIR:-$HERE/fonts},fade=t=in:st=0:d=1.4,fade=t=out:st=71.8:d=1.2,format=yuv420p[v]" \
-map "[v]" -map 3:a -c:v libx264 -preset slow -crf ${CRF:-18} -c:a aac -b:a 224k -movflags +faststart -t 73 "$O"
rm -rf "$T"
