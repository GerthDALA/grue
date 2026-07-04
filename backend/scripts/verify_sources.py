"""Vérifie la vivacité des URLs sources du corpus (make verify-sources).

À lancer depuis une machine avec accès réseau avant toute démo : chaque entrée
du corpus doit pointer vers une source accessible. Les échecs sont listés pour
requalifier les entrées concernées en confidence="unverified".
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

import httpx  # noqa: E402

from grue.rules.corpus import load_corpus  # noqa: E402


def main() -> int:
    corpus = load_corpus()
    urls = sorted({url for entry in corpus.entries for url in entry.sources})
    failures = []
    with httpx.Client(timeout=15, follow_redirects=True, headers={"User-Agent": "grue-verify/0.1"}) as client:
        for url in urls:
            try:
                resp = client.get(url)
                status = resp.status_code
            except httpx.HTTPError as exc:
                status = f"erreur ({exc.__class__.__name__})"
            ok = isinstance(status, int) and 200 <= status < 400
            print(f"{'OK ' if ok else 'KO '} {status}  {url}")
            if not ok:
                failures.append(url)
    if failures:
        print(f"\n{len(failures)} source(s) inaccessibles — requalifiez les entrées concernées "
              "en confidence=\"unverified\" ou corrigez les URLs.")
        return 1
    print(f"\n{len(urls)} sources vérifiées.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
