# Triangle Shirtwaist — episode status (cartoon-3d-short)

Repo: Skullface5/triangle-short (public). Comp: `TriangleShort`. 1080x1920 @30fps.

## Done
- Topic #5: Triangle Shirtwaist Factory fire (25 March 1911).
- SCRIPT.md: facts + sources + 250-word English VO (~3.7 w/s target).
- VO: user's ElevenLabs take, "Mark - Natural Conversations" pvc s50/sim75/v4.
  `voice/voice.mp3` (96.287 s) + `voice/voice.wav` (48k mono, 96.287 s).
  Transcript verified word-for-word against the script (Gemini STT).
- Timings: `voice/sentence_times.json` (24 line bounds) + `voice/words.json` (250 words),
  via Gemini line bounds (`align_en.py`). Last word ends 96.09 s.
- TOTAL = 2888 frames (96.267 s); mux guard diff = 0.02 s.
- Project seeded from the PROVEN angers-short (correct deps + 20-way CI render).
  Comp dir renamed `src/videos/triangle/`, Root.tsx -> TriangleShort, TOTAL set.
- CI `render.yml` rewired to the REAL VO: audio job now converts mp3->wav (no piper) then mix.py.
  Artifact `triangle-short-final`.

## Remaining (the long part)
1. `world.ts` / `build.ts`: NEW set — factory interior (sewing floor, long tables, machines,
   bolts of fabric, hanging lamps, tall windows) + exterior (Asch building facade, windows,
   fire escape, street, fire brigade). Reuse ink/lensblur/grade/paint/toon stack.
2. `cast.ts`: shirtwaist girls (crowd), a cutter, the two owners, an elevator operator.
3. `story.ts`: rewrite SHOTS/CAMS/KICKS/DOF/FOREGROUND for the 24 lines over 96.3 s.
4. `audio/timeline.py` + `mix.py`: fire/scream/glass/fire-brigade cue table + score, DUR 96.267.
5. CI stills -> look checks vs references -> 20-way render -> assemble -> compress/deliver.

## Notes
- Local rendering is off-limits (HD2000 iGPU; box loses power under load) — all renders on CI.
- No captions. English. One steady male narrator.