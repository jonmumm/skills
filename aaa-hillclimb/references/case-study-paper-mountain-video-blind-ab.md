# Case Study: Paper Mountain 3D Animated Series — Blind AB+BA Video & Audio Hill-Climb (`gemini-decision-1`)

Ten rounds of order-debiased blind AB+BA hill-climbing on a 28-second 3D cut-paper animated slice (`ep10-pikas-kite-hill/ch1_kite_bench`, 38–66 s) using `gemini-decision-1` (`720p@6fps` + `96k` stereo AAC). Total Decision API cost across **39 calls**: **`$0.0315`** (`$0.00172` per dual-pass AB+BA comparison).

Result (`baseline_r0` -> `cand_r10`): **14/14 dimensions won (`0` ties, `0` losses)** — `Mean P(B>A) = 0.6301`, `Overall P(B>A) = 0.6367`, `vfx_atmosphere +1.596`, `visual_craft +1.364`, `animation +0.815`, `overall_prestige +0.793`, `weak_vfx -41.8 pp`, `missing_contact_shadows -29.5 pp`, `flat_haze -28.2 pp`, `frozen_statues -24.8 pp`.

## Harness Architecture (Zero-Disk-Bloat Fast Loop)
1. **0-PNG Piped Slice Renderer (`render_slice.py`):** Captures 840 frames (28s @ 1280x720 30fps) via headless Playwright/Three.js piped directly into `ffmpeg` (`~60 s`, `~20 MiB` MP4, `0` temp PNGs on disk) + 6-frame contact sheet (`*_sheet.png`).
2. **Order-Debiased Dual-Pass Blind Judge (`compare_blind.py`):** Evaluates both `(A, B)` and `(B, A)` in blind order, averaging `P(B>A) = 0.5 * (p_AB + (1 - p_BA))` across 14 pairwise criteria + 8 defect probabilities + 6 solo 1–5 scores.
   - Always run a **noise-floor calibration (`R0 vs R0`)** first (`0.509` -> `±0.01` judge noise band).
   - Promotion bar: `mean_B_win >= 0.515`, `overall_B_win >= 0.505`, `max_defect_delta <= +0.08`.
   - Always run `compare_blind.py` **sequentially** (never concurrently) to avoid ledger/budget races.
3. **Zero-Render Factorial Ablations (`ffmpeg -c copy`):** Whenever a multi-change round misses promotion, mux `(Cand video + Champ audio)` and `(Champ video + Cand audio)` in `0.2 s` and run 2 blind AB+BA comparisons (`$0.0034`, `35 s`) to isolate which pillar won and which regressed before making another render.
4. **Deterministic Local Audio Gate (`audio_gate.py`):** Before paying for a blind judge call on audio, verify `-16.0 ± 0.5 LUFS`, `LRA <= 7.5 LU`, `TP <= -1.5 dBTP`, `0` stationary drone lines `> 4 s`, and **cepstrum echo check** (`14-18ms_z < 3.5`, `29-33ms_z < 3.5` — caught a hidden `31.7 ms` comb filter from `np.roll(breeze, 1520)` scoring `26.8`!).
5. **Before/After Composer (`make_before_after.py`):** Preserve `baseline_r0.mp4` permanently; compose synced 1080p side-by-side AND full-screen sequential audio+video comparison reels at the end so the user can verify gains directly.

## What Moved Scores vs. What Regressed
| Pattern | Blind Outcome | Lesson |
|---|---|---|
| **Big frame-wide world craft leaps** (4-layer watercolor cotton-paper horizon, deckled ridges, foreground corner botanical framing, contact AO `0.48–0.54`, lived-in craft props) | **Huge wins** (`R2: 0.603`, `R10 vs R0: 0.630`, 14/14 sweep) | Spend rounds transforming 40–60% of the visual field; subtle `±10°` tweaks tie inside judge noise (`R4: 0.489`). |
| **Pasting extra 3D eyebrows/half-lids/arm cards onto cute painted faces** | **Lost** (`R1: 0.487`, `anim -0.241`, `clipping +6.2 pp`) | Never bolt uncanny geometry onto charming painted faces; drive native rig setters PRE-`cast.update` and ear helpers POST-`cast.update`. |
| **Physical story blocking with strict clearance** (semicircle yaws, Owl wing-spread, Clover math sweep, low grounded Bunny hops `<= 0.20 u` keeping `>= 35 px` grass gap from furniture) | **Won** (`R8: anim 0.554, story 0.542`; `R10 vs R0: anim +0.815`) | Any overlap with furniture or high mid-air hover spikes `clipping_or_floating_artifact` (`+18.9 pp` in R8 -> fixed in R10). Never hide risers behind tables. |
| **Continuous silky crane-dolly glide vs. hard 1-frame jump cuts + heavy DOF** | **Glide won** (`R6` hard cuts hurt `calm_low_stim 0.464`; `10–15 px` blur softened VFX/paper edges) | Keep midground trees/props razor-sharp (`0–3 px` far-horizon DOF max) and use smooth eased camera glides. |
| **Local Logic/GarageBand studio multi-samples (`.exs`+`.caf` + Swift `AVAudioUnitSampler` + `.SDIR` reverb) + 100% dry raw TTS voices + `LRA 6.0–7.0 LU`** | **Best audio** (`R9b: overall 0.513`, `music_warmth 0.529`, `parent_prestige 0.532`, `synthetic -6.7 pp`) | Never add `aecho`/reverb/compression to TTS voices (`R3 +28 pp`, `R9 +8 pp`). Never use numpy Karplus-Strong (`R7b: audio -0.669`), `LRA 15.8` (starves action Foley, `R5`), `LRA 3.6` (flattens gust, `R9`), or `240 Hz` HPF on wind/bass (`R9c +18.9 pp`). |
