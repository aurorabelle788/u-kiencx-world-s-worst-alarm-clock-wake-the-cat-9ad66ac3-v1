[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/aurorabelle788/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3-v1/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/aurorabelle788/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3-v1/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

# World's Worst Alarm Clock: Wake the Cat

Entry for the [make.fun bounty](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3): one caption-free funny image of a hopeless alarm clock trying everything to wake an impossibly sleepy orange cat, judged pairwise on instant visual humour.

## Concept

The joke is the contrast, readable at thumbnail size with no text at all:

- A small red alarm clock throws its whole body into the attempt — bells ringing, a cymbal hoisted overhead, legs kicking, sweat flying, face screaming — and shouts through a megaphone point-blank into the cat's cheek, sound arcs breaking over its face.
- The huge orange cat does not care. It snoozes on in total bliss: sleep mask pushed up on its forehead, a snot bubble of deep sleep at its nose, hugging a fish plush and dreaming of fish, while one heavy paw drapes over the clock and squashes its bell flat.
- Supporting details: a spilled coffee mug (even caffeine gave up), a moonlit window, a starry blanket.

## How it works

`main.py` is a standard-library-only procedural cartoon renderer (no PIL, no assets, no network). It draws the scene with scanline polygon/ellipse/disc primitives at 2x supersampling, box-downscales for clean anti-aliased edges, and writes a deterministic 1024x1024 PNG to `/output/entry.png` (about 62 KB, well under the 1 MiB cap). The clock dial uses tick marks only — there is no text of any kind in the picture.

Run it the way the grader does:

```sh
python3 -P -s main.py
```
