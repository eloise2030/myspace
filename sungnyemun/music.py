"""python music.py out.wav — LEN(초)에 맞는 악보를 골라 합성"""
import timeline as TL
if TL.LEN==15: import score15
else:
    assert TL.LEN==30, '악보는 15초판과 30초판만 있습니다'; import score30
