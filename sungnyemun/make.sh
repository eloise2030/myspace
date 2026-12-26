#!/usr/bin/env bash
# 전체 재생성: Python 3.13 + ffmpeg 필요. 4코어 CPU 기준 15초판 약 1.5시간, 30초판 약 3시간. 프레임은 이어서 렌더됨.
# 길이 선택: LEN=30(기본) 또는 LEN=15 ./make.sh
set -e; export LEN=${LEN:-30}; cd "$(dirname "$0")"; mkdir -p build/fonts
[ -d build/venv ] || { python3 -m venv build/venv; build/venv/bin/pip install -q bpy==5.3.1 scipy pillow; }
U=https://raw.githubusercontent.com/google/fonts/main/ofl
for f in NanumMyeongjo-Regular NanumMyeongjo-ExtraBold; do [ -f build/fonts/$f.ttf ] || curl -sSfL -o build/fonts/$f.ttf $U/nanummyeongjo/$f.ttf; done
[ -f build/fonts/NotoSerifKR.ttf ] || curl -sSfL -o build/fonts/NotoSerifKR.ttf "$U/notoserifkr/NotoSerifKR%5Bwght%5D.ttf"
export HANJA_FONT=$PWD/build/fonts/NotoSerifKR.ttf FONT_DIR=$PWD/build/fonts; P=build/venv/bin/python
$P scene.py build/frames$LEN 0 $((LEN*24)) 1 1440 810 8
$P music.py build/music$LEN.wav
$P post.py build/frames$LEN build/music$LEN.wav sungnyemun_615_${LEN}s.mp4
