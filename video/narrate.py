"""Make the narration, captions and scene timing with ElevenLabs.

Needs ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in the environment.
Run: python video/narrate.py          (add --check to test the script without calling the API)
"""
import base64
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "video" / "out"
URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128"


def fill(text, facts):
    """Replace {{name}} with a measured value. Stop if the value or its source is missing."""

    def value(match):
        fact = facts.get(match[1])
        if not fact or fact.get("value") is None or not fact.get("source"):
            raise SystemExit(f"Missing measured value or source in reports/facts.json: {match[1]}")
        if not (ROOT / fact["source"]).exists():
            raise SystemExit(f"Source file not found: {fact['source']}")
        return str(fact["value"])

    return re.sub(r"\{\{(\w+)\}\}", value, text)


def speak(text, voice, key):
    body = json.dumps({"text": text, "model_id": os.getenv("ELEVENLABS_MODEL", "eleven_multilingual_v2")})
    request = urllib.request.Request(
        URL.format(voice=voice), body.encode(), {"xi-api-key": key, "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)


def stamp(seconds):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def lines(alignment, offset, longest=60):
    """Turn character timing into captions. A long sentence is split into parts of similar length."""
    chars = "".join(alignment["characters"])
    starts = alignment["character_start_times_seconds"]
    ends = alignment["character_end_times_seconds"]
    result = []
    for sentence in re.finditer(r"\S.*?(?:[.?!](?=\s|$)|$)", chars):
        words = list(re.finditer(r"\S+", sentence[0]))
        parts = -(-len(sentence[0]) // longest)
        groups = [[] for _ in range(parts)]
        for word in words:
            groups[min(parts - 1, word.start() * parts // len(sentence[0]))].append(word)
        for group in filter(None, groups):
            first, last = sentence.start() + group[0].start(), sentence.start() + group[-1].end() - 1
            result.append((offset + starts[first], offset + ends[last], chars[first:last + 1]))
    return result


def main():
    scenes = json.loads((ROOT / "video" / "script.json").read_text())
    facts = json.loads((ROOT / "reports" / "facts.json").read_text())
    texts = [fill(scene["text"], facts) for scene in scenes]
    if "--check" in sys.argv:
        print(f"{len(texts)} scenes, {sum(len(t.split()) for t in texts)} words")
        return
    key, voice = os.getenv("ELEVENLABS_API_KEY"), os.getenv("ELEVENLABS_VOICE_ID")
    if not key or not voice:
        raise SystemExit("Set ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID first.")
    OUT.mkdir(parents=True, exist_ok=True)
    offset, captions, timing = 0.0, [], []
    for number, text in enumerate(texts, 1):
        result = speak(text, voice, key)
        name = f"scene{number}.mp3"
        (OUT / name).write_bytes(base64.b64decode(result["audio_base64"]))
        spoken = result["alignment"]["character_end_times_seconds"][-1] + 0.35
        length = max(spoken, scenes[number - 1]["seconds"])
        captions += lines(result["alignment"], offset)
        timing.append({"scene": number, "file": name, "start": round(offset, 2), "seconds": round(length, 2)})
        offset += length
    srt = "\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n" for i, (a, b, t) in enumerate(captions, 1))
    (OUT / "captions.srt").write_text(srt)
    (OUT / "timing.json").write_text(json.dumps(timing, indent=2))
    print(f"Narration runs {offset:.1f} seconds. The target is 55 to 62.")


if __name__ == "__main__":
    main()
