---
name: aaa-hillclimb
description: >
  Progressive self-improvement for an existing game: grade it like a first-party (Nintendo / AAA)
  studio on an anchored scorecard, then loop — shoot fixed evidence (contact sheet, recorded
  multi-screen session with real audio, phone strips, perf, audio report) → a FRESH critic
  subagent scores every row and ranks fixes → one owner per coupled system fixes the top gaps →
  repeat until every row ≥ 8 or the minimum stops rising. Use when a working game "looks clumsy",
  "feels like all our other games", needs to go "closer to Nintendo / AAA", or for any
  "keep improving until it's 8/10" request on a game that already plays end to end.
dependsOn:
  - jonmumm/skills@procedural-3d-web-game
  - jonmumm/skills@imagegen
  - jonmumm/skills@verify-on-device
---

# AAA hill-climb

The generic loop (frozen rubric, proven evaluators, fresh blind panel, keep/revert, pivot once)
is `hillclimb`; this skill specializes it.

A playable game gets good by **climbing a hill in fixed steps**, graded by someone who didn't
build it. This is the loop that took Story Nook (a cast party bedtime game) from a
"competent indie demo" to a build the family called "really great" in one day: baseline
min 4/10 → A02 5 → A03 6 → plateau at 6 over A04–A05, every row up 1–3 points
(see `references/case-study-story-nook.md`).

It extends the critic loop in `procedural-3d-web-game` (read its `references/critic-loop.md`)
from "build a new scene" to "raise a shipped game": phones, story, audio and payoff included.

## When to start

- The game plays end to end (a vertical slice at least). Polishing a broken loop is waste.
- The user's bar is a studio bar ("Nintendo", "AAA", "less clumsy", "not the same look as our
  other games"). A small fix stays a small fix; don't start this loop for it.

## Step 0 — Re-baseline on a harsher scorecard (round 00)

Old scorecards drift toward "good for us". Write a new one, `critic/aaa/SCORECARD.md`, from
`references/scorecard-aaa.md`: named references as the 10 (e.g. Paper Mario, Tearaway, Yoshi's
Crafted World for papercraft), an **anchor for 6, 8 and 10 on every row**, and the sentence
"8 = a first-party art director would sign off shipping it". Then grade the *current* build with
**three** fresh critics on the same evidence. Expect previous 7s and 8s to land at 4–6. That drop
is the point. The three also give each row's **spread** (max − min): write it into the scorecard.
A later round only moved a row if the change beats its spread; a row with spread ≥ 2 gets split
into yes/no checks with a cap, like Onboarding's "explain three outcomes" (`hillclimb` Step 1).

**Rows come from the game, not from Story Nook.** Write the game's audience (kids / family /
adults) at the top of the scorecard and pick rows for it: kid-UX and "Calm (bedtime)" rows only
when kids play it (Trivia Jam is for adults; the user had to say so twice). Every scorecard keeps
the **Onboarding & legibility** row: a first-time player can say what caused each outcome.
Pocket Draft scored 6–7 on craft while a new player "had no clue what is going on".

