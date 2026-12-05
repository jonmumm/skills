#!/usr/bin/env python3
"""Run clean, isolated multi-engine AEO audits (Claude, Codex/ChatGPT, Gemini).

Each prompt runs inside a fresh empty temporary directory so no repo files or
project instructions leak into the answer. Captures both verbatim answers
(for OpenAEO's score_answers.py) and exact web-search fan-out queries.

Usage:
  python3 aeo/run_audit.py --engines claude,codex,gemini --sample 1 --workers 5 --resume
  python3 aeo/run_audit.py --engines claude,codex,gemini --ids p01,p04,p05,p06,p13,p14,p15,p16,p20,p21 --sample 2 --resume
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
sys.path.insert(0, os.path.join(SCRIPT_DIR, "scripts"))
import score_answers  # noqa: E402

PROMPT_SUFFIX = (
    " Answer as you would for a user asking this. "
    "Search the web if you would normally. End with the URLs you used."
)


def extract_urls(text):
    return sorted(set(u.rstrip(".,;:)") for u in re.findall(r"https?://[^\s)\]>\"'<]+", text or "")))


def run_claude(prompt_text, timeout=150):
    full_prompt = prompt_text + PROMPT_SUFFIX
    with tempfile.TemporaryDirectory() as tmpd:
        cmd = [
            "claude",
            "-p",
            full_prompt,
            "--output-format",
            "stream-json",
            "--verbose",
            "--setting-sources",
            "project",
            "--strict-mcp-config",
            "--mcp-config",
            '{"mcpServers":{}}',
            "--allowedTools",
            "WebSearch,WebFetch",
        ]
        p = subprocess.run(
            cmd,
            cwd=tmpd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        queries = []
        answer = ""
        for line in p.stdout.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if ev.get("type") == "assistant":
                for block in (ev.get("message") or {}).get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "WebSearch":
                        q = (block.get("input") or {}).get("query")
                        if q and q not in queries:
                            queries.append(q)
            elif ev.get("type") == "result":
                if ev.get("result"):
                    answer = str(ev["result"]).strip()
        if not answer and p.returncode != 0:
            raise RuntimeError(f"claude exit {p.returncode}: {(p.stderr or p.stdout)[:400]}")
        return answer, queries


def run_codex(prompt_text, timeout=150):
    full_prompt = prompt_text + PROMPT_SUFFIX
    with tempfile.TemporaryDirectory() as tmpd:
        cmd = [
            "codex",
            "exec",
            "--skip-git-repo-check",
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
            "-c",
            'web_search="live"',
            "--json",
            full_prompt,
        ]
        p = subprocess.run(
            cmd,
            cwd=tmpd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        queries = []
        messages = []
        for line in p.stdout.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if ev.get("type") == "item.completed":
                item = ev.get("item") or {}
                itype = item.get("type")
                if itype == "web_search":
                    action = item.get("action") or {}
                    qs = action.get("queries") or ([item.get("query")] if item.get("query") else [])
                    for q in qs:
                        if q and q not in queries:
                            queries.append(q)
                elif itype == "agent_message" and item.get("text"):
                    messages.append(str(item["text"]).strip())
        answer = messages[-1] if messages else ""
        if not answer and p.returncode != 0:
            raise RuntimeError(f"codex exit {p.returncode}: {(p.stderr or p.stdout)[:400]}")
        return answer, queries


def run_gemini(prompt_text, timeout=150):
    full_prompt = prompt_text + PROMPT_SUFFIX
    with tempfile.TemporaryDirectory() as tmpd:
        cmd = [
            "gemini",
            "--skip-trust",
            "-e",
            "none",
            "-m",
            "gemini-3.8-flash",
            "-y",
            "-o",
            "stream-json",
            "-p",
            full_prompt,
        ]
        p = subprocess.run(
            cmd,
            cwd=tmpd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        queries = []
        chunks = []
        for line in p.stdout.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            etype = ev.get("type")
            if etype == "tool_use" and ev.get("tool_name") == "google_web_search":
                q = (ev.get("parameters") or {}).get("query")
                if q and q not in queries:
                    queries.append(q)
            elif etype == "message" and ev.get("role") == "assistant" and ev.get("content"):
                chunks.append(str(ev["content"]))
        answer = "".join(chunks).strip()
        if not answer and p.returncode != 0:
            raise RuntimeError(f"gemini exit {p.returncode}: {(p.stderr or p.stdout)[:400]}")
        return answer, queries


RUNNERS = {
    "claude": run_claude,
    "codex": run_codex,
    "gemini": run_gemini,
}


def run_one(engine, pid, meta, answers_root, sample, date_str, resume, timeout):
    out_dir = os.path.join(answers_root, engine)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{pid}.md")
    if resume and os.path.exists(out_path) and os.path.getsize(out_path) > 40:
        return {"engine": engine, "id": pid, "sample": sample, "skipped": True, "ok": True}

    t0 = time.time()
    last_err = None
    for attempt in range(2):
        try:
            answer, queries = RUNNERS[engine](meta["prompt"], timeout=timeout)
            if not answer or len(answer) < 20:
                raise RuntimeError(f"Empty/short answer ({len(answer)} chars)")
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(answer + "\n")
            return {
                "date": date_str,
                "engine": engine,
                "sample": sample,
                "id": pid,
                "prompt": meta["prompt"],
                "type": meta["type"],
                "words": meta["words"],
                "queries": queries,
                "cited_urls": extract_urls(answer),
                "answer_chars": len(answer),
                "duration_sec": round(time.time() - t0, 1),
                "ok": True,
                "error": None,
            }
        except Exception as e:
            last_err = str(e)
            time.sleep(2)
    return {
        "date": date_str,
        "engine": engine,
        "sample": sample,
        "id": pid,
        "prompt": meta["prompt"],
        "type": meta["type"],
        "words": meta["words"],
        "queries": [],
        "cited_urls": [],
        "answer_chars": 0,
        "duration_sec": round(time.time() - t0, 1),
        "ok": False,
        "error": last_err,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default=SCRIPT_DIR)
    ap.add_argument("--engines", default="claude,codex,gemini")
    ap.add_argument("--ids", default="", help="comma-separated prompt IDs; default all")
    ap.add_argument("--sample", type=int, default=1)
    ap.add_argument("--dated", action="store_true", help="write to answers-<YYYY-MM-DD>[-sN] instead of answers[-sN] (preserves baseline)")
    ap.add_argument("--out-dir", default="", help="explicit answers directory override")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=150)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    prompts = score_answers.load_prompts(os.path.join(args.folder, "prompts.md"))
    wanted_ids = [s.strip() for s in args.ids.split(",") if s.strip()] or list(prompts.keys())
    engines = [e.strip() for e in args.engines.split(",") if e.strip()]
    for e in engines:
        if e not in RUNNERS:
            sys.exit(f"Unknown engine: {e}")

    date_str = datetime.date.today().isoformat()
    if args.out_dir:
        answers_root = args.out_dir
    elif args.dated:
        suffix = "" if args.sample == 1 else f"-s{args.sample}"
        answers_root = os.path.join(args.folder, f"answers-{date_str}{suffix}")
    else:
        answers_root = os.path.join(
            args.folder, "answers" if args.sample == 1 else f"answers-s{args.sample}"
        )
    run_dir = os.path.join(args.folder, "runs", date_str)
    os.makedirs(run_dir, exist_ok=True)

    jobs = [(e, pid, prompts[pid]) for e in engines for pid in wanted_ids if pid in prompts]
    print(f"Running {len(jobs)} jobs (engines={engines}, sample={args.sample}, workers={args.workers}) -> {answers_root}", flush=True)

    results_by_engine = {e: [] for e in engines}
    ok_count = 0
    fail_count = 0
    skip_count = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {
            ex.submit(run_one, e, pid, meta, answers_root, args.sample, date_str, args.resume, args.timeout): (e, pid)
            for e, pid, meta in jobs
        }
        for fut in concurrent.futures.as_completed(futs):
            e, pid = futs[fut]
            rec = fut.result()
            if rec.get("skipped"):
                skip_count += 1
                print(f"  [SKIP] {e}/{pid}", flush=True)
                continue
            results_by_engine[e].append(rec)
            log_path = os.path.join(run_dir, f"{e}-s{args.sample}.jsonl")
            with open(log_path, "a", encoding="utf-8") as lf:
                lf.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if rec["ok"]:
                ok_count += 1
                print(
                    f"  [OK] {e}/{pid} ({rec['duration_sec']}s, {rec['answer_chars']} chars, {len(rec['queries'])} queries: {rec['queries'][:2]})",
                    flush=True,
                )
            else:
                fail_count += 1
                print(f"  [FAIL] {e}/{pid}: {rec['error']}", flush=True)

    print(f"\nDone: ok={ok_count}, skipped={skip_count}, failed={fail_count}", flush=True)
    return 1 if fail_count else 0


if __name__ == "__main__":
    sys.exit(main())
