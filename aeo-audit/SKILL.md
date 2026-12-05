---
name: aeo-audit
description: Multi-engine Answer Engine Optimization (AEO) audit and repeatable monitoring loop across Claude, Codex/ChatGPT, and Gemini using clean-room CLI runs with web search fan-out capture. Builds a frozen buyer-vs-category question set, separates mentioned/cited/recommended outcomes, audits cited 404s and brand accuracy, builds AI-citation outreach lists, ranks evidence-backed fixes, and supports dated recurring reruns. Use when asked to run an AEO audit, check AI search visibility, inspect AI search queries, diagnose why competitors get recommended, or rerun a scheduled AEO check.
---

# Multi-Engine AEO Audit (`aeo-audit`)

Clean-room Answer Engine Optimization (AEO) workflow extending Jam's MIT-licensed OpenAEO method across **Claude (`claude -p`)**, **ChatGPT/Codex (`codex exec`)**, and **Gemini (`gemini -p`)** with zero external API fees, automatic search fan-out capture, and dated rerun diffing.

Everything for a project lives under `aeo/` in the target repo so reruns compare apples to apples:

```text
aeo/
├── brand.json               # brand, aliases, domain, competitors, not_confused_with
├── prompts.md               # FROZEN prompt set (p01..p25 discovery + b01..b05 branded)
├── paste-pack.md            # optional manual spot-check pack for consumer web apps
├── site-check.json          # technical crawl (robots.txt, crawlers, HTML, prices, schema, sitemap)
├── answers/<engine>/<id>.md # baseline Sample 1 verbatim answers
├── answers-s2/, answers-s3/ # repeat samples on top-10 commercial prompts
├── answers-<YYYY-MM-DD>/    # dated rerun archives (--dated flag)
├── runs/<YYYY-MM-DD>/       # structured JSONL logs with exact web-search fan-out queries
├── results*.json            # OpenAEO scoreboards (with hand-verified recommended lists)
├── accuracy.md              # branded fact-check + live site drift + dead AI-cited 404s
├── losses.md                # top 10 commercial losses with cited URLs & classifications
├── competitors.md           # share of voice, search fan-out, Reddit/YouTube & profile audit
├── outreach.md              # third-party cited URLs (excluding own site & competitor blogs)
├── findings.md              # numbered evidence-backed findings (F01..)
├── actions.md               # ranked Pass-1 + Pass-2 actions tied to Finding IDs & URLs
├── shipped.md               # log of deployed fixes (URL + date) for before/after measurement
├── report.md                # executive report
└── fixes/                   # drafted site edits, pages, and <100-word outreach emails
```

## Non-Negotiable Rules

1. **Real data only.** Never invent answers, counts, URLs, or results. If a URL returns 403/404, list it under "couldn't check".
2. **Evidence behind every claim.** Quote the exact prompt ID, answer excerpt, search query, or URL.
3. **Stop at the prompt set on first run.** Show `aeo/brand.json` and `aeo/prompts.md` and get user approval before collecting answers. Once approved, **freeze prompt IDs and wording forever** — never regenerate or renumber them.
4. **Never publish, push, merge, deploy, or email without explicit approval.** Writing inside `aeo/` is always safe; live site edits and outreach require a yes.
5. **Clean-room isolation.** Every prompt runs inside a fresh `tempfile.TemporaryDirectory()` (`--setting-sources project --strict-mcp-config` on Claude; `--ephemeral --ignore-user-config --ignore-rules -c 'web_search="live"'` on Codex; `--skip-trust -e none` on Gemini) so repo files and project instructions never contaminate answers.

## Workflow (First-Time Audit)

### Step 1: Inputs & Frozen Prompt Set (`aeo/brand.json`, `aeo/prompts.md`)
1. Read the project's homepage, pricing, docs/`llms.txt`, and comparison pages to extract real paid capabilities (with source URLs), buyer jobs, and 3–6 initial competitors. Drop anything the product cannot actually deliver.
2. Fill `aeo/brand.json`.
   - **Gotcha — name collisions:** If the brand name is also a common word, song, or podcast, populate `not_confused_with` with distinguishing terms.
   - **Gotcha — common-verb competitors:** Never add a bare common English word (e.g. `"Speak"`) as a case-insensitive competitor name/alias in `brand.json`, or `score_answers.py` will false-positive on prose like *"when people speak"*. Use `"Speak app"` or domain-specific aliases.
   - **Gotcha — shared store domains:** Never assign `"apps.apple.com"` as a competitor's domain, or `score_answers.py` will strip App Store URLs from third-party domain counts.
3. Build **25 discovery prompts (`p01`–`p25`)** split roughly 50/50 between `category` words (industry/competitor terms: `best`, `persona`, `alternatives`, `vs`, `price`) and `buyer` words (plain problem language, `best`, `persona`, `price`, `howto`), plus **5 separate branded prompts (`b01`–`b05`, type `branded`)** for accuracy checking only.
4. Run `scripts/validate_prompts.py` to enforce **0 brand mentions** in discovery prompts and **0 banned category terms or competitor names** in `buyer` prompts. Flag any medium-fit `howto` prompts where buyers might not pay for a tool.
5. **Show the user `brand.json` + `prompts.md` and wait for approval before collecting answers.**

### Step 2: Technical Site Check (`site_check.py`)
```bash
python3 <skill>/scripts/site_check.py <domain> --pricing /pricing/ --crawl 40 --out aeo/site-check.json
```

