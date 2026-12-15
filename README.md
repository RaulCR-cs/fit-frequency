# Fit Frequency

[![tests](https://github.com/RaulCR-cs/fit-frequency/actions/workflows/tests.yml/badge.svg)](https://github.com/RaulCR-cs/fit-frequency/actions/workflows/tests.yml)

![Banner](assets/banner.png)

Side note: I made the banner above in Blender, from this project's own numbers. No AI images.

Take a photo of an outfit and it turns it into a beat, a real colour-theory compliment and a release card to post.

Try it: https://raulcr-cs.github.io/fit-frequency/

- Colours come from the photo with k-means clustering, with the background removed.
- The strongest colour's hue sets the key. How light, dark and vivid the colours are sets major or minor, the tempo and the genre (R&B, trap, lo-fi, house).
- The palette plays the hook. The beat is synthesised live with the Web Audio API, with no samples or libraries.
- Everything runs in the browser, so photos never leave the device.
- "White wall behind me" uses the wall as a light meter, so a dim room or a warm lamp doesn't change the song (see below).
- "Save 15s clip" records the card with a live equalizer and the beat as a 1080x1350 video (MP4 in Chrome and Safari, WebM in Firefox). It's recorded in the browser too, so nothing is uploaded.

To run it locally, open `index.html` in a browser.

## Does the light change the song?

It shouldn't: the clothes are the same whether the photo is dark or bright. `python -m experiments.lighting_test` reads four drawn outfits again with every pixel scaled from 0.5x to 1.5x and with warm and cool casts. Two changes made the reading steadier. The background is now told apart in CIELAB, where a pale blue wall and a beige one differ even at the same brightness. And a black, grey or white fit gets a fixed key, because its "hue" was camera noise that moved the key by up to 5 semitones.

| Outfit | Song changes (genre, key or major/minor), 0.5x to 1.5x (before, after) | Same song under a colour cast, of 6 (before, after) |
|---|---|---|
| All black | 0, 0 | 1, 6 |
| Pastel | 7, 5 | 0, 0 |
| Bright | 2, 2 | 4, 4 |
| Sample (olive hoodie) | 0, 1 | 4, 4 |

The sample outfit got slightly worse: in a very dark photo (below 0.7x) it now changes once. Pastels are still the weak spot, because their colours sit close to a light background.

## Can the wall fix the light?

A darker photo or a warm lamp changes the wall and the clothes by the same amount. So if the wall is known to be white, scaling each colour channel until the wall reads white undoes the light. `python -m experiments.wall_test` tried this on the same four outfits, plus five other wall colours (white, pale blue, beige, sage, charcoal) to see what it costs.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/wall-dark.png">
  <img src="assets/wall.png" width="400" alt="Bar chart. Reading the photo as it is: 8 song changes across brightness, 14 of 24 casts keep the song, 20 of 20 walls keep it. Wall colour and brightness fixed: 3 changes, 24 of 24, 12 of 20.">
</picture>

Fixing the wall's colour and brightness cut song changes across 0.5x to 1.5x brightness from 8 to 3. Every warm and cool cast kept the song (24 of 24, up from 14). Pastel, the weak spot above, now holds the same song from 0.5x to 1.2x instead of 0.8x to 1.15x. All 3 changes left are pastel photos at 1.25x and brighter, where the pale colours clip to pure white and there's nothing left to correct.

The catch is that the photo can't tell a beige wall from a white wall under a warm lamp. With the fix on, only 12 of 20 outfit and wall pairs kept their song. A charcoal wall moved all four outfits and beige moved two. Even a white wall moved the bright outfit from C major to C minor, because its lightness (0.51) sits right on the major and minor line at 0.5. So the app doesn't guess: the fix is off by default and the "White wall behind me" switch turns it on. `tests/test_wall.py` checks that with the switch on, a pastel fit at 0.6x brightness or under a warm cast gets the same song as the well lit photo.

## Project layout
```
index.html         the whole app: colour reading, music, compliment and release card, no build step
experiments/       lighting_test.py (same outfits under different light) and wall_test.py (the wall fix)
results/           what the experiments saved: lighting.json, wall.json
chart_wall.py      draws assets/wall.png and wall-dark.png from results/wall.json
tests/             test_clip.py records a clip, test_wall.py checks the wall switch, both run on every push
assets/            banner and charts
og.png             link preview image
banner.webp        smaller copy of the Blender banner for the page header
banner-phone.webp  a tighter crop of it for phones
```

## Next steps
- [x] Export a 15s clip (canvas and audio to video)
- [x] Check the song stays the same in different light (see above)
- [x] Use the wall to correct dim light and colour casts, as an opt in switch (see above)
- [ ] Tune the genre thresholds on 5 real outfits
- [ ] Try the wall switch on real mirror selfies, in daylight and under a lamp
