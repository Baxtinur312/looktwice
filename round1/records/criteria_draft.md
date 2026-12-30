# Pass criteria for the held-out test (DRAFT, not frozen)

Status: draft. It becomes binding only when `criteria_frozen.md` is written with code and page hashes, before any held-out page is opened.

## What is tested
A simulation. Real web pages play the kiosk, a rendered camera sees them, a simulated user acts only on spoken cues.
It does not test real glass, a real camera, the DEEPX board, or a blind person.

## Pages
12 kiosk pages written by three other AI models. The builder of the device has not seen them. Hashes in `heldout_sha256.txt`.

## Runs
| Set | Content | Modes |
|---|---|---|
| Orders | 12 pages x 8 orders = 96, each with 0 to 3 random screen changes | live check on, and the same seeds with it off |
| Timed changes | 12 pages x 16 = 192, one change placed from 0.8 s before to 0.05 s after the relay closes | live check on and off |

## Criteria
| # | Measure | Pass |
|---|---|---|
| 1 | Orders that reach the payment screen with exactly the right item, temperature, size, quantity and eat-in/take-away | at least 85% |
| 2 | Orders the device calls correct that are wrong | 0 |
| 3 | Presses that land on a changed screen when the change was visible 200 ms or longer | 0 |
| 4 | Wrong presses in the timed-change set, live check on versus off | at least 80% fewer |
| 5 | Squeezes refused or stopped with no real change on screen | at most 5% |

Always reported, even if bad: every failure by cause, presses inside the 0 to 200 ms window, median and 95th percentile order time, share of orders that end by asking for help, results per page.
