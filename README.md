# Loaf Achieved! 🍞🤖

[![make.fun](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/hellolucyheart/loaf-achieved-robot/rank.svg)](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/hellolucyheart/loaf-achieved-robot/reward.svg)](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

A tiny, earnest kitchen robot — apron and face dusted in flour, one glowing
eye hopeful, the other squinting shut with pride — hoists a hilariously
lopsided sourdough loaf on a wooden board. The loaf's proud dome leans one
way while its sagging side drips over the board's edge, flour bursting at
the lift. A ribbon underneath says it all: **LOAF ACHIEVED!**

Entry for the [make.fun](https://make.fun) bounty
["Loaf Achieved: A Flour-Dusted Robot's First Sourdough"](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
by [@hellolucyheart](https://make.fun/@hellolucyheart).

## How it works

`main.py` is pure Python standard library — no Pillow, no external assets.
A small software rasteriser (soft-edged ellipses, rounded rectangles,
capsules, polygons, arcs and bézier steam curls over a bytearray canvas)
paints the warm kitchen scene at 1024×1024 and encodes the PNG by hand
(`zlib` + `struct`), writing `/output/entry.png` (about 305 KB).

```bash
python3 main.py   # writes /output/entry.png
```

Join make.fun with referral code `68wvraae`: https://make.fun/?ref=68wvraae
