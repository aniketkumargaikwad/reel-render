"""Word-synced captions (ASS) from an aligned voice-over json, 1-3 words at a time with a pop-in.

    .venv/Scripts/python.exe -I tools/make_captions.py <vo.json> <out.ass> [--labels labels.json] [--y 1190]

vo.json: {"sentences": [{"words": [{"w", "s", "e"}]}]} (align_vo.py / make_vo.py output).
labels.json: [{"text", "start", "end", "y"}] extra on-screen labels (boxed, top of the safe zone).
Safe zone on 1080x1920: x 65-960, y 269-1248; captions are centred on x 512.
"""
import argparse
import json
import re
from pathlib import Path


def ts(t: float) -> str:
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def groups(words, max_words=3, max_chars=16):
    out, cur = [], []
    for w in words:
        if cur and len(" ".join(x["w"] for x in cur + [w])) > max_chars + 1:
            out.append(cur); cur = []
        cur.append(w)
        text = " ".join(x["w"] for x in cur)
        if len(cur) >= max_words or len(text) >= max_chars or re.search(r"[.,?!;:]$", w["w"]):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("vo"); ap.add_argument("out")
    ap.add_argument("--labels")
    ap.add_argument("--y", type=int, default=1190)
    ap.add_argument("--size", type=int, default=88)
    ap.add_argument("--words", type=int, default=3)
    ap.add_argument("--chars", type=int, default=16)
    a = ap.parse_args()
    vo = json.loads(Path(a.vo).read_text(encoding="utf-8"))
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Poppins,{a.size},&H00FFFFFF,&H00FFFFFF,&H00221D1D,&H64000000,-1,0,0,0,100,100,0,0,1,{round(a.size * 0.085)},4,5,65,120,0,1
Style: Label,Poppins,84,&H00FFFFFF,&H00FFFFFF,&H28221D1D,&H00000000,-1,0,0,0,100,100,2,0,3,18,0,5,65,120,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    sents = vo["sentences"]
    for si, s in enumerate(sents):
        gs = groups(s["words"], a.words, a.chars)
        nxt_sent = sents[si + 1]["words"][0]["s"] if si + 1 < len(sents) else None
        for gi, g in enumerate(gs):
            start = g[0]["s"]
            if gi + 1 < len(gs):
                end = gs[gi + 1][0]["s"]
            else:
                end = g[-1]["e"] + 0.35
                if nxt_sent is not None:
                    end = min(end, nxt_sent)
            text = " ".join(w["w"] for w in g).replace("{", "(").replace("}", ")")
            fit = min(1.0, 13.2 * 118 / (max(len(text), 1) * a.size))      # very long words shrink to the safe width
            pop = (r"{\fs%d}" % round(a.size * fit) if fit < 1 else "") + r"{\pos(512,%d)\fscx112\fscy112\t(0,90,\fscx100\fscy100)}" % a.y
            lines.append(f"Dialogue: 1,{ts(start)},{ts(end)},Cap,,0,0,0,,{pop}{text}")
    if a.labels:
        for lb in json.loads(Path(a.labels).read_text(encoding="utf-8")):
            y = lb.get("y", 360)
            tag = r"{\pos(512,%d)\fad(120,150)\fscx80\fscy80\t(0,120,\fscx100\fscy100)}" % y
            lines.append(f"Dialogue: 2,{ts(lb['start'])},{ts(lb['end'])},Label,,0,0,0,,{tag}{lb['text']}")
    Path(a.out).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} events -> {a.out}")


if __name__ == "__main__":
    main()
