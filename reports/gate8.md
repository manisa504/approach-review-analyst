# Gate 8 report: one minute video

Date: 2026-12-25. **Status: closed.** The film is on the story page at https://manisa504.github.io/approach-review-analyst/. Manisha approved it before publication.

This is a research demo and not an operational aviation tool.

## Result

| Check | Target | Result |
|---|---|---|
| Length | 55 to 62 seconds | 57 seconds |
| Picture | 1920 by 1080, 30 frames per second | Met |
| Loudness | -16 LUFS | -16.4 LUFS |
| Results in the video | From reports/facts.json | Met, and tests/test_gate8.py checks it |
| Frames viewed | 5 | 8 before the render and 5 after it |

The video shows the limit of the main result next to it: zero in 55 still allows about 6 percent, and a single prompt had 2 of 56.

## The full film
Manisha made a 60 second explainer in Blender about flaps late, speed high and path high, and asked for one film of about two minutes.

1. The film runs 116.8 seconds. The explainer comes first and the project video follows. Its loudness is -16.0 LUFS.
2. The explainer had no sound. The same ElevenLabs voice now reads its captions word for word. One music track runs under the whole film.
3. The last frame of the explainer is held for 1.3 seconds, so that the voice can finish.
4. The first line of the project video was replaced, because the explainer had just said the same thing.
5. The explainer says "about 100,000 approaches" and "about 1 in 10 is labeled unusual". The file has 99,837 approaches, and 10.2 percent have an unusual label.

## How it was made
1. The brag skill was not installed. The video follows video/BRAG_BRIEF.md directly, as the brief allows.
2. ElevenLabs made the voice with Matilda, one of its standard voices. No voice was cloned. ElevenLabs also made the music.
3. Higgsfield made the two aircraft shots with Kling 2.5 Turbo Pro. They are labeled as AI generated in the video. The listed price is about 1.05 US dollars for both.
4. The middle scenes use screenshots of the live demo and its synthetic data, and they are labeled.

## Limits
1. The scene with many small charts is an illustration and not a real dashboard. The three crew reports are drawn as empty cards.
2. The aircraft in the generated shots is not a specific regional jet.
3. A mark that looks like a logo appears late in the closing shot. The video uses only the four seconds before it, at a lower speed.
4. The public demo has no edit button. The narration mentions editing, and a note in that scene says that the project's own review page has it.
5. The captions come from the timing data of the voice. Claude checked frames and sound levels, and it cannot listen to the film. Manisha watched and approved it.
6. The published file is 18 MB, so it loads only when a visitor presses play.
