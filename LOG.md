# Shorts log

Channels (Windsor.ai youtube accounts):
- RU «Факты за минуту» (@fakty_za_minutuu) — Windsor account 157861 (green octopus branding)
- EN «Facts in One» (@facts_in_one1) — Windsor account 157848 (orange octopus branding)

Video files are served to Windsor from:
https://raw.githubusercontent.com/factsinone2026-afk/shorts_videos/main/videos/<file>.mp4

Format: 1080x1920, 30 fps, 18–25 s, PIL frames + ffmpeg, self-generated ambient music, **neural voice-over** (since 2026-12-06).
Scripts: scripts/venus_v2.py (best current reference: template_venus.py visuals + voice synced per scene), scripts/octopus_voice.py (cartoon mascot + captions).

## Voice-over (TTS) setup — user chose these voices
- RU: Piper `ru_RU-ruslan-medium` (sid 0). EN: Kokoro `kokoro-en-v0_19`, sid 6 (am_michael). speed 1.05–1.08.
- `pip install --break-system-packages "sherpa-onnx<2" soundfile scipy` (2.x has no espeak frontend — must be 1.x)
- Models from GitHub releases (huggingface is blocked), extract into $TTS_MODELS (default /home/claude/tts):
  https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-ru_RU-ruslan-medium.tar.bz2
  https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-en-v0_19.tar.bz2
- Write numbers as words in the voice text (TTS reads digits poorly). Normalise loudness; duck music under voice.

