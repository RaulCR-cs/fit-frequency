# Fit Frequency

[![tests](https://github.com/RaulCR-cs/fit-frequency/actions/workflows/tests.yml/badge.svg)](https://github.com/RaulCR-cs/fit-frequency/actions/workflows/tests.yml)

![Banner](assets/banner.png)

Side note: I made the banner above in Blender, from this project's own numbers. No AI images.

Take a photo of an outfit and it turns it into a beat, a real colour-theory compliment and a release card to post.

Try it: https://raulcr-cs.github.io/fit-frequency/

- It pulls the main colours out of the photo and ignores the background.
- The strongest colour sets the key. How light, dark and vivid the colours are sets major or minor, the tempo and the genre (R&B, trap, lo-fi, house).
- The colours play the hook. The beat gets made live in the browser, no samples or libraries.
- Everything runs in the browser, so photos never leave the device.
- "White wall behind me" uses the wall as a light meter, so a dim room or a warm lamp doesn't change the song (see below).
- If a slightly different photo would give a different song, the app tells you and calls that one the B-side. "Play the B-side" switches to it.
- "Save 15s clip" records the card and the beat as a video you can post. That happens in the browser too.

To run it locally, open `index.html` in a browser.

## Does the light change the song?

It shouldn't, the clothes are the same either way. `python -m experiments.lighting_test` reads four drawn outfits darker, brighter, warmer and cooler. Two fixes made it steadier: the app got better at telling a pale blue wall from a beige one, and a black, grey or white fit now gets a fixed key, since its "colour" was really just camera noise.

| Outfit | Song changes (genre, key or major/minor), 0.5x to 1.5x (before, after) | Same song under a colour tint, of 6 (before, after) |
|---|---|---|
| All black | 0, 0 | 1, 6 |
| Pastel | 7, 5 | 0, 0 |
| Bright | 2, 2 | 4, 4 |
| Sample (olive hoodie) | 0, 1 | 4, 4 |

The sample outfit got slightly worse: in a very dark photo (below 0.7x) it now changes once. Pastels are still the weak spot, because their colours sit close to a light background.

## Can the wall fix the light?

A dark room or a warm lamp changes the wall and the clothes by the same amount. So if you know the wall's white, you can correct the photo until the wall looks white again. `python -m experiments.wall_test` tried that on the same four outfits and five wall colours.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/wall-dark.png">
  <img src="assets/wall.png" width="400" alt="Bar chart. Reading the photo as it is: 8 song changes across brightness, 14 of 24 tints keep the song, 20 of 20 walls keep it. Wall colour and brightness fixed: 3 changes, 24 of 24, 12 of 20.">
</picture>

It cut the song changes from 8 to 3, and every warm and cool tint kept the song (24 of 24, up from 14). The 3 left are all the pastel outfit in really bright photos, where the pale colours turn pure white and there's nothing left to fix.

Under a warm lamp though, a beige wall looks just like a white one. With the fix on, only 12 of 20 outfit and wall combos kept their song. So it's off by default and you turn it on with the "White wall behind me" switch.

## How sure is the song?

Some fits sit right on the edge between two songs. So the app checks itself: it reads every photo again a bit darker, brighter, warmer and cooler, and if any of those gives a different song it says the fit is close to the line and names that song as the B-side. The bright outfit gets House in C minor, which is exactly what it turned into in slightly darker or cooler light.

`python -m experiments.edge_test` checks if the warning actually means anything. It takes four drawn outfits from dark to bright, then tints them warm and cool, and looks at whether the photo before each song change already had the warning.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/edge-dark.png">
  <img src="assets/edge.png" width="400" alt="Rows of squares, one per photo brightness from 0.5x to 1.5x, for four outfits. With the white wall switch off, the square before each of the 8 song changes was flagged, and the pastel row is flagged almost all the way across. With the switch on, 3 of 3 changes had a warning first. With the switch off and warm and cool tints included, 16 of 18 changes came after a warning and 9 were the B-side the app had named.">
</picture>

With the wall switch off there were 18 song changes and the app had warned before 16 of them. 9 turned into the exact B-side it named. The two it missed were cool tints on the olive outfit.

It does warn a lot though. It gave 40 warnings and 24 of them had no song change right after, 13 of those on the pastel outfit. It's also only four drawings, not real photos, and a change here means a new genre or key. I didn't check the melody or tempo.

## Project layout
```
index.html         the whole app: colour reading, music, compliment and release card, no build step
experiments/       the lighting, wall and B-side tests above
results/           what the experiments saved: lighting.json, wall.json, edge.json
chart_wall.py      draws assets/wall.png and wall-dark.png from results/wall.json
chart_edge.py      draws assets/edge.png and edge-dark.png from results/edge.json
tests/             run on every push, and one checks the numbers on this page against results/
assets/            banner and charts
og.png             link preview image
banner.webp        smaller copy of the banner for the page
banner-phone.webp  a tighter crop of it for phones
```

## Next steps
- [x] Export a 15s clip as a video
- [x] Check the song stays the same in different light (see above)
- [x] Use the wall to correct dim light and colour tints, as an opt in switch (see above)
- [x] Warn when a fit is close to the line and offer its B-side (see above)
- [ ] Tune where each genre starts on 5 real outfits
- [ ] Try the wall switch on real mirror selfies, in daylight and under a lamp
