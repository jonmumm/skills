#!/usr/bin/env python3
"""Validate aeo/prompts.md against score_answers.py schema and buyer-words banned list.

Usage:
  python3 validate_prompts.py aeo/prompts.md --brand "MyBrand" --banned "term1,term2,competitor1"
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score_answers  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompts_md")
    ap.add_argument("--brand", required=True, help="comma-separated brand names/aliases banned in discovery prompts")
    ap.add_argument("--banned", default="", help="comma-separated category terms & competitor names banned in buyer prompts")
    args = ap.parse_args()

    prompts = score_answers.load_prompts(args.prompts_md)
    brand_terms = [t.strip() for t in args.brand.split(",") if t.strip()]
    buyer_banned = brand_terms + [t.strip() for t in args.banned.split(",") if t.strip()]

    failures = []
    by_type, by_words = {}, {}
    disc = [k for k in prompts if k.startswith("p")]
    branded = [k for k in prompts if k.startswith("b")]

    for pid in disc:
        meta = prompts[pid]
        p, t, w = meta["prompt"], meta["type"], meta["words"]
        by_type[t] = by_type.get(t, 0) + 1
        by_words[w] = by_words.get(w, 0) + 1
        for term in brand_terms:
            if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", p, re.I):
                failures.append((pid, "brand_in_discovery", term, p))
        if w == "buyer":
            for term in buyer_banned:
                if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", p, re.I):
                    failures.append((pid, "banned_in_buyer", term, p))

    print(f"Parsed: {len(prompts)} total ({len(disc)} discovery, {len(branded)} branded)")
    print("By type:", by_type)
    print("By words:", by_words)
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" ", f)
        return 1
    print("PASS: zero brand mentions in discovery, zero banned category/competitor words in buyer prompts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
