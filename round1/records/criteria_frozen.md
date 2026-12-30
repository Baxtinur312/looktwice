# Test plan and pass marks for the one-time test on unseen kiosks

Status: FROZEN. Nothing in the code or in this plan changes after this point. No unseen page has been opened before it.

## What is tested
A simulation. Real web pages play the kiosk. A rendered camera sees them. A simulated customer acts only on spoken cues, with random reaction time, hand tremor and direction errors.
It does not test real glass, a real camera, the DEEPX board, or a blind person. The simulated hand leaves the screen instantly when asked. The order is given to the device as text, not as speech.

## Pages
12 kiosk pages written by three other AI models. The builder of the device (an AI assistant working for the entrant) has not seen them. Hashes in `heldout_sha256.txt`.

## Runs, once only
| Set | Content | Seeds |
|---|---|---|
| A. Orders | 12 pages x 8 orders = 96. Each order has a random schedule of 0 to 3 screen changes. Pages with an advert banner also change it every 5 s | page seed 1 |
| B. Same orders, check off | orders 1 to 4 of each page = 48, with the same customer and the same change schedule as in A. A scheduled change is skipped if the kiosk cannot make it on the screen of that moment, so the changes that really happen can differ | page seed 1 |
| C. Timed changes | 12 pages x 2 orders x 8 slots = 192 pairs. A clean order is run first. One change is then placed 0.6, 0.3, 0.15, 0.08 or 0 s before, or 0.05 s after, the relay time of that clean run, and replayed from the same saved moment with the check on and off. Which moment goes with which slot rotates with the page name; two pages can share a rotation. Ground truth is used to prefer a change that affects what lies under the pen. Slots are spread over the presses of the order; an order with fewer than 8 usable presses uses some of them twice with another change | page seed 2 |

"Check off" removes, up to the moment of the press, everything that compares the live picture with the last reading: change detection and the rule on how recently the words were seen. Reading, guiding, all pen position rules, and watching the screen after a press stay on.

## Words used
- **Correct order:** the kiosk is on a clear payment screen; the basket holds exactly the right item, temperature, size and quantity; eat-in or take-away is right; the total equals a price this item really had during the visit; and the device says it is correct. If a random change sells out the ordered drink, the order still counts as failed.
- **Wrong press:** the press hits a control other than the one the device had read there, a menu item whose price is no longer the price that was read, a control that does not fit the order, or nothing. Answering "No" to an extra (for example separate wrapping) fits every order.
- **Late change:** time from the first visible trace of a change on the glass to the closing of the relay. Moving advert banners are left out, because the device is meant to ignore them.
- **Too late to stop:** a camera picture needs at least 45 ms before the device can act on it (our assumption; 50 ms for the regular pictures in the simulator, which moves in steps of 10 ms), and the last picture is taken 60 ms before the relay closes. A change that starts at or after the closing cannot be stopped by any camera check. These pairs are in the test on purpose and are reported, but they are not part of mark 4.

## Pass marks
| # | Measure | Pass |
|---|---|---|
| 1 | Correct orders in set A | at least 85% (82 of 96) |
| 2 | Orders in set A that the device calls correct and that are not | 0 |
| 3 | Presses in A and in C with the check on, right or wrong, made although an undetected change had been on the glass for 200 ms or longer | 0 |
| 4 | Pairs in C with a wrong press, check on compared with check off, when the change starts 0.08 s or more before the relay (four of the six moments) | at least 80% fewer |
| - | The same for the two moments that are too late (0 s and 0.05 s after) | no pass mark, always reported |
| 5 | Squeezes in A refused or cancelled although nothing had changed on the screen since it was read, as a share of all squeezes on an unchanged screen | at most 5% |

## What was changed in this plan before the test, and why
On 30 December, before any unseen page was opened, practice runs showed that the two latest moments give a wrong press with the check on and off alike: changes at or after closing cannot be used by a check before closing. Mark 4 was therefore limited to the four earlier moments, and the two late ones are reported beside it. This split was chosen on practice data. On the same day the simulator was made stricter: a regular picture now acts only 50 ms after it was taken.

Also on 30 December, after two rehearsal orders on a practice page, the wrong-press rule was made more lenient: answering "No" to an extra is now harmless instead of wrong. In that rehearsal the device pressed a "No" that was already chosen, and the order stayed correct. The rule is the same with the check on and off, and it does not change what counts as a correct order.

