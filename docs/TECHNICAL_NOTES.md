# LookTwice Technical Notes

This document summarizes the engineering design, evaluation constraints, and hardware risks behind the LookTwice simulation codebase.

## 1. Pen geometry and pose estimation (`src/pen.py`)

The tracker assumes a 165 mm corded stylus resting on the kiosk glass plane (`z = 0`):

- **Band A (lower shaft):** green segment from 9 to 16 mm, magenta segment from 16 to 23 mm.
- **Band C (upper shaft):** magenta segment from 132 to 140 mm, green segment from 140 to 148 mm.
- **Contact switch:** a mechanical tip plunger supplies the binary `contact` signal so the pose solver only runs when the tip touches glass.
- **Pose solver:** `PenTracker._blobs()` thresholds green and magenta pixels against a learned static background image, pairs touching colour blobs in shaft order (`G-M ... M-G`), and runs damped Gauss-Newton (`_solve`) with cylinder foreshortening bias correction (`_bias`) to recover `(tip_x, tip_y, dir_x, dir_y)`.

In real hardware, two practical risks need early validation:

1. **Stray tip capacitance:** Any long wire attached directly to a conductive stylus tip can trigger capacitive touch controllers while sliding. The relay must sit within roughly 2 cm of the tip so the floating tip remains electrically isolated until actuation.
2. **Active LED glare and packaging:** Packing a plunger switch, near-tip relay, squeeze button, and dual illuminated colour rings into one pen body without glossy-screen colour reflections is non-trivial. A passive geometric marker (such as an AprilTag or ArUco sleeve on the upper shaft) is worth testing as a simpler fallback if colour thresholding degrades under shop lighting.

## 2. Pre-press frame guard (`src/guard.py`, `src/device.py`)

Once a full-screen OCR reading settles, `Guard.accept()` snapshots the 540x960 rectified grayscale image, local min/max dilation envelopes (`hi`, `lo`), downsampled YCrCb chroma planes (`cc`), and OCR line bounding boxes.

On every live guard frame (`10 Hz` in simulation) and again on the dedicated gate frame after a squeeze:

1. **Occlusion masking:** `hand_zone()` projects the solved shaft, hand, and forearm geometry onto the 540x960 plane (`255` certain occlusion, `128` uncertain halo merged via connected components).
2. **Area and chroma checks:** Unmasked tiles (`20x20` guard px) with luminance deltas exceeding `tol = 22` (after median global brightness compensation) or YCrCb chroma deltas exceeding `14` trigger an immediate revocation (`area`).
3. **Fine line-stroke check:** `Guard.line_scores()` computes local stroke residuals along visible character-width slices of every OCR line (normalized by line contrast and temporally smoothed) so single-digit edits can trigger revocation (`line`) even if the tile-level area check stays quiet.
4. **Target freshness:** `Device.evidence()` tracks the last frame timestamp each column of the target button's text was cleanly visible; `Device.gate()` refuses if target text has been hidden longer than `LABEL_AGE = 4.0 s`.
5. **Motion and containment:** `Device.gate()` also requires tip contact, valid pose confidence, tip position inside the target's safe box (`1.2 mm` margin), and displacement under `5 mm` over the preceding `0.3 s`.

If any check fails before the relay closes, `Device.revoke()` withdraws permission, rolls back the pending planner step (`Brain.undo()`), and announces the refusal.

## 3. NPU model preparation (`src/npu_ready.py`, `src/npu_check.py`)

The full PaddleOCR Korean PP-OCRv5 mobile recognition model outputs 11,947 character classes, exceeding the DEEPX DX-M1 compiler's published 4,080-class Softmax limit. `src/npu_ready.py` produces fixed-width ONNX variants (`models/korean_rec_dx_{160,320,640}.onnx`) without retraining:

- Keeps blank, space, ASCII digits and symbols, 2,350 KS X 1001 common syllables, and high-frequency Hangul menu syllables up to `CAP = 4,000`.
- Fixes input shapes to `[1, 3, 48, W]` for `W in {160, 320, 640}` and simplifies the graph with `onnxsim`.
- On 928 practice crops (`round1/records/npu_reader_check.md`), CPU evaluation matched the full model on `910 / 925` confident lines (mostly minor whitespace differences) and `204 / 204` price-digit lines.

**Important caveats:**

- The pruned ONNX graphs contain 489 nodes including SVTR attention and decomposed LayerNorm operators (`ReduceMean`, `Sub`, `Pow`, `Sqrt`, `Div`, `MatMul`, `Softmax`, `HardSigmoid`, `Slice`). They have not yet been compiled with DEEPX DX-COM or evaluated under INT8 quantization.
- Round 2 scored runs in `runs/final*.jsonl` executed the full unpruned CPU model (`korean_PP-OCRv5_mobile_rec_onnx_inference.onnx`).

## 4. Evaluation audit findings

Reviewing the frozen Round 2 logs (`runs/finalA_*.jsonl`, `runs/finalC_*.jsonl`) and `src/bench.py` highlights four methodological boundaries to keep in mind when interpreting the numbers:

1. **Generalization gap on unseen kiosks:** Practice accuracy reached `84 / 96` (87.5%) after eight repair iterations, then dropped to `70 / 96` (72.9%) on the 24 sealed kiosks (`67 / 96` without asking questions; `64 / 96` under Round 1's strict eat-in/take-away rule). Rule-based parsing (`src/parse.py` and `src/brain.py`, 1,482 lines total) remains brittle to unfamiliar button wording and decorative text.
2. **Set A schedule diversity:** `src/bench.py` sets `rs = sd*1000 + i + a.salt` without hashing the page filename. Consequently, all 24 kiosks in Set A ran the same 4 disruption schedules (0 events, `soldout + timeout + promo`, `promo`, and `swap`), leaving `price` and `notice` untested in Set A.
3. **Set C event mix:** Of 128 early timed pairs (`>= 0.08 s`), 123 were pop-ups (`notice`, `promo`, `timeout`), 5 were item swaps, and 0 were price edits or early sold-out updates because `relevant()` filters out small visual mutations that leave `data-gt` unchanged and affect fewer than 2% of pixels in the target patch.
4. **Simulated user timing:** The simulated user starts moving roughly 0.7 to 1.2 s after a spoken prompt starts, before natural Korean TTS finishes speaking. Real-world order durations will exceed the 78 s median (175 s p95) recorded in Round 2.

## 5. Next physical validation milestones

Before integrating the full hardware rig, two bench tests settle the largest unknowns:

1. **Dead-tip capacitive isolation test:** Wire a conductive stylus tip through a signal relay (within 2 cm of the tip) and a full-length cable connected to grounded Pi/USB power. Measure false touch registrations across 300 slides with the relay open (target: 0) and tap registration across 100 taps with the relay closed for 80 ms (target: >= 99).
2. **DX-COM compilation and INT8 digit audit:** Compile `PP-OCRv5_mobile_det_onnx_inference.onnx` and `korean_rec_dx_{160,320,640}.onnx` into `.dxnn` binaries on x86-64 Ubuntu, time full-screen Korean OCR on Raspberry Pi 5 with DX-M1M enabled vs. CPU-only, and audit INT8 digit accuracy on real kiosk photographs.
