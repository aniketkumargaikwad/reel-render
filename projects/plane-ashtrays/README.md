# Why plane bathrooms need ashtrays (Blender build)

Style: the reference "Why Drivers Started Filming The Road" (breakdown in `reference/why-drivers/BREAKDOWN.md`):
flat 2D stick characters inside a lit 3D world, ~2 s shots with a moving camera, word-synced captions,
narrator + music bed + effects. Built with Blender 5.3 (EEVEE, raytraced, baked GI), no generated video.

| Piece | File |
|---|---|
| Script (lines = shots) | `script.txt` (hook 93.8 STRONG, voice check 76.9 PASS) |
| Voice | `vo/take2.mp3` (ElevenLabs, "Smooth Julez", eleven_v4), word timings `vo/take2.json` (local faster-whisper, 98% matched) |
| Sets (lavatory, cabin, meeting room, airliner) | `blender/build_sets.py` -> `blender/sets.blend`, GI baked by `blender/bake.py` |
| 32 shots, camera, props, character tracks | `blender/shots.py` -> `blender/film.blend`, `sprites/tracks.json`, `shots.json` |
| Characters and 2D effects | `sprites/draw.js`, rendered by `sprites/render.mjs` -> `sprites/out/` |
| Sound (56 synthesized effects + pizzicato score, -14 LUFS) | `make-audio.mjs` -> `audio/mix.wav` |
| Captions + labels | `tools/make_captions.py vo/take2.json captions.ass --labels labels.json --size 118 --words 2 --chars 12 --y 1180` |
| Final export | `assemble.mjs` -> `out/plane-ashtrays.mp4` |

## Rebuild (from the project root)
```
B=.tools/blender-5.3.1-windows-x64/blender.exe; cd projects/plane-ashtrays/blender
$B -b --factory-startup -P build_sets.py && $B -b sets.blend -P bake.py
$B -b sets.blend -P shots.py -- tracks && node ../sprites/render.mjs && $B -b sets.blend -P shots.py -- build
$B -b film.blend -P render_film.py -- stills 40 12 <frames...>      # check loop -> ../check/
$B -b film.blend -P render_film.py -- anim 1 1967 100 20            # full render -> ../frames/ (resumes)
node ../make-audio.mjs && node ../assemble.mjs
```
Full render is ~20-35 s per frame on this laptop (MX250, Vulkan). Volumes overlapping the vanity are
culled in this Blender build, so fire/smoke/spray are 2D effect cards (sprites) with a real fire light.

Facts used: 14 CFR 25.853(g) requires an ashtray at each lavatory door "regardless of whether smoking is
allowed"; smoking banned on US flights since 2000; the "$2,000" is the classic lavatory placard text for
tampering with the smoke detector; lavatory bin fires have caused airliner fires before.

## Quick preview (first ~10 s)

```bash
bash render-preview.sh                 # frames 1-305 at 67% size, 16 samples -> frames_preview/ (resumable)
node assemble.mjs --frames frames_preview --out plane-ashtrays-preview.mp4
```

If Blender crashes at start with `EXCEPTION_ACCESS_VIOLATION` in `GPU_fence_signal`, or `nvidia-smi` says
"GPU is lost", the NVIDIA driver has dropped the GPU: restart Windows, then rerun (finished frames are kept).

## Version 2: painted cast, dressed sets, Cycles (December 2026)

Order: `build_sets.py` -> `dress.py` (ink lines, props, clouds, sky) -> `shots.py -- tracks` -> `sprites/render.mjs` -> `shots.py -- build` (runs `moods.py`: light per shot) -> render.

- Characters: `sprites/paint.js` (shading, fabrics, rim light), `cast.js` (one wardrobe per role), `draw.js` (pose, face, props, fire, smoke). Check sheet: `node sprites/sheet.mjs cast|hank|fx`.
- Local frames: `blender -b film.blend -P render_film.py -- list 95,215 50 12 check/x`
- Cloud frames: `gh workflow run render.yml -f frames=1-305 -f shards=10 -f pct=67 -f samples=24`, then `gh run download`.
- `render_film.py` restarts the Cycles session whenever the visible characters change; without that, the first frame after a cut shows a magenta card.