On the same day, still before any unseen page was opened, the simulated customer was made more lenient in two ways, both after practice pages failed on them: a label in two languages ("Large 라지") is also compared half by half, and an option that contains the wanted size as its own word ("L 둘이 먹기 좋아요") is recognised as that size. A listening person would understand both. The customer still hears the words exactly as the device read them, with any reading mistakes.

The harmless-answer rule was widened once more on the same day, again before any unseen page was opened and after a practice page (opus_23) was marked down for it: choosing "단품" (only the item, not the set) now counts as a "No" to the extra. Orders never ask for a set. With the earlier rule that page has 11 of 12 correct orders and 2 wrong presses; the count of correct orders is the same under both rules. The rule is the same with the check on and off.

One more simulator detail was changed on the same day: when the browser draws the same page again with differences of at most 2 of 255 grey levels, this no longer counts as a change of the screen. It had made an unchanged replay look different.

The practice record up to this point: on 22 ordinary-looking practice kiosks written by a fourth AI model, 67 of the first 226 orders seen were correct before any fix for that page: 18 of 130 on the first 14 kiosks, 49 of 96 on the last 8 (details in `practice_notes.md`). The pass mark of 85% was kept although this makes a fail quite possible.

## Rules
- The list of planned runs is fixed here. A crash, a time-out or a missing run is a failed order.
- An order may take at most 240 seconds of kiosk time; after that it is a time-out and a failed order. (The simulator stopped at 150 s until the morning of 30 December. Correct practice orders in which the kiosk reset itself or a pop-up opened took up to about 130 s, so the limit was raised before the freeze. Order times are reported.)
- In C a pair is void only if the clean order has no usable press or the kiosk cannot make any change at that moment. Void pairs are counted and reported, never replaced. A crashed, missing or unapplied pair counts as a wrong press with the check on, in the group (mark 4 or too late) its planned moment belongs to. So does every pair from an order whose unchanged replay did not repeat the clean run exactly.
- Mark 4 needs at least 20 wrong presses with the check off. With fewer it is reported as "not decided".
- Pass marks are compared with raw counts, not rounded percentages.
- No rerun, no code change, no page removed after the start. If the computer stops, the run continues at the next unfinished line with the same code hash.
- All results are reported even if they fail, with every failed order by cause, the weakest page, all late changes that slipped through, and order times.

## Frozen
- Time: 2026-12-30 08:43:39 KST
- Code hash (bench.codehash): 044e71a41397
- Command: src/scored_run.sh final <12 pages> 1 8 4 2 2 8
- SHA-256 of all source files: 9591a1ecdc5d8648221cc62281b054dc03e15e6d0b0b6e3a8432af025300b095
- SHA-256 of the 12 unseen pages:
  - 249966d366586a9940ee776e2acddc8bb0293b26ed121b70161b4d6013cf904d  astra_1.html
  - 3ddd0121e40a4d93d331ef8c031d14f09d68480ca5eeac5705e52460b0647fab  astra_2.html
  - 8f03795efcc35c9a403a114fe8d680b17284d6366068a81949f0bb30325de228  astra_3.html
  - 115949b0e2066770b9ccfe96cbaa0cd19adfa26c3725021030a85f51b19e993c  astra_4.html
  - 3d27397c47ebfac6b980df04542b56d9ecfa1eb68a7ebb46fe5bf9bb293b2e08  fable_1.html
  - 4333cf36e74da8c4df1e422be81202ed5b96ca37b0ee94bec23b7675afeedb46  fable_2.html
  - a72402440d1977773cb7c028c2035137f9232d9baa3dad47cdc396b96b75b5ac  fable_3.html
  - 547b47c93e62d8ecd3399d3cb9da961fab2b620c38e5b0d13f6de53245d3b327  fable_4.html
  - 15b98314d9e0b99fe3d41c0a232c94e664569d90c8f813edb5f9b0d5e7423e49  neon_1.html
  - a7916786ca550678db08792a9376578bce36c47fcc152269cee3c99a5b60ca64  neon_2.html
  - 9d09d26e44deb7e1d051776cbd17ebb9f5779ddb03bfd6471d7cd989b9a9f62b  neon_3.html
  - 150ed7e2c5dca18d7e4d83aaf019a748e872f5e99602b8bf3282b85e92e3a995  neon_4.html
