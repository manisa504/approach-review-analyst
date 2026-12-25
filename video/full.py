"""Join the Blender explainer and the project video into one film with one narrator and one music track.

Needs ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID, video/out/explainer.mp4, and the files that video/narrate.py makes.
Run: python video/full.py voice   (narration, captions and music), then node video/build.mjs part2, then python video/full.py join
"""
import base64
import json
import os
import re
import subprocess
import sys
import urllib.request

from narrate import OUT, ROOT, lines, speak, stamp

HOLD = 61.3  # The last frame of the explainer stays until this second, so that the narrator can finish.
BRIDGE = "That is the job of a flight safety analyst: thousands of landings, and only a few hours."
MUSIC = ("Quiet, steady, thoughtful instrumental bed for a documentary narration. Soft felt piano, warm low synth pad, "
         "light pulse. Slightly more hopeful in the second half. No vocals, no drums, no sudden changes.")


def srt(captions):
    return "\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n" for i, (a, b, t) in enumerate(captions, 1))


def voice():
    key, name = os.environ["ELEVENLABS_API_KEY"], os.environ["ELEVENLABS_VOICE_ID"]
    parts = json.loads((ROOT / "video" / "explainer.json").read_text())
    captions, starts = [], []
    for n, p in enumerate(parts, 1):
        result = speak(p["text"], name, key)
        (OUT / f"explain{n}.mp3").write_bytes(base64.b64decode(result["audio_base64"]))
        times = result["alignment"]
        end = p["at"] + times["character_end_times_seconds"][-1]
        if end > p["until"]:
            print(f"Part {n} ends at {end:.2f}, after its caption leaves at {p['until']}")
        captions += lines(times, p["at"])
        starts.append(p["at"])
    result = speak(BRIDGE, name, key)
    (OUT / "bridge.mp3").write_bytes(base64.b64decode(result["audio_base64"]))
    blocks = [b.split("\n") for b in re.split(r"\n\n+", (OUT / "captions.srt").read_text().strip())]
    sec = lambda s: sum(float(x) * f for x, f in zip(re.split(r"[:,]", s), (3600, 60, 1, 0.001)))
    later = [(*map(sec, b[1].split(" --> ")), b[2]) for b in blocks]
    first = json.loads((OUT / "timing.json").read_text())[1]["start"]
    second = lines(result["alignment"], 0.3) + [c for c in later if c[0] >= first]
    (OUT / "part2.srt").write_text(srt(second))
    (OUT / "full.srt").write_text(srt(captions + [(a + HOLD, b + HOLD, t) for a, b, t in second]))
    (OUT / "full.json").write_text(json.dumps(starts))
    body = json.dumps({"prompt": MUSIC, "music_length_ms": 119000, "force_instrumental": True}).encode()
    request = urllib.request.Request("https://api.elevenlabs.io/v1/music", body, {"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=300) as response:
        (OUT / "music_full.mp3").write_bytes(response.read())


def ff(*a):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *map(str, a)], check=True, capture_output=True, text=True).stderr


def join():
    timing = json.loads((OUT / "timing.json").read_text())
    length = HOLD + timing[-1]["start"] + timing[-1]["seconds"] - 1.5  # The music ends before the last seconds.
    voices = [(OUT / f"explain{n}.mp3", at) for n, at in enumerate(json.loads((OUT / "full.json").read_text()), 1)]
    voices += [(OUT / "bridge.mp3", HOLD + 0.3)] + [(OUT / t["file"], HOLD + t["start"]) for t in timing[1:]]
    inputs = [x for f, _ in voices for x in ("-i", f)]
    n = len(voices)
    graph = [f"[0:v]fps=30,tpad=stop_mode=clone:stop_duration=5,trim=duration={HOLD},setpts=PTS-STARTPTS,fade=t=in:d=0.5,fade=t=out:st={HOLD - 0.5}:d=0.5:color=0x10141a,format=yuv420p,setsar=1[a]",
             "[1:v]fps=30,format=yuv420p,setsar=1[b]", "[a][b]concat=n=2:v=1[v]"]
    graph += [f"[{i + 2}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={round(at * 1000)}:all=1[s{i}]" for i, (_, at) in enumerate(voices)]
    graph += ["".join(f"[s{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0[t]",
              f"[{n + 2}:a]aresample=48000,volume=0.16,afade=t=in:d=1.5,afade=t=out:st={length - 1.2}:d=1.2[m]",
              "[t][m]amix=inputs=2:duration=longest:normalize=0[o]"]
    ff("-i", OUT / "explainer.mp4", "-i", OUT / "part2.mp4", *inputs, "-i", OUT / "music_full.mp3", "-filter_complex", ";".join(graph),
       "-map", "[v]", "-map", "[o]", "-t", length, "-c:v", "libx264", "-crf", "20", "-c:a", "pcm_s16le", OUT / "full.mov")
    gain = 0.0
    for _ in range(3):  # The limiter lowers the loudness a little, so measure and correct more than once.
        ff("-i", OUT / "full.mov", "-c:v", "copy", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:level=false", "-c:a", "aac", "-b:a", "160k",
           "-movflags", "+faststart", OUT / "full.mp4")
        loud = float(re.findall(r"I:\s+(-[\d.]+) LUFS", ff("-i", OUT / "full.mp4", "-af", "ebur128", "-f", "null", "-"))[-1])
        gain += -16 - loud
    print(f"{length:.1f} seconds, {loud} LUFS")


if __name__ == "__main__":
    {"voice": voice, "join": join}[sys.argv[1]]()