## Videos
| # | Date | Topic | RU file | EN file | RU video id | EN video id |
|---|------|-------|---------|---------|-------------|-------------|
| 1 | 2026-12-05 | Venus v1 (no voice) | videos/Venus_RU.mp4 — uploaded by user, later apparently removed | videos/Venus_EN.mp4 — superseded, do NOT upload | ? | — |
| 2 | 2026-12-05 | Octopus: 3 hearts, blue blood (voiced, mascot) | videos/Octopus_RU.mp4 — uploaded by user manually | videos/Octopus_EN.mp4 — uploaded by user manually | r0rHpBDXZ-g | mmNjfTq9fC4 |
| 3 | 2026-12-06 | Venus v2 (voiced; precise wording) | videos/Venus_RU_v2.mp4 — given to user to upload MANUALLY, do NOT upload | videos/Venus_EN_v2.mp4 — given to user to upload MANUALLY, do NOT upload | v9EGqoUUtkc (the RU Venus on the channel, published 2026-12-05 19:39 UTC) | ZK6RkNGLsCU |
| 4 | 2026-12-06 | Remake of EN #2 and #3: branded outro + seamless loop (bridge «And remember,» lands on the first frame) | — | videos/Octopus_EN_v3.mp4, videos/Venus_EN_v3.mp4 — given to user to upload MANUALLY (replacing the old EN uploads), do NOT upload | — | ? |
| 5 | 2026-12-06 | Mars blue sunset — 3D ray-marched (scripts/mars_sunset3d.py + mars3d.py) | videos/MarsSunset3D_RU.mp4 — uploaded by Claude via Windsor, public | videos/MarsSunset3D_EN.mp4 — uploaded by Claude via Windsor, public | mfb0FnhwzLg | _LB_TOgVneU |
| 6 | 2026-12-06 | Jupiter: biggest planet spins fastest (day 9 h 56 min, equator 45 000 km/h = 27× Earth, squashed −9 300 km); 3D ray-traced Jupiter (scripts/jupiter_spin.py + jupiter3d.py), left-aligned headline layout, lofi music seed 33 | videos/JupiterSpin_RU.mp4 — AWAITING APPROVAL | videos/JupiterSpin_EN.mp4 — AWAITING APPROVAL | — | — |
| 7 | 2026-12-07 | Russia vs Pluto — myth-buster, 3D globe (scripts/pluto_russia.py; Instagram 1 453 views first) | videos/PlutoRussia3D_RU.mp4 — uploaded by Claude via Windsor, public | videos/PlutoRussia3D_EN.mp4 — uploaded by Claude via Windsor, public | K_huahLiV0g | AOqBzDqOj38 |
| 8 | 2026-12-07 | Moon far side is not dark — myth-buster (tidally locked; Sun lights both sides; at new moon the far side is fully lit; far side has almost no maria). Procedural 3D Moon/Earth (scripts/moon_myth.py + moon_globe.py), lower-third left-aligned captions, orbit diagram, lofi music seed 58. Sources: NASA StarChild, BBC Sky at Night | videos/MoonFarSide_RU.mp4 — AWAITING APPROVAL | videos/MoonFarSide_EN.mp4 — AWAITING APPROVAL | — | — |
| 9 | 2026-12-08 | Uranus pole: the Sun doesn't set for 42 years (tilt 97.77°, year ~84 Earth years → pole: ~42 y day, ~42 y night; at most one sunrise in a lifetime). Procedural 3D Uranus with rings (scripts/uranus_pole.py + uranus3d.py), centred TOP-third captions, cyan/navy palette, space music seed 71. Sources: NASA Science «Uranus: Facts», timeanddate «Uranus: The Sideways Planet» | videos/UranusPole_RU.mp4 — AWAITING APPROVAL | videos/UranusPole_EN.mp4 — AWAITING APPROVAL | — | — |
| 10 | 2026-12-09 | «Ты используешь 10 % мозга? Миф» — 3D brain (scripts/brain_myth.py + brain3d.py), RU only, A/B test: A = Ruslan voice + music, B = no voice, subtitles + SFX (made in another session) | videos/Brain10_A.mp4, videos/Brain10_B.mp4 — AWAITING APPROVAL (user uploads himself) | — | — | — |
| 11 | 2026-12-09 | «Летом жарко, потому что Земля ближе к Солнцу? Миф» — perihelion in early January (~147 mln km) vs aphelion in early July (~152 mln km); seasons come from the 23.4° tilt; January = summer in Australia. Procedural 3D Earth (scripts/seasons_myth.py + moon_globe.py), LEFT-aligned captions with amber accent bar, warm amber palette, lofi music seed 92, loop bridge «А теперь вопрос:» / «Now, a question:». Sources: NASA Space Place «What Causes the Seasons?», USNO «The Seasons and the Earth's Orbit», timeanddate perihelion table | videos/SeasonsMyth_RU.mp4 — AWAITING APPROVAL | videos/SeasonsMyth_EN.mp4 — AWAITING APPROVAL | — | — |
| 12 | 2026-12-09 | Brain 10 % myth v2 with on-screen proofs (scripts/brain_myth2.py + brain3d.py) | videos/Brain10v2_RU.mp4 — RU brain Short uploaded by the user 2026-12-09 16:15 UTC («Ты используешь всего 10 % мозга?! Учёные проверили 🧠», which version is not confirmed) | videos/Brain10v2_EN.mp4 — not on the EN channel | mOU_p9KdA-E | — |
| 13 | 2026-12-10 | «В космосе нет гравитации? Миф» — at the station's altitude gravity is ~90 % of Earth's; astronauts float because they are in free fall; the station moves ~28 000 km/h (17 500 mph) sideways and keeps missing Earth. New procedural 3D station (scripts/iss3d.py) + 3D Earth (moon_globe.py), scripts/gravity_myth.py; CENTRED captions in a dark box in the lower-middle, blue/white + magenta palette, gravity bars, speed counter, orbit diagram; space music seed 117; loop bridge «Итак, вопрос:» / «So, a question:». Sources: NASA «What Is Microgravity? (Grades 5-8)», JAXA «The ever-flying ball» | videos/GravityMyth_RU.mp4 — AWAITING APPROVAL | videos/GravityMyth_EN.mp4 — AWAITING APPROVAL | — | — |

Also on the channels (not made in these runs): long video «10 фактов о космосе…» RU xV08twFNb_8, EN «10 Space Facts…» Jm3CqTeQeIg (published 2026-12-06 ~02:00 UTC).

Black hole «vacuum cleaner» myth (scripts/bh_myth.py, made 2026-12-07 in another session) — uploaded by the user 2026-12-08 18:22 UTC: RU JnlPLvA5Cy4, EN Fdp66Fs3fbc.

Upload policy (user, 2026-12-07): the user uploads to YouTube/Instagram himself (YouTube auto-picked a bad cover on a Windsor upload). Upload via Windsor only when he explicitly asks.

Windsor notes: trial = only last 30 days of history; YouTube Analytics fields (views/engaged_views/avg %) come back EMPTY for the first ~2–3 days after upload. Use the Data API fields (video_title, videourl, published_at, video_view_count, video_like_count, video_comment_count) for fresh videos; comments via comment_* fields.

