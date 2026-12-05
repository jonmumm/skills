#!/usr/bin/env python3
"""Check every AI-cited own-domain URL for 404s/redirects and optionally check live App Store rating drift.

Usage:
  python3 aeo/scripts/check_cited_urls.py aeo [--answers aeo/answers] [--app-store-id 1572651051]
"""
import argparse
import glob
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request

CTX = ssl.create_default_context()
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def check_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            return r.status, r.geturl(), None
    except urllib.error.HTTPError as e:
        return e.code, url, str(e)
    except Exception as e:
        return None, url, str(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="the aeo/ folder")
    ap.add_argument("--answers", help="answers directory (default: all answers* under folder)")
    ap.add_argument("--app-store-id", default="", help="optional numeric Apple App Store trackId to check live rating")
    args = ap.parse_args()

    brand = json.load(open(os.path.join(args.folder, "brand.json"), encoding="utf-8"))
    domain = re.sub(r"^https?://(www\.)?", "", brand.get("domain", "")).strip("/").lower()
    if not domain:
        sys.exit("No domain in brand.json")

    if args.answers:
        files = sorted(glob.glob(os.path.join(args.answers, "*", "*.md")))
    else:
        files = sorted(glob.glob(os.path.join(args.folder, "answers*", "*", "*.md")))

    url_re = re.compile(r"https?://(?:www\.)?" + re.escape(domain) + r"[^\s)\]>\"'<]*", re.I)
    cited = {}
    for p in files:
        txt = open(p, encoding="utf-8", errors="replace").read()
        for u in url_re.findall(txt):
            u = u.rstrip(".,;:)")
            cited.setdefault(u, []).append(os.path.relpath(p, args.folder))

    dead = []
    print(f"Checking {len(cited)} unique cited URLs on {domain}:")
    for u in sorted(cited):
        status, final_url, err = check_url(u)
        tag = f"[{status}]" if status else "[ERR]"
        print(f"  {tag} {u} (cited in {len(cited[u])} files)")
        if status != 200:
            dead.append({"url": u, "status": status, "error": err, "files": cited[u]})

    if args.app_store_id:
        try:
            data = json.loads(
                urllib.request.urlopen(f"https://itunes.apple.com/lookup?id={args.app_store_id}", timeout=15, context=CTX).read().decode()
            )
            res = (data.get("results") or [None])[0]
            if res:
                print(
                    f"\nLive US App Store (id{args.app_store_id}): {res.get('trackName')} | "
                    f"ratings={res.get('userRatingCount')} avg={res.get('averageUserRating')} | "
                    f"url={res.get('trackViewUrl')}"
                )
        except Exception as e:
            print(f"\nApp Store lookup failed: {e}")

    if dead:
        print(f"\nDEAD/NON-200 OWN-DOMAIN URLS ({len(dead)}):")
        for d in dead:
            print(f"  - {d['url']} ({d['status'] or d['error']}) <- {', '.join(d['files'][:4])}")
        return 1
    print("\nAll AI-cited own-domain URLs returned 200.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
