# Chip-ready Korean reader: practice check

Run: src/npu_check.py, practice kiosks only, on a normal CPU. NOT compiled for or run on the DX-M1.
Characters cut from 11,947 to 4,000 (published Softmax limit: under 4,080). No retraining. Fixed input sizes.

```
crops 928
same text 910 / 925 | same digits on price lines 204 / 204
  diff ('dev1_a', 'clean') '라지 +500원' 0.97 -> '라지+500원' 1.0
  diff ('dev1_a', 'camera') '라지 +500원' 0.94 -> '라지+500원' 1.0
  diff ('dev1_c', 'camera') '라지+500원' 1.0 -> '라지 +500원' 0.95
  diff ('dev1_d', 'camera') '헤이즐넷라떼' 0.87 -> '헤이즐넛라떼' 0.89
  diff ('dev1_d', 'clean') '카르' 0.72 -> '카리' 0.61
  diff ('dev1_d', 'camera') '담은 메뉴가 없습니다' 0.93 -> '담은메뉴가 없습니다' 0.96
  diff ('dev2_e', 'camera') '티' 0.53 -> 'E' 0.63
  diff ('dev2_e', 'camera') '아이스아메리카노' 0.99 -> '아이스 아메리카노' 0.94
  diff ('dev2_e', 'camera') '티' 0.52 -> 'E' 0.65
  diff ('dev2_e', 'camera') '티' 0.71 -> 'E' 0.51
  diff ('dev2_e', 'camera') '티' 0.52 -> 'E' 0.61
  diff ('dev2_e', 'camera') '아이스아메리카노' 0.99 -> '아이스 아메리카노' 0.94
  diff ('dev2_e', 'camera') '티' 0.67 -> 'E' 0.56
  diff ('dev2_f', 'clean') '추가금 없음' 0.97 -> '추가금없음' 1.0
  diff ('dev2_f', 'camera') '추가금 없음' 0.92 -> '추가금없음' 1.0
```
