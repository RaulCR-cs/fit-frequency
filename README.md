# Fit Frequency

Snap a photo of a fit and it turns it into a beat, gives a real colour-theory compliment, and makes a release card to post.

- Colours are pulled from the photo with k-means clustering (background removed).
- Strongest colour's hue sets the key; light/dark and vividness set major/minor, tempo and genre (R&B, trap, lo-fi, house).
- The palette plays the hook. Beat is synthesised live with the Web Audio API (no samples, no libraries).
- Runs fully in the browser: photos never leave the device.
- "Save 15s clip" records the card with a live equalizer and the beat as a 1080x1350 video (MP4 in Chrome and Safari, WebM in Firefox). It is recorded in the browser too, so nothing is uploaded.

Run: open `index.html` in a browser. Host free: GitHub Pages (push the folder, Settings > Pages).

## Next steps
- [ ] Try it on 5 of your real fits and tune the genre thresholds
- [ ] Record a screen capture for a LinkedIn/IG post ("what my fit sounds like")
- [x] Add an "export 15s clip" (canvas + audio to video)
