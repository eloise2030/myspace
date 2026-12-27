# 숲에서 원자까지 (73초, 1920×1080, 24fps)

500 m 폭의 숲에서 마그네슘-24 원자핵까지 약 16자릿수를 한 번에 줌인하는 영상. 외부 영상·이미지·음원 없이 전부 코드로 생성한다.

- `shaders/` 장면별 GLSL (forest, leaf, epi, cell, chloro, membrane, molecule, atom, nucleus)
- `engine.js` 타임라인, 장면 전환, 후처리, 자막·눈금 / `render.js` 프레임 출력 / `audio.py` 사운드 합성 / `assemble.sh` 편집

```bash
node render.js frames 1920 1080 1 range -120 1511
python3 audio.py a.wav            # numpy, scipy
FONTDIR=<Pretendard otf 폴더> ./assemble.sh frames a.wav forest-to-atom.mp4
```

크기 눈금은 실제 치수에 맞췄다. 색, 분자·원자핵의 공 모양, 전자구름의 점은 이해를 돕기 위한 표현이다. 글꼴: Pretendard (SIL OFL).
