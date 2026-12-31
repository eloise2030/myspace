# 탐라 그랑프리

제주 해안 서킷에서 8대가 3랩을 겨루는 3D 카레이싱 게임입니다. `index.html`을 더블클릭하면 바로 실행됩니다(설치·서버 불필요).

| 키 | 동작 |
|---|---|
| ↑ ↓ ← → / WASD | 가속, 브레이크·후진, 조향 |
| Space | 드리프트(니트로 충전) |
| Shift | 니트로 |
| C / R / M / P | 시점 / 트랙 복귀 / 소리 / 일시정지 |

휴대폰에서는 화면 버튼이 나타나며 가속은 자동입니다.

메뉴의 **커브 도움**을 켜면(휴대폰은 기본 켜짐) 커브를 자동으로 따라 돌고 커브 앞에서 감속합니다. 화살표는 좌우로 자리를 옮길 때만 씁니다.

## 구조

- `blender/` 모델링 스크립트(bpy 5.3): `build_car.py` 차량, `build_world.py`·`props.py` 지형·트랙·소품
- `assets/` 결과물: `.blend`(블렌더에서 열어 편집), `.glb`, `track.json`(트랙·배치)
- `src/` 게임 코드(Three.js)

## 다시 만들기

```sh
pip install bpy numpy scipy          # Python 3.13
python blender/build_car.py && python blender/build_world.py
npm install && npm run build         # index.html 생성
```

`.blend`를 직접 고쳤다면 같은 오브젝트 이름으로 `.glb`를 내보낸 뒤 `npm run build`를 실행하세요.
