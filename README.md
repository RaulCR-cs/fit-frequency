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
- "Save 15s clip" records the card with a live equalizer and the beat as a 1080x1350 video (MP4 in Chrome and Safari, WebM in Firefox). It's recorded in the browser too, so nothing is uploaded.

To run it locally, open `index.html` in a browser.

## Does the light change the song?

It shouldn't: the clothes are the same whether the photo is dark or bright. `python lighting_test.py` reads four drawn outfits again with every pixel scaled from 0.5x to 1.5x and with warm and cool casts. Two changes made the reading steadier. The background is now told apart in CIELAB, where a pale blue wall and a beige one differ even at the same brightness. And a black, grey or white fit gets a fixed key, because its "hue" was camera noise that moved the key by up to 5 semitones.

| Outfit | Song changes (genre, key or major/minor), 0.5x to 1.5x (before, after) | Same song under a colour cast, of 6 (before, after) |
|---|---|---|
| All black | 0, 0 | 1, 6 |
| Pastel | 7, 5 | 0, 0 |
| Bright | 2, 2 | 4, 4 |
| Sample (olive hoodie) | 0, 1 | 4, 4 |

The sample outfit got slightly worse: in a very dark photo (below 0.7x) it now changes once. Pastels are still the weak spot, because their colours sit close to a light background.

## Project layout
```
index.html         the whole app: colour reading, music, compliment and release card, no build step
lighting_test.py   reads the same outfits under different light and saves out/lighting.json
tests/test_clip.py records a clip in a headless browser and fails on any page error, run on every push
assets/            banner
og.png             link preview image
```

## Next steps
- [x] Export a 15s clip (canvas and audio to video)
- [x] Check the song stays the same in different light (see above)
- [ ] Tune the genre thresholds on 5 real outfits
