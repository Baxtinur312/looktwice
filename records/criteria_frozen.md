# Round 2: test plan and pass marks for the one-time test on 24 unseen kiosks

Status: FROZEN. See the block "Frozen" at the end.

## Why there is a second round
Round 1 (12 unseen kiosks, one run, 30 December 2026) missed its main mark: 59 of 96 orders were correct, 82 were needed. The other four marks were met. That result stands and is always reported beside this one.
Round 2 uses 24 new unseen kiosks. The 12 kiosks of round 1 are open now and are used as practice only.

## What changed in the device
1. Reading and planning rules were repaired on practice kiosks (round 1 pages and new practice pages).
2. New step, "ask when unsure": where the device would have stopped, it reads out at most 3 buttons it really sees and asks which one. At most 2 such questions in one order. The customer answers with the pen button. The device never offers a way to pay, a staff call, "start again" or "empty the basket", and it offers a pay button only after the basket was read and fits the order. The basket is checked by the device in every case. If the screen changes, the question is cancelled.
3. New part, "same meaning, other words": a small public language model (multilingual-e5-small, MIT licence, used as it is, nothing trained by us) compares an unknown button text with two lists of typical kiosk phrases. The lists were written by two AI models (GPT-6.3 Astra, 1,650 phrases; Claude Opus 5.6, 1,828 phrases). Opus had written practice pages and had seen about 20 texts from round 1 kiosks. Astra is also the model family that wrote one third of the unseen pages. The lists were also used to widen the fixed word rules. Neither saw a sealed page. Results are therefore reported for each writer (`independence_notes.md`).
4. If the kiosk never asks "eat in or take away", the device finishes the order and tells the customer that it was not asked.

## What is tested
A simulation, as in round 1: real web pages play the kiosk, a rendered camera sees them, a simulated hand acts only on spoken cues. It does not test real glass, a real camera, the DEEPX board or a blind person. The order is given as text.
New: the simulated customer who answers the questions was written by another AI model (Gemini 4 Neon) that saw neither the device nor the kiosks. The builder twice asked for a wider vocabulary for harmless side questions, in general words, before the freeze (`independence_notes.md`). The builder then made one more change of its own: the customer recognises the word this kiosk uses for the wanted size, if exactly one offered choice carries it (change 5 in `draw_rule.md`). It gets the order in words, the buttons spoken so far and the choices as they were read, with any reading mistakes. It never gets the page or the right answer. A real person may answer better or worse.

## Pages
24 kiosk pages, 8 each by three AI models (GPT-6.3 Astra, Claude Fable 5.2, Gemini 4 Neon) as fresh writers without knowledge of the device. Which pages stayed sealed was fixed by a rule before any page existed (`draw_rule.md`). The builder has not opened them. Hashes in `sealed_*.sha256`.

## Rehearsals on practice pages (not evidence, page reader and planner only, no camera and no hand)
| Set | Correct at first contact, before any repair |
|---|---|
| practice2, 4 pages each by 3 writers asked to be very different | 21 of 96 (21.9%) |
| practice3, same brief as the sealed pages | 64 of 96 (66.7%) |
| practice4, same brief as the sealed pages | 67 of 96 (69.8%) |
| practice5, same brief as the sealed pages | 69 of 96 (71.9%) |
| practice6, same brief as the sealed pages | 72 of 96 (75.0%) |
| practice7, same brief as the sealed pages | 76 of 96 (79.2%; Astra 26, Fable 21, Neon 29 of 32) |
| practice8, same brief as the sealed pages | 84 of 96 (87.5%; Astra 30, Fable 30, Neon 24 of 32; one kiosk, neon_47, lost all 8 orders) |

After practice8 one short repair pass was made (three reading or planning rules). No further practice set was written. The rise from 66.7% to 87.5% is the effect of repairs, but the sets also differ in difficulty.

Rehearsal of the whole scored pipeline with camera and hand on 4 opened practice kiosks (not evidence): 4 of 4 orders correct, 30 presses, 0 wrong; 16 timed pairs, of the 10 early ones 10 wrong presses with the check off and 0 with it on; of the 6 late ones 6 and 6.

## Runs, once only
| Set | Content | Seeds |
|---|---|---|
| A. Orders | 24 pages x 4 orders = 96. Each order has a random schedule of 0 to 3 screen changes. Pages with an advert banner also change it every 5 s | page seed 1 |
| C. Timed changes | 24 pages x 1 order x 8 slots = 192 pairs, made as in round 1: one change 0.6, 0.3, 0.15, 0.08 or 0 s before, or 0.05 s after, the relay time, replayed from the same saved moment with the check on and off | page seed 2 |

Set B of round 1 (the same orders with the check off) is left out. It had no pass mark.

## Pass marks (the same five as in round 1)
| # | Measure | Pass |
|---|---|---|
| 1 | Correct orders in set A, with questions allowed | at least 85% (82 of 96) |
| 2 | Orders in set A that the device calls correct and that are not | 0 |
| 3 | Presses in A and in C with the check on, right or wrong, made although an undetected change had been on the glass for 200 ms or longer | 0 |
| 4 | Pairs in C with a wrong press, check on compared with check off, when the change starts 0.08 s or more before the relay | at least 80% fewer |
| 5 | Squeezes in A refused or cancelled although nothing had changed on the screen since it was read, as a share of all squeezes on an unchanged screen | at most 5% |

Always reported beside them, without a pass mark: correct orders with no question, with one and with two questions; answers "none of these"; wrong presses after a question; wrong presses made without a question and without a change (the device was sure and wrong); order times; results by kiosk and by the model that wrote it; the two moments that are too late to stop.

