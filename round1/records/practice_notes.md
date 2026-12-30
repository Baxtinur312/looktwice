# Practice notes (not scored)
- 30 Dec, 04:50 KST: kiosks/dev/opus_1..4.html are practice pages written by Claude Opus 5.6. Its reviewer had read brain.py, parse.py, device.py and parts of dev.html/dev2.html earlier, so these pages are used to find faults only. Their success rate is not an estimate for unseen kiosks and must not be quoted as one.
- 30 Dec, 05:10 to 05:45 KST: kiosks/dev/opus_5.html and opus_6.html, two more practice pages by Opus 5.6, asked to be as different as possible. First contact with the reader and planner, perfect camera, no simulated hand: opus_5 1 of 6 and opus_6 0 of 6 orders. The faults were general (words for sizes such as 세 스쿱, prices without a plus sign, framed popups, totals on two lines) and were fixed in general code, never per page. These first-contact numbers show that a new kiosk can still defeat the reader. They are also not an estimate for the held-out pages.

## 30 Dec, 5:55 AM KST: scoring rule changed before the freeze
- Change: pressing "No" to an extra (for example "아니요" to separate wrapping) now counts as neutral. Before, it counted as a wrong press.
- Why: it leaves the order as the customer asked. It was noticed because opus_6 (a practice kiosk) was given 2 wrong presses in an order that ended correct.
- Direction: this makes the wrong-press count more lenient. It applies equally with the check on and off, and it does not change what counts as a correct order.
- Timing: made after seeing two rehearsal orders and before any held-out page was opened or run.
- The rehearsal was stopped after those two orders and restarted, so all its stages use one code version. The two orders are kept in runs/old_q3 (code dd2a2ae19338).

## 30 Dec, 6:20 AM KST: first contact on three more new practice kiosks (perfect camera, no simulated hand, 12 orders each)
- opus_7 (ordinary franchise look): 0 of 12 with the code of 6:10 AM. After one general fix (labels with their own button inside one bar are no longer merged) it was still 0 of 12, now failing at the last page instead of the first.
- opus_8 (first contact, after that fix): 6 of 12, no wrong press and no wrong order called correct.
- opus_9 (dark theme, prices such as 4.5, first contact): 0 of 12, all stopped at the eat-in or take-away page.
- Orders fail by stopping ("not found", "same press repeated"), not by buying the wrong thing. These pages are used only to find faults and are not evidence for unseen kiosks.
- opus_10 (first contact, code after the opus_7 to opus_9 fixes): the first 3 orders all failed; the run then stopped because the disk was full, so there is no full 12-order figure. In one of them the device opened and added a different dish; it ended as "basket not confirmed", not as correct. A guard was added: options of a product that is not the ordered one are left, never added.
- First contact at about 6:31 AM: opus_11 (burger shop) 0 of 12, all stopped on the first page. opus_12 (English-first cafe): the first 4 orders failed (no wrong product paid for); see below for the count after fixes.
- opus_12, corrected count: 11 orders were seen at first contact and all 11 failed (the line above mentions only the first 4).

## 30 Dec, 6:33 to 6:40 AM KST: first contact on opus_13 (bingsu shop) and opus_14 (dark bakery), perfect camera, no simulated hand
- opus_13: 0 of the 10 orders seen before the run was stopped. In one of them the device accepted an offer for a waffle nobody had ordered (a button worded "좋아요, 담아 주세요"). It ended as "no way to pay", not as correct.
- opus_14: 0 of 12, all stopped on the first page ("싸 드릴까요?").
- After the first fix on opus_14, one run also pressed a "+" that had been read as "×" and so raised the number of cups. It ended as "no way to pay", not as correct. The strokes of a lone + or × are now checked directly.
- First contact totals so far on ordinary unseen practice pages (opus_5 to opus_14): 7 of 96 orders seen were correct. This is the honest picture of how the reader met new designs up to 6:40 AM. Later results on the same pages come after fixes and are not evidence.
- The simulated customer (customer_picks in world.py) now also compares each half of a two-language label. This is more lenient, and it was changed before the freeze and before any held-out page was opened or run.

