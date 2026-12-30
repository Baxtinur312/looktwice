# Round 2: how practice and sealed pages are split (fixed before any page existed)
Written 30 December 2026, before the writers started.
- Three AI models (GPT-6.3 Astra, Claude Fable 5.2, Gemini 4 Neon), as fresh writers with no knowledge of the device or of round 1, each write 12 kiosks: NAME_01 to NAME_12.
- For each NAME in the order astra, fable, neon: `random.Random(f"looktwice-round2-{NAME}").sample(range(1,13),4)` gives the four practice pages. The other eight stay sealed for the one-time test.
- If a page fails kiosks/validate.py, its own writer repairs it. The builder does not look at it.
astra [2, 3, 7, 9]
fable [3, 4, 7, 12]
neon [1, 4, 6, 10]
Wed Dec 30 02:58:48 UTC 2026

# Changes to the scorer in round 2 (30 December 2026, before the freeze, for all runs alike)
1. A press on a button that says "no / not needed" to an extra counts as neutral, also when the page marks it `other:` (before: only `opt:other`).
2. A press on a switch that says exactly the eat-in or take-away answer the customer gave counts as correct, also when the page marks it `other:`.
Nothing else in the scorer changed.
3. (added 30 December 2026, before the freeze) One of the 28 open kiosks (fable_21) never asks "eat in or take away". On a kiosk without that question the answer cannot be entered, so it is not required for a correct order. The rest of the order must still match, and the device must tell the customer that it was never asked. If the page source is unclear, the answer stays required. (The first version of this rule also excused neon_21 by mistake; that kiosk asks inside the basket page. Corrected the same day, before any scored run.)
4. (added 30 December 2026, before the freeze) The mirror of change 2 for pages that mark the eat-in or take-away button as `opt:other=here` or `opt:other=togo`: the press counts as correct when it is the customer's answer, otherwise as wrong. Before, such a press always counted as wrong.
Note to change 3 (30 December 2026, 14:35 KST, before the freeze): the test now looks at the controls themselves. A kiosk counts as never asking only if no control is marked as, or says, eating here or taking away. Of the 48 open kiosks these are fable_21, fable_28 and neon_26. Two of them keep an inner starting value that no customer can see or change, so that value is not held against the order.
Only change 3 touches what counts as a correct order. Changes 1, 2 and 4 touch only how single presses are counted.

## Change 5, 30 Dec 2026, 15:50 KST (makes the simulated customer easier; made after first contact 5, before any sealed page was run)
- Size question: a customer who wants the kiosk's size "M 470ml" now also recognises it when the device reads only "M", if exactly one offered choice is that word. Before, all 8 orders of practice kiosk astra_35 stopped here although the right choice was read aloud.
- Button question: if the choices are sizes, the customer uses the same rule: the word this kiosk uses for the wanted size, only if exactly one choice carries it.
- Nothing else was changed. A packing question ("one bag / one bag per kind", astra_36) is still not answered by the simulated customer and stays counted as a failure.

## Change 6, 30 Dec 2026, 16:20 KST (scorer, before any sealed page was run)
- Change 1 said that a "no" to an extra is neutral. The word test missed the forms "출력 안 함", "영수증 안 받기" and the like, where a noun for the extra stands first. It now also accepts one of these nouns in front: 영수증, 출력, 발행, 번호표, 알림, 문자. Found on practice kiosk fable_40. It touches only how single presses are counted, not what counts as a correct order.

## Change 7, 30 Dec 2026, 17:20 KST (test harness, before any sealed page was run)
- `sim.py`: after a question, the button the customer chose is now the planned press. Before, every such press was counted as a wrong press by the harness, although the device had pressed exactly what the customer asked for. It touches only how single presses are counted. Whether the order is correct is decided by the kiosk's basket, as before.
- `logic_test.py` (rehearsal tool only, no camera or hand): at most 26 steps per order, before 18. One correct order of first contact 7 (fable_41, order 1) was cut off at step 18, on the last screen. The number of first contact 7 stays 76 of 96. The scored runs have no step limit, only the limit of 240 seconds.

## Change 8, 30 Dec 2026, 17:22 KST (scorer, before any sealed page was run)
- The list of nouns in change 6 now also holds 포장 ("포장 없이": no gift wrapping). Found on practice kiosk fable_44. It touches only how single presses are counted.

## Change 9, 30 Dec 2026, 17:59 KST (scorer, before any sealed page was run)
- A button that the page itself marks `other:here` or `other:togo` is now judged by that mark: correct when it is the customer's answer, otherwise wrong. Before, it was judged by the words on it, and "매장 그릇에 담아 드려요" (marked `other:here`) counted as a wrong press for a customer who eats in. Found on practice kiosk fable_46. It is the same rule as change 4 for `opt:other=here`. It touches only how single presses are counted, not what counts as a correct order.
Correction of the time (written after the freeze; no rule changed): the heading of change 9 says 17:59, a typing estimate. The file times show it was made at about 17:56 KST, before the freeze at 17:57:30. The other clock times in this file are also approximate.