### Step 3: Collect Clean-Room Answers & Search Fan-Out (`run_audit.py`)
Run Sample 1 across engines (default: `claude,codex,gemini`; respect any user quota preference) plus repeat samples `s2` and `s3` on the top 10 highest-intent buying prompts to separate real visibility from run-to-run noise:
```bash
python3 <skill>/scripts/run_audit.py --folder aeo --engines claude --sample 1 --workers 4 --resume
python3 <skill>/scripts/run_audit.py --folder aeo --engines codex  --sample 1 --workers 3 --resume
python3 <skill>/scripts/run_audit.py --folder aeo --engines gemini --sample 1 --workers 4 --resume
# Repeat samples on top 10 buying prompts:
python3 <skill>/scripts/run_audit.py --folder aeo --engines claude,codex --ids <top10> --sample 2 --workers 3 --resume
python3 <skill>/scripts/run_audit.py --folder aeo --engines claude,codex --ids <top10> --sample 3 --workers 3 --resume
```
*Note:* Label CLI runs honestly in reports (e.g., `"Claude (agent + web search)"`, `"Codex/ChatGPT (agent + web search)"`, `"Gemini CLI + Google Search"`), and write `aeo/paste-pack.md` for optional consumer-app spot checks.

### Step 4: Score Three Separate Outcomes (`score_answers.py`)
1. Run `python3 <skill>/scripts/score_answers.py aeo` (and `--answers aeo/answers-s2`, `-s3`).
2. Add any untracked competitor recommended in 2+ answers to `aeo/brand.json` and rerun.
3. **Read every discovery answer** and hand-fill its `recommended` array in `results*.json` (in order; `[]` if no vendor recommended; exclude `X` in `"alternatives to X"` unless explicitly advised to stay). Rerun `score_answers.py` to compute separate **mentioned**, **cited**, **recommended**, **#1 position**, **share of voice**, and **category vs buyer** splits.

### Step 5: Audit Branded Accuracy, Dead Cited URLs & Query Fan-Out
1. Run `python3 <skill>/scripts/check_cited_urls.py aeo [--app-store-id <numeric_id>]` to catch **every dead 404 own-domain URL AI actually cited** and any live App Store rating/slug drift vs homepage/pricing claims.
2. Inspect `b01`–`b05` across all engines for misidentifications, stale facts, and wrong prices → write `aeo/accuracy.md`.
3. Analyze `aeo/runs/<date>/*.jsonl` search fan-out queries per engine: unprompted brand injections in Query #1, `"2026"` bias, `"reddit"` bias, comparison/pricing modifiers.

### Step 6: Loss Diagnosis, Competitor Audit & Source-Based Outreach
1. **Top 10 commercial losses (`aeo/losses.md`):** Open actual cited URLs (never guess). Classify each loss as one of: `not in the running`, `cited, not picked` ("Woodpecker effect"), `named, not picked`, `wrong facts`, `technical access`, `open ground`, or `not a fit`. Always check existing site pages before proposing new content.
2. **Why competitors win (`aeo/competitors.md`):** Top cited domains, Reddit/YouTube presence, brand directory/profile consistency (App Store, Product Hunt, AlternativeTo, G2/Crunchbase, niche directories).
3. **AI-citation outreach list (`aeo/outreach.md`):** Export all third-party cited URLs, strip own domain and separate competitor-owned blogs, rank by citation count, cross-reference any existing outreach CRM/CSV so you never duplicate sent emails.

### Step 7: Numbered Findings, Two-Pass Actions, Report & Top-3 Drafts
1. Write numbered evidence-backed findings (`aeo/findings.md`).
2. Write ranked actions (`aeo/actions.md`) referencing Finding IDs & URLs, then run an explicit **Pass 2** over every finding that produced no action in Pass 1.
3. Write `aeo/report.md` (verdict, scoreboard, words gap, engine fan-out split, wrong facts, losses, site check, ranked fixes, measurement setup, limits).
4. Draft the **top 3 highest-leverage fixes** into `aeo/fixes/` (redirects, upgrades to already-cited pages, entity/vs pages, <100-word outreach drafts) and initialize `aeo/shipped.md`. Present findings and wait for approval before touching live site code or sending anything.

## Recurring Scheduled Rerun Mode

When invoked on a schedule (recommended: **biweekly**, or **weekly** while actively shipping fixes; 2–4 weeks post-deploy is typical for index pickup):

1. Keep `aeo/prompts.md` IDs and wording **100% frozen**.
2. Run with `--dated` so baseline and prior runs are preserved:
   ```bash
   python3 <skill>/scripts/run_audit.py --folder aeo --engines <engines> --sample 1 --dated --workers 3 --resume
   python3 <skill>/scripts/run_audit.py --folder aeo --engines <engines> --ids <top10> --sample 2 --dated --workers 3 --resume
   python3 <skill>/scripts/run_audit.py --folder aeo --engines <engines> --ids <top10> --sample 3 --dated --workers 3 --resume
   ```
3. Score the dated folders (`score_answers.py aeo --answers aeo/answers-<YYYY-MM-DD>`), fill `recommended` lists, and diff against the previous run's `results*.json` — **treat a move as real only when it holds across repeat samples** or ties to a shipped URL in `aeo/shipped.md`.
4. Run `check_cited_urls.py` and `site_check.py` to catch any newly hallucinated 404 URLs, crawler blocks, or rating/price drift.
5. Write a concise dated summary (`aeo/runs/<YYYY-MM-DD>/summary.md`) covering: delta vs prior run, new dead URLs or wrong facts, newly cited third-party roundups/directories not yet pitched, and 3 concrete proposed actions (with <100-word draft pitches where relevant).
6. **Strict scheduled guardrail:** Never deploy, merge, publish, post, or email automatically.
