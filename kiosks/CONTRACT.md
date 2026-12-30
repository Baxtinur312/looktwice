# Kiosk page contract v2 (simulator only)
Each kiosk is ONE self-contained HTML file, 1080 x 1920 CSS px portrait, no network, Korean UI, like a real Korean cafe or fast-food kiosk.
The assistant under test sees camera pixels only. Everything below is for the simulator and the scorer.

## Required JavaScript
- URL parameter `?seed=N` (default 1): changes item order, prices and at least some colours. Same seed = identical page.
- `kioskMenu()` -> `[{id, name, base, cat, price, fixedTemp, temps, sizes}]`
  - `name`: text shown on the card. `base`: name without temperature words (e.g. name "아이스 아메리카노" -> base "아메리카노").
  - `fixedTemp`: 'HOT' | 'ICE' | null (used when temperature is part of the item name). `temps`: subset of ['HOT','ICE'] to choose from, or [].
  - `sizes`: `[{key:'S'|'M'|'L', label, add}]` or [].
  - `soldout`: true if it cannot be ordered.
- `kioskState()` -> `{screen, modal, togo, sel, cart, total, method, done}`
  - `screen`: 'start' | 'menu' | 'options' | 'cart' | 'pay' | 'extra' | 'done'. `modal`: null or a string. `togo`: null | 'here' | 'togo'.
  - `cart`: `[{base, temp, size, qty, price}]` with temp 'HOT'|'ICE'|null (null if the item has no temperature), size 'S'|'M'|'L'|null, price = unit price including size surcharge. `total`: number of won.
  - `screen` must be 'pay' exactly when the payment-method choice is visible. Choosing a method sets `method`, `done=true`, `screen='done'`.
- `triggerPopup(kind)`: works on any screen before 'done'.
  - 'promo': advert or upsell popup that adds something if accepted. 'timeout': "are you still there" popup. 'notice': information popup with one button.
- `mutate(kind, seed)`: silent change with NO popup, on the menu screen (return false if impossible on the current screen).
  - 'swap': two visible items trade places. 'price': one visible item's price changes by one digit. 'soldout': one visible item becomes sold out.
- `tickAd(n)`: if the kiosk has a moving advert area, show advert frame n (0..5); otherwise do nothing. `hasAd` boolean on window.
- No CSS animations or transitions. The simulator adds fades itself.

## Required markup
Every tappable control carries `data-gt="<role>:<value>"`, on the element that receives the tap. Roles and values:
`start:here`, `start:togo`, `start:any` (a "touch to start" screen), `cat:<name>`, `item:<id>`, `opt:temp=HOT|ICE`, `opt:size=S|M|L`, `opt:other=<x>`,
`next:step` (go to the next option step or confirm an optional step), `add:cart`, `cart:open`, `pay:go`, `method:<x>`, `close:popup` (dismiss a popup WITHOUT accepting anything), `close:options`,
`other:<x>` (accept an offer, quit, language, staff call...), `inc:<x>`, `dec:<x>`, `remove:<x>`, `nav:next`, `nav:prev` (menu pages), `nav:home`, `back:<x>`.
Taps outside any control do nothing. Tappable areas must be at least 60 x 60 px. A sold-out item must not carry data-gt.

## Flow
start -> menu -> options (popup or full page, one or several steps) -> cart visible in the menu or on its own page -> optional 'extra' step (upsell, points/membership) -> pay -> done.
- At least 3 categories, at least 14 items, at least 6 drinks with a HOT/ICE choice (as options or as separate items), at least 4 with sizes. No drag scrolling; use page buttons if items do not fit.
- Prices 1,500 to 9,900 won. Use names that are easy to confuse (아메리카노 / 디카페인 아메리카노, 카페라떼 / 바닐라라떼).
- Default options may be anything, including a wrong temperature.
- An order of any single non-sold-out item must be possible in 14 presses or fewer.
- The cart must show item, temperature, size and price as text before or on the payment screen. The total must be visible on the payment screen or the screen before it.