## 30 Dec, 6:41 to 6:47 AM KST: first contact on opus_15 to opus_18, perfect camera, no simulated hand
- opus_15 (dense staff-canteen grid): 0 of the 5 orders seen were correct before the run was stopped.
- opus_16 (cinema snack bar): 0 of 12 (a run in which the page buttons still had their earlier wording).
- opus_18 (icons, very few words): 0 of the first 5 orders seen were correct, and 0 of 5 more after the first fix (the price "× 2,500" was read as "2 cups", so the device refused to pay).
- opus_17 (snack bar with 주문하기 on each card): 11 of 12 correct with no wrong press. The code had never been run on this page and no fix had been made for it, but its author had described its layout to us beforehand, and its author had read our source code. The one failure was "item not found".
- First contact totals so far (opus_5 to opus_18): 18 of 130 orders seen were correct. Later results on these pages come after fixes and are not evidence.
- After general fixes (7:00 AM): opus_15 12 of 12 and opus_16 12 of 12 with the perfect camera, opus_18 10 of 12 before its last two fixes. These are results after tuning, not evidence.
- opus_2, order 0, with the simulated camera and hand: in an earlier run the pen pressed the tab next to the one it wanted, because the thin lines between the tabs vanished in the camera picture and the pressing area covered two tabs. The pressing area now ends close to the label when no line is found. The same order then ended correctly with every press right.

## 30 Dec, 7:03 to 7:10 AM KST: first contact on fresh practice pages whose layout was not described to us
The author was asked for ordinary shops, not for faults, and not to read our source again (it had read it earlier in the night). Perfect camera, no simulated hand.
- opus_19 (low-price coffee chain): 11 of 12 correct, no wrong press. The one failure was a notice window whose button bar has another colour.
- opus_20 (toast shop): 0 of the 4 orders seen before the run was stopped. All four stopped at the button "주문서에 넣기" (put on the order slip), a wording the reader did not know.
- opus_20 after adding the "put it on ..." wording family: 12 of 12 (after a fix, so not evidence).
- opus_21 (library cafe): 9 of 12 correct, no wrong press. All three failures: a small "1" between minus and plus was read as 7, twice as "wrong number of cups" and once, with a name on two lines, as "basket not confirmed". The author edited the file (20 bytes) while this run was going on, so part of it saw the earlier version. Not a clean count.
- opus_22 (ice cream and drinks): 3 of 12 correct, 8 presses on nothing or on a button that could not work yet. Cause: the choice buttons are only 10 to 12 grey levels darker than the white panel, so the reader merged the whole panel into one button.
- Clean count with the code saved before any of these four pages was seen (`src_fc3`): see the table at the end.
- The author's own caution: it had read our source earlier the same night, it knew which older pages failed first, and the four pages share one state core. So: raw counts per page, no general success rate.

### Table: first contact on opus_19 to opus_26
Perfect camera, no simulated hand, 12 orders per page, each page run with code saved before that page was opened. Counts read from the run logs.

| Page | Shop | Correct | Wrong presses |
|---|---|---|---|
| opus_19 | low-price coffee chain | 11 of 12 | 0 |
| opus_20 | toast shop | 0 of 12 | 6 |
| opus_21 | library cafe | 9 of 12 | 0 |
| opus_22 | ice cream and drinks | 3 of 12 | 8 |
| opus_23 | burger shop | 11 of 12 | 2 (both: choosing "단품", only the item; no longer counted as wrong, see the criteria) |
| opus_24 | bakery cafe | 7 of 12 | 3 (one order: "디카페인 아메리카노" taken for "아메리카노" because only the second line of the name was read; ended as "basket not confirmed", not as correct) |
| opus_25 | noodle shop | 5 of 12 | 0 |
| opus_26 | lunch box and coffee shop | 3 of 12 | 0 |
| Total | | 49 of 96 | 19 |

- The opus_19 file was still edited during its very first run (11 of 12, no wrong press). The number in the table is a repeat on the final file with the same code, saved before the page was opened: again 11 of 12, no wrong press.
- opus_19 to 22 were run with `src_fc3`. opus_23 to 26 were run with later code that already had fixes from the earlier pages, but none from the page itself. opus_25 and 26 were run after a fix for opus_24.
- opus_23 was started a few minutes before its author sent the hash. The file had the same hash when it arrived.
- First contact over all ordinary practice pages (opus_5 to opus_26): 18 of 130 plus 49 of 96, so 67 of 226 orders seen.
- Same caution: one author, one shared state core, and the author had read our source earlier that night. Raw counts per page only.

