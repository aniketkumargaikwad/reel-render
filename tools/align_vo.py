"""Word timings for a finished voice-over, aligned to the known script. Runs locally (faster-whisper).

    .venv/Scripts/python.exe -I tools/align_vo.py <voice.mp3> <script.txt> <out.json> [--model base.en]

script.txt: one line per shot. The transcript is matched to the script word by word (the script's
spelling wins; whisper only supplies the times), so captions show the exact script text.
out.json: {"duration", "sentences": [{"index", "text", "start", "end", "words": [{"w", "s", "e"}]}]}
(the same shape as coded-short/vo/make_vo.py writes, so the same cue code works).
"""
import argparse
import difflib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel


def norm(w: str) -> str:
    w = w.lower().replace("’", "'")
    w = re.sub(r"[^a-z0-9$%']", "", w)
    return {"2000": "2000", "35000": "35000", "2,000": "2000"}.get(w, w)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("audio"); ap.add_argument("script"); ap.add_argument("out")
    ap.add_argument("--model", default="base.en")
    a = ap.parse_args()

    lines = [l.strip() for l in Path(a.script).read_text(encoding="utf-8").splitlines() if l.strip()]
    sw = []  # (line index, display word)
    for li, line in enumerate(lines):
        for w in line.split():
            sw.append((li, w))

    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    # decode with ffmpeg (16 kHz mono float) instead of PyAV
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", a.audio, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, dtype=np.float32)
    segs, _ = model.transcribe(audio, word_timestamps=True, language="en", beam_size=5,
                               initial_prompt=" ".join(lines))
    tw = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]

    # numbers: whisper may write "35,000" or "thirty-five thousand"; compare on normalised tokens
    A = [norm(w) for _, w in sw]
    B = [norm(w) for w, _, _ in tw]
    sm = difflib.SequenceMatcher(a=A, b=B, autojunk=False)
    times = [None] * len(sw)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = (tw[j1 + k][1], tw[j1 + k][2])
        elif tag == "replace" and j2 > j1:
            # spread the transcript span over the script words it replaces
            t0, t1 = tw[j1][1], tw[j2 - 1][2]
            n = i2 - i1
            for k in range(n):
                times[i1 + k] = (t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n)
    # fill any gaps by interpolation between neighbours
    for i in range(len(times)):
        if times[i] is None:
            prev = next((times[j] for j in range(i - 1, -1, -1) if times[j]), (0.0, 0.0))
            nxt = next((times[j] for j in range(i + 1, len(times)) if times[j]), (prev[1] + 0.3, prev[1] + 0.3))
            times[i] = (prev[1], max(prev[1] + 0.05, min(nxt[0], prev[1] + 0.3)))

    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.audio],
                               capture_output=True, text=True).stdout.strip())
    sentences = []
    for li, line in enumerate(lines):
        ws = [{"w": w, "s": round(times[k][0], 3), "e": round(times[k][1], 3)} for k, (l2, w) in enumerate(sw) if l2 == li]
        sentences.append({"index": li, "text": line, "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws})
    matched = sum(1 for tag, i1, i2, *_ in sm.get_opcodes() if tag == "equal" for _ in range(i2 - i1))
    Path(a.out).write_text(json.dumps({"duration": round(dur, 3), "sentences": sentences}, indent=1), encoding="utf-8")
    print(f"{a.audio}: {dur:.2f}s, {len(sw)} script words, {matched} matched exactly ({100 * matched / len(sw):.0f}%)")
    for s in sentences:
        print(f"  {s['start']:6.2f}-{s['end']:6.2f}  {s['text']}")


if __name__ == "__main__":
    main()