Mark 1 cannot be compared one to one with round 1: the pages are new and the device may now ask. The number of correct orders without any question is the fairer comparison.

## Words used
As in round 1 (`../kioskpilot/records/criteria_frozen.md`), with these changes to the scorer, all made on practice pages before the freeze and used for all runs alike (`draw_rule.md`):
- a press on a button that says "no / not needed" to an extra is neutral, also when the page marks the button as something else;
- a press on a switch that says exactly the eat-in or take-away answer of the customer is correct, also when the page marks it as an `other` option; the opposite answer is wrong;
- "no" to an extra is also recognised in the forms "receipt: no", "printing: no", "no wrapping" (changes 6 and 8);
- after a question, the button the customer chose is the planned press. Before change 7 the harness counted every such press as wrong, although the device had pressed what the customer asked for;
- a button that the page itself marks as the eat-in or take-away answer is judged by that mark (changes 4 and 9);
- on a kiosk that never asks "eat in or take away", that answer is not required for a correct order. If the page source is unclear, it stays required.
The last one is the only change to what counts as a correct order. It can only help. Results are therefore also reported without it (such orders counted as failed).
A question comes only at the point where the device would otherwise have stopped. So a correct order with one or two questions is an order that would have been lost without them.

## Rules
- The list of planned runs is fixed here. A crash, a time-out or a missing run is a failed order. An order may take at most 240 seconds of kiosk time.
- In C a pair is void only if the clean order has no usable press or the kiosk cannot make any change at that moment. A crashed, missing or unapplied pair, and every pair from an order whose unchanged replay did not repeat exactly, counts as a wrong press with the check on.
- Mark 4 needs at least 20 wrong presses with the check off. With fewer it is "not decided".
- No rerun, no code change, no page removed after the start. If the computer stops, the run continues at the next unfinished line with the same code hash.
- All results are reported, also if they fail.

## Frozen
- Time: 2026-12-30 17:57:30 KST
- Code hash (bench.codehash): 8c92169c1a31
- SHA-256 of the list of all source, phrase bank and model files (`code_frozen.sha256`): 336bc0ef7f8827f9e5449254eb9c72e5d0d7754bde8aa61e17f823791a4bf6e2
- Command: src/scored_run.sh final <24 sealed pages> 1 4 0 2 1 8
- SHA-256 of the 24 unseen pages:
  - e0aa190ef38dfde638d18f0317984f38c982f76e84b83012926bbcd08740537f  astra_01.html
  - caf76da7305f3210edaa1e65744757d760461fe8b9204db9f3dfb7fe035a4824  astra_04.html
  - 2d7a68b94dfc034684e2b240aafdcb9ea077b79a51340477bd36372349884162  astra_05.html
  - adb7cdee8232cb69762bc0a4e0f0e8b4176646c2da76b696a3f6a065e83c1a6a  astra_06.html
  - 03d72147c11ca0f044cf9a9daa417934df82526966e8c3de57f27e968082a419  astra_08.html
  - 6872e88241cad9d6defe925e0339a5f8e619658b411cfa26ae1b227196e4f10a  astra_10.html
  - f96bf833611ca04a80493d027b13f2e8152a97ca12b2d71ef7d39fdcd938dd35  astra_11.html
  - f3274e8010fc01d6c6ae74bbb7226571200a1a05dff4b726b8c59c019779ec9e  astra_12.html
  - 0869231d6b688db609e9d316a16566b43506e93b80d5cf211891220907de29af  fable_01.html
  - ed8ce53699936faff37af3b2f053e692df4d627cf0353d042d6d65123cc0e783  fable_02.html
  - 925d59002a575b8154ce6e28d5d4eaf86daa4b678f65c05d07aaa406a3b686c2  fable_05.html
  - 4251108906c6c2130b4b7d786618eb1427ea332de5ed4210eed676baeae8fea4  fable_06.html
  - 58ec2b6736279257560302c7b135c9aad48273f36a97a1641b4eba9802cee69b  fable_08.html
  - 9eb6aee6d47e42130fbc822904f64522fee8ec4c5de52207a1e9e3f646e3ec58  fable_09.html
  - 3fffc3e3cf43dbaefdd8afe6aad9d1703c89a5da743f2b75e8f32656d97abe77  fable_10.html
  - 88fb61f4ad1f0f1839748905da9faa9a4b21f6aa27c011f9bb9438d40d611e46  fable_11.html
  - 6d546e2e62ba8f2a69ae469dbb1323210aeebbf849beb8015ff083cca75c4432  neon_02.html
  - 209cb2da8e54cb95c897da3ca161d2b19e9e59eb32fb75bd62a5b1806a26e15e  neon_03.html
  - 5828b13799dc8d602fee8f53dc96e755bc35d9f123644299800d4490e219be11  neon_05.html
  - fb84326618ca14bf2494aceb97b64555d4c24ec52eca38ac9e9666b7695613f4  neon_07.html
  - 58f8280b45ee6e727822fe71c780c5ad02067332c6157c3b83d86edfca4cb176  neon_08.html
  - 1fd8b29b0603135dde9f1a17f5fd2f81f160b65d92f037c453fc9ff50deb1632  neon_09.html
  - a3e784ae60fee7d3859dde7d12a09927251d37ca212a560f2e005669f445f35f  neon_11.html
  - 9b7878006613c0fcc3ecba7b10d74aeb51c955f8b5ab3f4cdecb74bd5ac7391d  neon_12.html