**The user's taste outranks the critic.** Before round 00, write `critic/TASTE.md`: vetoes (from
the global CLAUDE.md "Taste" list and anything the user has said about this game) and **things
the user already liked**, each with a shot. The critic reads it and any round that breaks a veto
or loses a liked thing is reverted, whatever it scored. Rocket Crew's critic added faces to the
rockets and made the planets "look less like real planets"; both had been liked or vetoed.
**Characters get pose tests, not just critic scores.** An image critic scored a golfer 8.2/10 at
the top of his swing while his arm crossed his face, and an earlier round's hack (lifting the hands
so they'd show past his big head) had raised that score. Any round touching a rig runs the pose
assertions and the 4-angle pose sheet from `procedural-3d-web-game/references/character-motion.md`.
A failed assertion reverts the round, whatever it scored.
A redesign of an existing game always keeps the pre-climb look as option 1 (Trivia Jam: "I kind
of like the existing one the best"). Turn each of those into a **golden pair** in
`critic/golden.md` (the shot the user preferred vs the one they didn't); round 00's critics must
pick the user's side on most of them, or the scorecard is missing the user's taste.

**Read the baseline's largest gap literally.** If the critic says "the art itself is the
ceiling", no amount of lighting or shaders will fix it: change the asset pipeline first
(`imagegen`: style bible + prompt prefix, 4-image calibration, character sheet → poses with
an image-edit model, background removal, WebP + manifest; ElevenLabs for music beds and foley).
In Story Nook that one pass was worth more than any later pass. It is also where the money goes:
agree the pass's cap in `.asset-budget.json` first, calibrate at 1K and get the sheet approved
before the bulk run, and generate parts rather than permutations (`imagegen` → "Cost
discipline").

## Step 1 — A fixed evidence rig (one command per round)

The critic only sees evidence, so evidence is the product. Build `scripts/round.sh NN` once
(template: `references/evidence-rig.md`). Every round, same seed, same story, same views:

1. **Contact sheet** of named camera views + every hero moment (a scenario hook that jumps to a
   beat, e.g. `?hook` + `loadScenario`), with automatic checks written into the log
   (brightness curve, framing, shader program count, frame-time p95).
2. **A recorded session**: every screen side by side (TV | grown-up phone | kid tablet) with the
   TV's **real audio**, playing the whole game through, plus event marks (`marks.json`).
3. **Phone strip / phones sheet**: every phone state at CSS scale.
4. **Perf JSON** (p50/p95/p99 frame times, programs at start vs end, input latency).
5. **Audio report + spectrogram** per section (loudness, low/treble share, harsh transients).

**Held-out run:** `round.sh` also takes a second seed/scenario, shot at round 00 and at hand-off
only and never shown to critics in between. Every family playtest note becomes a scenario hook
in it ("start from the planet we landed on"), so real failures stay in the evidence for good.

Keep each round's evidence under `critic/rounds/NN/` and commit only its small files (marks,
scores, notes), never the media. Open the session video for the user at each round: they will
want to watch it, and their reaction outranks the scorecard.

**Prune as you go.** After round NN is graded, delete the media (png, jpg, webp, mp4, webm,
wav, y4m) of every round older than the newest 3, except the best-scoring round. Keep their
marks and notes. 50+ rounds of full evidence filled a 2 TB disk (Dec 2026).

**Prove the rig, then freeze it.** Before round 01, show that every automatic check can fail:
point it at a build with a forced fault (a black or white TV via a scenario hook, a muted mix, a
hidden HUD) and confirm the log flags each one, and that two different builds produce visibly
different evidence. A check that never fails measures nothing (the empty `OGS_CONCEPTS` filter
"passed" by selecting nothing). Then freeze `round.sh` and its thresholds: a change to the rig
between rounds means re-shooting the previous round with it so the two are comparable. Gate the
session video with `verify-on-device`'s `av-verdict.mjs --expect-motion --expect-audio`.

## Step 2 — A fresh critic every round

Spawn a new subagent (strongest model) each round with `references/critic-prompt.md`: it reads
the scorecard, the spec and the evidence, **never the code**, grades against the references
(never against the previous round), and returns: a table (score + concrete evidence per row,
citing shot names and timestamps), the single largest gap, the top 6 fixes ranked by score per
effort in game-dev vocabulary, and one log row. Append the row to the scorecard log and commit.

Don't reuse a critic (it anchors on its own last scores) and don't argue with one. If a critic
misreads evidence, fix the evidence (see Gotchas), not the critic.

## Step 3 — Fix passes, split by coupling

- **One owner per coupled system.** The TV scene (camera, light, materials, animation, set) is
  one system: one agent owns `src/client/scene/**` + its art pipeline for the whole pass, with
  the critic's fixes as numbered steps, each with acceptance criteria that name shots
  ("no spread shot has >15% empty page floor; hero on a thirds line in 03, 05, 11, 18").
  Parallel agents on one coupled system make it worse.
- **The main loop does the independent rows** meanwhile: phone UI, kid UX, audio mix, story
  text, recorder fixes. Tell the scene agent exactly which files are off-limits.
- **Every agent prompt carries:** file ownership, "commit after each step", "look at the shots
  with the Read tool after each step", engineering rules (no `any`/`as`, tests green,
  never edit an existing test or threshold without saying why), a budget (steps or ~4 h), and
  a short final report: changes per step, best shots, perf, **thresholds moved (old → new)**,
  what wasn't achieved.
- Relay user-facing trade-offs (moved brightness targets, behaviour changes) to the user in
  plain words. Tests that pin behaviour stay; fold new content into existing structure instead.
- **Keep or revert, one step at a time.** After each numbered step, re-shoot the shots it names
  and give before/after to a **fresh critic as a blind A/B** (random order, no diff, no author
  notes). The fixing agent never decides. Keep the step only if the critic prefers "after" and
  nothing else regressed; otherwise revert it in full ("might help" is not kept). Log one row per step in `critic/decisions.tsv`
  (`round, step, hypothesis, shots, before, after, verdict, commit`), kept or reverted. Read it
  before planning the next round so reverted ideas aren't retried blind.

## Step 4 — Stop rule

Agree the stop rule before round 01: a target (every row ≥ 8) **and** a floor of rounds (at
least 3), so one lucky round can't end the run.

**At the first plateau, pivot once before stopping** (run the pivot as an `arena`: 3 candidates
from different categories, judged on the scorecard, best one kept). When the minimum is flat for two rounds,
look at `decisions.tsv`: if the kept steps were all the same kind of change (lighting, materials,
UI polish on the same system), run one more round whose fixes come from a *different category*:
the asset pipeline, the camera/staging model, a design rule that fights another rule, or
recombining near-misses that were reverted. Write the pivot's hypothesis down first.

Stop when every row ≥ 8 (after the floor), or the minimum stays flat through the pivot round, or
the budget ends. At a plateau, stop and hand the user: the score table (baseline vs now), the
latest video, the rows stuck and *why* (usually structural: the art approach, a design rule
like "bedtime = dark" fighting "readable"), and 2–3 concrete directions with a recommendation.
Plateaus are information: they tell you the next gain needs a different approach, not more
polish.

## Gotchas (all hit in practice)

- **Silent recordings.** A hung CoreAudio stalls every AudioContext clock (`currentTime` frozen,
  MediaRecorder emits nothing). Launch the recorder's Chrome with `--disable-audio-output`
  (a timer-driven fake speaker; capture comes from a MediaStreamDestination) and fall back to a
  silent video with a loud warning instead of crashing.
- **Stale evidence gets graded.** A critic graded Audio from an older round and scored the
  pre-upgrade synth. Always give the critic this round's audio.
- **Misleading metric names.** "clicksOrThumps = 0" was read as "no foley". Name metrics by
  intent ("harshClicks (want ≈0)") and tell the critic what each measures.
- **Recorder stalls.** Break the play loop on the end screen, click only elements that exist
  (`count()` first, short timeouts), and dump the stuck page's text when something times out.
- **Shared build output.** Two agents rebuilding the same bundle mid-run contaminate each
  other's shots. Build right before each shoot; accept the other agent's changes appearing.
- **Credits run out mid-pass** (fal 403 "Exhausted balance"). Generation scripts must fail
  before overwriting; tell running agents to fall back to existing art; ask the user to top up.
  The scripts mark the service exhausted for every agent, so nobody retries into the 403.
- **Rounds that "fix" by regenerating.** Each round's plan names its asset spend (e.g. "≤ 12
  images, ≤ $2"). A row that needs more is a decision for the user, not a fix. Prefer code
  (tint, relight, recompose, crop) over a new image.
- **Secrets live in ~/.zshenv**, so every shell has them (no `source ~/.zshrc` or `zsh -ic` needed); never printed or logged.
- **Long rounds.** A full round can exceed a 10-minute tool timeout: run it in the background.
- **Critic variance.** Fresh critics re-discover issues and sometimes miss fixed ones. Judge
  progress by the minimum and the trend over rounds, not a single row's wobble. With one critic
  per round, a 1-point step (Story Nook's 4 → 5 → 6) is inside the typical spread: on the row
  that sets the minimum, use 3–4 critics and take the median before calling it progress or a
  plateau.
- **Server timing vs TV staging.** When the TV adds a cinematic beat (a cloud punch-through at
  liftoff), the phones still follow the server clock: the Captain read problem 1 while the TV was
  a white screen. Hold visuals on the TV *and* move the server beat (Rocket Crew: countdown 4 → 6.5 s).
- **Generated music beds have silent heads and long fade-out tails.** Looping the whole file puts
  a 2–3 s dip at every seam, which critics hear as "the music cuts out". Loop the content window
  (first/last 50 ms block above −40 dBFS) and crossfade music into music.
- **Square-wave alarms click.** An instant square edge is a full-band click up to 20 kHz that the
  harshness detector counts at every problem start; use a triangle with a ~12 ms attack.
- **A per-bed high shelf beats a global low-pass** for hi-hat-heavy generated beds: −6 to −7 dB
  above 6 kHz on the offending beds only.
- **The user's playtest beats the critic.** A family note ("weird spikes on the planet", "start
  from the planet we landed on") goes into the very next pass, ahead of the critic's list.

- **A UI-polish variant (every screen × every size).** Rocket Crew went 5 → 7 in six passes with a
  `scripts/ui-matrix.mts` that plays one real mission and, at each phase, resizes every device through
  real sizes (iPhone SE/15/Pro Max with and without Safari bars, landscape; iPad mini/Air 2/Air/Pro
  portrait + landscape with and without bars; TV 720p/1080p/ultrawide/4:3/tall windows), plus
  `ui-sheets.py` (one labelled sheet per phase × role) and a 7-row UI scorecard (occlusion, clipping,
  spacing, readability, touch, consistency, phase polish). Lessons: tell the critic the sheets scale
  shots to one height (judge text size on full-size PNGs only), that Playwright has no iOS safe-area
  insets, and which transitions are timing-dependent; it found real bugs no gameplay round did (an ink
  outline ballooning into a black disc on resize, smoke whiteouts in tall windows, a 16:9-stage HUD
  over a window-aspect 3D camera).

- **"Amateur" from the owner on a 3D game means the asset pipeline, not more lighting** (Bobberbrook,
  "match WoW"). Six scene rounds of light, fog and camera left min 4; one Codex sheet of nine painted
  swatches (3×3, black gutters; ground, moss, path, bark, rock, stone, lakebed, two alpha leaf cards),
  sliced and made seamless in code (`slice-textures.py`: cross-fade with the half-offset copy, key leaf
  cards off black), then world-space ground blending and leaf-card canopies, moved the look more than
  any of them. Then paint the props too: half-painted worlds read as two styles.
- **The harshness detector counts birds and bright chimes.** Synth birdsong at 3–8 kHz, triangle stings
  two octaves up and TTS sibilants were most of 24–54 "harsh"/min. Birds 1.7–2.5 kHz with 30 ms
  attacks, sine stings an octave lower, an sfx low-pass ~4 kHz and a −10 dB narrator high shelf.
- **Check rigs: never open a 3D TV in the same browser as the phone screens.** It starves the shared
  GPU process and every later `goto` times out; start the room from `/host` for controller screens.
- **Read a child's verdict JSON from its `--out` file, not stdout**: piped stdout is cut at 64 KB on
  `process.exit`.

- **A row stuck through polish passes is structural** (Midnight Museum, Phone UI 5 for three rounds while
  every named defect was fixed: each critic found new emptiness). The pivot that moved it changed the
  staging model ("the phone IS the case board": the lineup fills ≥ 55% of an upright phone, actions are
  equal cards in the bottom band), not the polish.
- **Never animate scale or position on a button the e2e driver taps**: Playwright's click waits for the
  element to stop moving, so a pulsing card hangs the seam test. Pulse brightness or glow instead.
- **Script the shortest path to each check screen.** A setup that lets the bot play until a state happens
  ("until the kid gets an uncover turn") ran ~10 min and crashed the rig's browser twice.
- **Shared Mac, shared GPU.** Other sessions' rigs push the load to 50–230 and stall screenshots, the
  recorder's freeze/pop-in counters and timings. Log `uptime` with every round, tell the critic which
  counters are contaminated, and measure TV stillness on the TV panel alone (freezedetect on a crop): the
  stitched video's freeze count is mostly phones holding still by design.
- **Add a stranger row for public try paths** ("First 5 minutes, no app"): a `first5` script that opens the
  link on a laptop, opens it once on a phone, then joins every device by the QR and plays at a family's
  pace, shot every few seconds with each screen's text. It found the missing pitch, the unlabelled role
  picker and the clipped landscape cards that gameplay rounds never showed.
- **Never rebuild a session video from truncated recordings.** When a round times out, check every
  per-screen recording's duration first (`ffprobe`); one that ends early makes the round invalid. Padding
  it with its last frame (Bobberbrook round 21) handed the critic 330 s of freeze-frame as "evidence".

## References

- `references/scorecard-aaa.md` — the AAA scorecard template (rows, anchors, log format).
- `references/critic-prompt.md` — the fresh-critic prompt, ready to fill in.
- `references/evidence-rig.md` — round.sh, recorder, phone strip, audio report patterns.
- `references/case-study-story-nook.md` — rounds, what moved each row, costs, plateau analysis.
- `references/case-study-paper-mountain-video-blind-ab.md` — 10-round order-debiased blind AB+BA `gemini-decision-1` video/audio hill-climb (0-PNG slice harness, factorial video/audio ablation, Logic/GarageBand EXS+CAF studio sampler, cepstrum gate, 14/14 sweep for `$0.0315`).
