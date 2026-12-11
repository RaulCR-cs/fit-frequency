# Fit Frequency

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

## Next steps
- [x] Export a 15s clip (canvas and audio to video)
- [ ] Tune the genre thresholds on 5 real outfits
