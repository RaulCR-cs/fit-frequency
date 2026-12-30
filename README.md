# Fit Frequency

[![tests](https://github.com/RaulCR-cs/fit-frequency/actions/workflows/tests.yml/badge.svg)](https://github.com/RaulCR-cs/fit-frequency/actions/workflows/tests.yml)

![Banner](assets/banner.png)

Side note: I made the banner above in Blender, from this project's own numbers. No AI images.

Take a photo of an outfit and it turns it into a beat, a real color-theory compliment and a release card to post.

Try it: https://raulcr-cs.github.io/fit-frequency/

- It pulls the main colors out of the photo and ignores the background.
- The strongest color sets the key. How light, dark and vivid the colors are sets major or minor, the tempo and the genre (R&B, trap, lo-fi, house).
- The colors play the hook. The beat gets made live in the browser, no samples or libraries.
- Everything runs in the browser, so photos never leave the device.
- "White wall behind me" uses the wall as a light meter, so a dim room or a warm lamp doesn't change the song (see below).
- If a slightly different photo would give a different song, the app tells you and calls that one the B-side. "Play the B-side" switches to it.
- "Show the light map" reads the photo again in 77 kinds of light and colors each square by the song it gets. Tap a square to hear that one.
- "Save 15s clip" records the card and the beat as a video you can post. That happens in the browser too.

To run it locally, open `index.html` in a browser.

## Does the light change the song?

It shouldn't, the clothes are the same either way. `python -m experiments.lighting_test` reads four drawn outfits darker, brighter, warmer and cooler. Two fixes made it steadier: the app got better at telling a pale blue wall from a beige one, and a black, gray or white fit now gets a fixed key, since its "color" was really just camera noise.

| Outfit | Song changes (genre, key or major/minor), 0.5x to 1.5x (before, after) | Same song under a color tint, of 6 (before, after) |
|---|---|---|
| All black | 0, 0 | 1, 6 |
| Pastel | 7, 5 | 0, 0 |
| Bright | 2, 2 | 4, 4 |
| Sample (olive hoodie) | 0, 1 | 4, 4 |

The sample outfit got slightly worse: in a very dark photo (below 0.7x) it now changes once. Pastels are still the weak spot, because their colors sit close to a light background.

## Can the wall fix the light?

A dark room or a warm lamp changes the wall and the clothes by the same amount. So if you know the wall's white, you can correct the photo until the wall looks white again. `python -m experiments.wall_test` tried that on the same four outfits and five wall colors.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/wall-dark.png">
  <img src="assets/wall.png" width="400" alt="Bar chart. Reading the photo as it is: 8 song changes across brightness, 14 of 24 tints keep the song, 20 of 20 walls keep it. Wall color and brightness fixed: 3 changes, 24 of 24, 12 of 20.">
</picture>

It cut the song changes from 8 to 3, and every warm and cool tint kept the song (24 of 24, up from 14). The 3 left are all the pastel outfit in really bright photos, where the pale colors turn pure white and there's nothing left to fix.

Under a warm lamp though, a beige wall looks just like a white one. With the fix on, only 12 of 20 outfit and wall combos kept their song. So it's off by default and you turn it on with the "White wall behind me" switch.

## How sure is the song?

Some fits sit right on the edge between two songs. So the app checks itself: it reads every photo again 5% and 10% darker, brighter, warmer and cooler, and if any of those 8 reads gives a different song it says the fit is close to the line and names that song as the B-side. The bright outfit gets House in C minor, which is exactly what it turned into in slightly darker or cooler light.

`python -m experiments.edge_test` checks if the warning actually means anything. It takes four drawn outfits from dark to bright, then tints them warm and cool, and looks at whether the photo before each song change already had the warning.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/edge-dark.png">
  <img src="assets/edge.png" width="400" alt="Rows of squares, one per photo brightness from 0.5x to 1.5x, for four outfits. With the white wall switch off, the square before each of the 8 song changes was flagged, and the olive and pastel rows are flagged almost all the way across. With the switch on, 3 of 3 changes had a warning first. With the switch off and warm and cool tints included, 18 of 18 changes came after a warning and 11 were the B-side the app had named.">
</picture>

With the wall switch off there were 18 song changes and the app had warned before 18 of them. 11 turned into the exact B-side it named.

It does warn a lot though. It gave 63 warnings and 45 of them had no song change right after, 21 of those on the olive outfit. With the switch on it gave 10 warnings and 7 had no change after. An older version tried fewer reads (6, or 4 with the switch on). It gave 40 warnings and missed 2 of the 18 changes, both cool tints on the olive outfit. It's also only four drawings, not real photos, and a change here means a new genre or key. I didn't check the melody or tempo.

## The light map

The warning only tries 8 changes of light. The light map tries 77: brightness from 0.75x to 1.25x going across, and a color cast from 15% warm at the top to 15% cool at the bottom. The middle square is the photo as it is. The sample outfit keeps its song in 55 of the 77, and a photo 10% cooler moves it from D minor to D# minor.

`python -m experiments.map_test` draws the map for 200 outfits made from random colors in the app's color list, with the wall switch off and on.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/map-dark.png">
  <img src="assets/map.png" width="400" alt="200 small light maps, one per random outfit, sorted from the steadiest to the shakiest. A filled square kept its song. Gold maps are outfits the app warned about, and it called the rest steady. The lower ones are mostly empty and nearly all gold. It warned about 154 of 170 shaky outfits and 2 of the 30 others.">
</picture>

With the switch off, the median outfit keeps its song in 47% of the squares. 106 of the 200 lose it in more than half, and 4 keep it everywhere. With the switch on the median is 88%, 3 lose it in more than half and 30 keep it everywhere.

The key is what moves most often. With the switch off, among the squares where the song changed, the key was different in 50%, the genre in 46% and major or minor in 31%.

The maps also decided what the warning tries. An outfit counts as shaky if its song changes in more than a quarter of the 68 squares the warning never looks at, and 170 of the 200 are. The old 6 reads warned about 123 of those. Adding the 10% warm and cool casts catches 154, and warns about 2 of the 30 steady ones. With the switch on it goes from 5 of 52 to 13 of 52, so most shaky outfits still get no warning there.

I picked the 8 reads using those outfits, so I checked them on a second 200 (`--seed 2`). The old 6 reads warned about 129 of 174 shaky outfits there and the 8 warned about 158, plus 1 of the 26 steady ones. With the switch on it went from 11 of 52 to 22 of 52.

The price is that the app now warns on 156 of the 200 outfits with the switch off, up from 123. These are drawings in random colors, which isn't how people dress, so real photos could give quite different shares.

## Project layout
```
index.html         the whole app: color reading, music, compliment and release card, no build step
experiments/       the lighting, wall, B-side and light map tests above
results/           what the experiments saved: lighting, wall, edge, map and map_check (.json)
chart_wall.py      draws assets/wall.png and wall-dark.png from results/wall.json
chart_edge.py      draws assets/edge.png and edge-dark.png from results/edge.json
chart_map.py       draws assets/map.png and map-dark.png from results/map.json
tests/             run on every push, and one checks the numbers on this page against results/
assets/            banner and charts
og.png             link preview image
banner.webp        smaller copy of the banner for the page
banner-phone.webp  a tighter crop of it for phones
```

## Next steps
- [x] Light map: hear the photo in 77 kinds of light, and test the warning on 200 random outfits
- [ ] Make the key harder to tip over, since it's what changes most often in the light map
- [ ] Tune where each genre starts on 5 real outfits
- [ ] Try the wall switch on real mirror selfies, in daylight and under a lamp