### Morning of 30 December: regression and camera rehearsal (practice pages only, not evidence)
- After the fixes for opus_19 to 26, all ordinary practice pages were run again with a perfect camera, seed 1, six orders each. First result per page: 6 of 6 on opus_1, 3, 4, 5, 7, 10 to 18, 20, 21 and 22; 5 of 6 on opus_8, 9, 19 and 23; 3 of 6 on opus_6. opus_2 was not finished. The failed orders were looked at and their causes fixed: a name on two lines above an English line (opus_8), and "eat in" that was already selected, so that pressing it changed nothing (opus_6, then 6 of 6).
- A first camera rehearsal (simulated camera, hand, noise and changes; opus_17, 22 and 24) finished 4 orders: 1 correct, 1 program error, 2 "not correct" endings. No wrong press. Faults found and fixed: the program error; a menu tab that is not recognised for a moment was forgotten (tabs are now remembered); the word for a size read differently a second time; and an advert that opened at the moment "Add" was pressed took the press, after which the device believed that the drink had been added.
- These faults did not show with the perfect camera. So correct orders in the scored run (mark 1) are the mark most at risk, and we say so before the run.
- After those fixes the camera rehearsal went on with code that changed between runs. Every page below failed at least once with the simulated camera before its fix; each result is the last try, after fixes, so it is not evidence: opus_17 orders 0 and 1 correct, opus_22 orders 0 and 1 correct, opus_24 order 1 correct, opus_25 orders 0 and 1 correct. Presses that hit nothing also happened in these runs.
- opus_26 order 0 with the camera: time-out at 240 s and one wrong press. The name and the price of a drink stand far apart on that page, the reader did not join them, took the drink name for a menu tab and pressed it. Fixed with a general rule: when the same gap between a name and a price repeats on at least three cards, they belong together; and a word with a bare price under it is never a tab. After the fix opus_26 with the perfect camera: 6 of 6.
- Other faults the camera showed and the perfect camera had hidden: the pen tip covering words, an aim point too far from the words, hot/cold choices taken for menu tabs, question headings joined to an answer, "eat in" that was already selected, a tab forgotten when it was hidden for a moment.
- Second camera try of opus_26 order 0 (after the fix above): the order was right on the kiosk and every press was right, but the device ended with "basket not confirmed". The "+500원" of the large size stands at the far end of its row and was not joined to it, so the expected price was 500 won too low and the device refused to confirm. Fixed with a general rule: an extra on the same row as the chosen size counts if the Add button went up by exactly that amount. Two checks were added (68 in total).
- Other rehearsal orders with the camera in the same hour: opus_26 order 1 correct after a sold-out drink, a time-out and an advert (202 s); opus_20 order 0 correct with two presses that hit nothing.
- Perfect camera after these changes, seed 1, six orders each: opus_26, 17, 19, 24 and 5 all 6 of 6.
- First trial of the timed test (set C) with today's code, opus_17, one order: the unchanged replay did not repeat exactly in 1 of 2 self-checks. Cause: after a press that hit nothing, the browser drew the same page again with 20 pixels one grey level different, and the simulator counted this as a new picture. Differences of at most 2 of 255 grey levels are now ignored by the simulator.
- The same trial showed a wrong aim: the last tab of a menu column looked much taller than it is, and the pen aimed at the middle of the empty space below it, twice. The aim now stays at the name of the tab. One check was added (69 in total).
- opus_26 order 0 with the camera after the fix for the far-away extra: correct, confirmed by the device, 87 s.
- Perfect camera, seed 1, six orders each, before these last two changes: opus_12, 9, 15, 7, 13 and 20 also 6 of 6, so 66 of 66 over eleven pages. These pages were all used for tuning, so this is not evidence.
- Second trial of the timed test after both fixes (opus_17 and opus_21, seed 2, one order each, stopped before the last pairs): both clean orders correct with the camera, all 4 unchanged replays exact. Of 13 finished pairs, 8 had a change 0.08 s or more before the relay: 8 wrong presses with the check off, 0 with it on. The 5 pairs with a change at or after closing gave a wrong press both ways, as expected. The scoring program was run on these files and handled missing pairs as the plan says. Practice pages, so not evidence.

## Notes while the scored run was running (30 Dec, morning). No frozen file was changed.
- Making the voice for the demo showed that the simulated customer reacts about 0.7 to 1.2 s after a spoken line begins. A real voice needs 2 to 3 s for a line with two directions. So the order times in the simulation are too short. This does not change the paired "second look" test, but it makes the time limit easier to meet. Stated in the proposal.
- Demo recording, sold-out trick: with the second look on, the press was refused. About four seconds later the device guided the pen to the same drink again, although it was now marked sold out. The page had a mark "품절" over the picture. Seen in the demo recording only; to be checked after the run.
- Cause of the sold-out case above: the text reader did read "품절", but the layout step did not join a mark that lies on the picture to the product under it. Fixed in the development copy only (`kp_dev`), after the freeze. The scored run uses the old code, so its results do not include this fix.
- Set A finished at 10:26 KST: 59 of 96 orders correct, so pass mark 1 (82 of 96) is NOT met. No wrong order was called correct. The run goes on unchanged with sets B and C.
- Demo video: recorded runs `demo/rec_final2.pkl` and `demo/rec_add.pkl`, page `runs/dev2_e.html` (practice page, seed 7). Page and moment were chosen so that the advert's button lies under the pen. It is an illustration, not a measurement.