## Branding (user-approved 2026-12-06)
- Every video ends with the branded outro: scripts/outro.py outro_frame(t, lang) as the last scene (~2.4 s) under the voice line «Подпишись…» / «Follow…». No branded intro (hurts retention).
- Logo: stopwatch with ФАКТ/FACT; RU accent teal (46,196,182), EN accent orange (255,140,50); scripts/branding_v2.py.

- Loop (user-approved 2026-12-06): after the outro add a ~1 s bridge scene whose voice is «And remember,» / «И запомни:» and whose last frame equals the video's first frame; first line of the video must complete that sentence. No fade-in on the first scene, no fade-out on the last, no music fade. Reference: scripts/venus_v3.py, scripts/octopus_v3.py.

## Lessons learned (update after each analysis)
- 2026-12-06 (user feedback): flat 2D vector scenes look cheap — use 3D (scripts/mars3d.py ray-marcher: terrain, shadows, haze, sky, ACES, bloom, god rays, grain), moving camera; final encode crf 21 maxrate 14M (~35 MB/27 s).
- 2026-12-06: the long videos and Shorts scripts must be simple (1–2 numbers per fact, comparisons, short phrases).
- 2026-12-06 (self-review, before any stats): the octopus "3 hearts" fact is heavily overused in Shorts — prefer less-known facts; check that a fact is not already everywhere.
- 2026-12-06: voice-over is mandatory; voice starts in the first 0.2 s with a question/contrast hook; on-screen text must match what the voice says.
- 2026-12-06: be precise — e.g. Venus: its *rotation* (243 d) is longer than its year (225 d); sunrise-to-sunrise is ~117 d, so never claim "solar day longer than year".
- 2026-12-06: one static picture for 18 s is too little — change the visual every 2–4 s (scenes/counters/bars), like venus_v2.
- 2026-12-06: YouTube "inauthentic content" policy demonetises mass-produced template videos — vary layout, palette, scene types and mascot use between videos; don't ship the same template every day.
- Keep all text above the bottom ~420 px and away from the right edge.
- 2026-12-06 (user feedback, twice): music was not noticeable. Use scripts/music.py make_track() — a real rhythmic track (drums, bass, pad, keys; 'lofi' or 'space' style, change seed per video), mixed at ~0.38 under the voice, ducked 40%. User wants music that is catchy but mature/adult, not childish.
- 2026-12-06 (user feedback): user dislikes the Russian Piper voice (sounds robotic). Natural RU voices (Silero, models on huggingface) are blocked by the network allowlist; if models.silero.ai or huggingface.co become reachable, switch RU voice to Silero (e.g. v4_ru speaker 'aidar' or 'eugene') and tell the user.
- 2026-12-06 (first numbers, ~1 h after upload, from user's screenshots): RU Octopus 390 views/2 likes, RU Venus 229/2, EN Octopus 342/1, EN Venus 69/2. Too early to judge; like rate ~0.5% is low.
- 2026-12-06: channel grid thumbnail is an automatic mid-video frame — Venus showed a half-counted counter ("169 дней", "166 days"), which looks like a wrong fact. Counters must finish within ~0.8 s, and every frame must be a valid stand-alone image; tell the user to pick the hook frame as cover when uploading.
- 2026-12-06: octopus captions at y≈1560 were covered by YouTube's title/description overlay. Captions must end above y≈1450 (bottom ~470 px is UI).
- 2026-12-06 (YouTube Studio, first ~1.5 h): "viewed vs swiped away" — RU channel 41% stayed (1.1k views), EN channel 18% stayed (818 views; EN Octopus 570). Benchmark for a healthy Short is ~60%+. The first frame/second is losing people, EN much worse. Next videos: open on movement + a striking visual + spoken question in the first 0.5 s (no static title card), avoid well-known facts; for EN pick facts that are surprising to an international audience. Track this metric for every video (ask the user for Studio screenshots if Windsor can't return it).
- 2026-12-06: the first frame must look good on its own (octopus blinked at t=0 → closed eyes on frame 1); check frame 0 and the last frame before shipping.
- 2026-12-06 (lifetime counts, Data API): RU Venus 1483 views/20 likes (1.35%), RU Octopus 1274/6 (0.47%), RU Mars 599/13 in ~8 h (2.2%); EN Venus 1276/17 (1.3%), EN Octopus 1249/6 (0.48%), EN Mars 78/2 (stalled). Space facts get ~3x the like rate of the overused octopus fact → keep surprising, less-known facts; space works. EN Mars stalled at <100 views while RU Mars took off — EN hook/first second still weak; EN needs its own strong opener, not a translation.
- 2026-12-06: no viewer comments yet, only our own pinned questions. Viewers voted nothing yet, but our pinned questions offered "Mars, Jupiter or Saturn" — follow up on it (Jupiter next) to reward commenters later.
- 2026-12-06 (rendering bug): a starfield shifted with cv2 BORDER_WRAP by the camera yaw left a hard vertical seam in the sky (yaw≈π when looking down −z). Render the sky oversized and crop instead; boost a still ×4 to check dark areas for seams.
- 2026-12-07 (Windsor, lifetime counts ~3.5 h after the Pluto upload): RU Pluto myth 817 views / 13 likes (1.6%) — fastest RU start so far (Mars had 599 after 8 h). EN Pluto: 1 view. EN Mars stuck at 226, EN Venus 1 400. The EN channel has stopped getting the initial test wave at all since Mars, while the same videos take off on RU → the EN problem is distribution, not only content. Next: EN needs its own hook/title written for an international audience (not a translation), and ask the user for EN Studio "traffic source"/"viewed vs swiped" screenshots.
- 2026-12-07: Windsor still returns NO YouTube Analytics rows (views/engaged_views/avg %/subscribers_gained) for any video, even 2 days old — only Data API counters work. Retention must come from the user's Studio screenshots.
- 2026-12-07: first non-own comment («А?» on RU Pluto) is from "@youtube_Notificatiohs" — an account impersonating YouTube (typical scam that later posts links). Never reply to such accounts; suggest the user hides/removes them.
- 2026-12-08 (Windsor Analytics, first rows — only for the 12-05 videos): RU Venus avg 87% / 23.9 s watched, RU Octopus 33% / 14.6 s → the precise, less-known space fact held viewers 2.6× longer than the overused octopus. EN Venus 142% and EN Octopus 153% avg (people loop them), but engaged/views only 42% and 17%. Space myths/facts on RU reliably reach ~1.3k views per Short (Mars 1 299 views / 27 likes = 2.1%, Pluto 1 353 / 13); EN Mars 224, EN Pluto 2 views → EN distribution is still dead.
- 2026-12-08: backlog problem — Jupiter (12-06), Moon far side (12-07) and Black hole (12-07) are made but still unpublished. Making a new video every day while 3 wait is wasted effort; in each approval message list the waiting ones first and ask the user to publish or drop them.
- 2026-12-09 (Windsor, lifetime): every RU Short stops at the same ~1.3–1.7k test wave — Venus 1 733, Black hole 1 454, Pluto 1 415, Mars 1 298, Octopus 1 266. None broke out in 4 days. Topic choice is no longer the bottleneck; the first 1–2 s (swipe-away) is. Each new Short must be judged by Studio «viewed vs swiped», not by views.
- 2026-12-09 (Windsor Analytics, first rows for Mars 12-06): RU Mars avg 57 % / 17.7 s, engaged views 47 % (same 47 % as Venus with avg 88 %). EN Mars avg 72 % but only 228 views. Zero shares and zero viewer comments on every Short so far (only our own pinned comments) → the pinned «1 — да, 2 — нет» poll gets no response; try a sharper, opinion-type question instead.
- 2026-12-09: likes/views — Mars 2.1 %, Venus 1.3 %, Black hole 1.3 %, Pluto 1.0 %, Octopus 0.5 %. The «myth» format won on Instagram (Pluto) but not in YouTube likes; visually striking, beautiful facts (Mars blue sunset) get the most likes. Keep a big beautiful object on screen, not just text.
- 2026-12-10 (Windsor, lifetime): RU Brain 10 % (published 12-09 16:15) 1 247 views / 7 likes (0.56 %) in ~1 day — same ~1.3k test wave, but the like rate is the lowest after the octopus. Space facts get 1.0–2.1 % likes, human-body myths ~0.5 % → for RU keep space as the main topic; body/animal myths only if the hook is unusually strong.
- 2026-12-10: engaged_views/views is the best retention proxy Windsor gives (Studio "stayed to watch" is not available): RU Pluto 60 % (best, «Ты слышал…?» personal question, 2 s), Venus 47 %, Mars 47 %, Octopus 44 %. Keep the personal 2-second question hook.
- 2026-12-10: first real viewer comment on a Short — «Вообще-то два» on the brain myth (answering our «1 — да, 2 — нет» poll). The numbered poll does get answers when the hook is personal («Ты…?»); keep it for myths, and reply to every real comment (with the user's approval) to push the next viewer to comment.
