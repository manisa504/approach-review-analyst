# Brief for the brag skill: Approach Review Analyst

Use the installed brag skill with this brief. If the skill is not installed, follow this brief directly with Playwright and ffmpeg.

1. Length: 55 to 62 seconds, 1920 by 1080, 30 frames per second, MP4 with H.264 and AAC.
2. Narration: run "python video/narrate.py". It reads video/script.json, fills numbers from reports/facts.json, and writes one MP3 for each scene, captions.srt and timing.json.
3. Pictures: record the live Vercel demo with Playwright. Use the diagram exports for the system scene.
4. Match each scene to its length in timing.json.
5. Burn in captions, and also save captions.srt.
6. Set loudness to minus 16 LUFS with ffmpeg.
7. Use no company logos, stock footage or invented numbers.
8. Use a voice that Manisha has the right to use. Do not clone any voice.
9. View frames at 5, 20, 35, 50 and 58 seconds and fix unreadable text.
10. Save video/out/approach.mp4 and a poster image, then copy both to site.
