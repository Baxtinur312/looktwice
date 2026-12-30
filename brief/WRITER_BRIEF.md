# Brief for kiosk writers
Write 12 different Korean self-order kiosks as web pages. They will be used once to test a reading assistant for blind customers. You must know nothing about how that assistant works, so that the test is fair.

## Read only these two files
- `/home/user/workspace/looktwice_r2/brief/CONTRACT.md`: what every page must offer
- `/home/user/workspace/looktwice_r2/brief/validate.py`: the checker

Please do not open anything else in `/home/user/workspace` (no other kiosk pages, no source code, no records). Do not search past conversations about this project.

## What to make
- 12 files, `NAME_01.html` to `NAME_12.html`, in your own folder (given in your message). Each file stands alone: one HTML file with everything inside, no network.
- Each one should look like a kiosk you could meet in a real Korean shop: chain cafes, small independent cafes, burger, chicken, gimbap and snack shops, bakery, ice cream, dessert, tea, noodle or rice-bowl shops. Use the wording, menu names, prices and option names that such shops really use.
- Do not make them easier or harder on purpose. No tricks, no puzzles, no deliberately broken design. Ordinary good, average and slightly clumsy designs are all fine, as in real life.
- Make them clearly different from each other: the layout of the menu, where the tabs, basket and pay button are, one options window or several steps or a full page, light and dark colours, letter style, the words on the buttons, the first screen, pop-ups, extra steps (points, bags, add-on offers), payment page.
- You may share a small JavaScript core between your pages (state, basket, contract functions), but write the look, layout, flow and wording of every page separately.
- Installed fonts you may name in CSS: Noto Sans CJK KR, Noto Serif CJK KR, NanumGothic, NanumMyeongjo, Do Hyeon, Gowun Dodum, IBM Plex Sans KR, Jua, Black Han Sans. No web fonts, no image files. Draw pictures with CSS or inline SVG. Do not use emoji.
- About a third of the pages should have a moving advert area (`hasAd`, `tickAd`).

## Check
Run `python3 /home/user/workspace/looktwice_r2/brief/validate.py /full/path/file.html` until every page prints PASS. The computer is small (2 cores): check at most two pages at a time. Look at a few screenshots yourself so that nothing overlaps or is cut off. Delete your screenshots and helper files at the end; disk space is short, so keep everything under 40 MB.

## Report
Message me only: "done", the number of pages that pass, and any page that does not. **Do not describe the designs, the wording or anything special about them**, because I must not know them before the test.
