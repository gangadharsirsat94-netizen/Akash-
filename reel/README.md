# Cashless health insurance reel (Hindi, 9:16)

- `reel.mp4` is the final video: 1080x1920, 30 fps, 110.7 s, with the voiceover mixed in.
- `script.txt` holds the narration, one phrase per line.
- `align.py voiceover.mp3` lines up each phrase and word with the audio using the pauses in it, and writes `timing.json`.
- `reel.html` contains the scenes and captions. Each element is timed to a word: `data-at="<phrase>:<word>"`.
- `node render.js` renders `reel.mp4`. To save preview frames instead, run `node render.js preview 10,40,90 outdir`.
