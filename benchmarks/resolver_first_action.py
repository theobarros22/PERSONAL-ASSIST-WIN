# Copyright (c) 2026 Freefall contributors
# Licensed under the MIT License (see LICENSE).
"""Offline benchmark: first-action accuracy of the Live target resolver's
accessibility tier on real Windows 11 UI Automation trees.

    PYTHONPATH=src python benchmarks/resolver_first_action.py [--json]

For every labelled request in benchmarks/fixtures/real_ui_trees.json, the
label the user named (e.g. "Salvar" from "clique em Salvar") is handed to
`match_ax`, the zero-cost tier that runs before any model. A first action is
correct when the resolver picks the expected element, or refuses when the
dataset expects no click (ambiguous, disabled, non-clickable, missing or
truncated). Picking another element counts as a wrong first action.
Nothing is captured, sent to a model or injected.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path

from freefall.live.resolve import match_ax

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "benchmarks" / "fixtures" / "real_ui_trees.json"
REQUEST = re.compile(r"^(?:click|clique em|clica em|clicar em)\s+(.+)$", re.IGNORECASE)


def cases():
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    for screen in data["screens"]:
        els = screen["ax_elements"]["elements"]
        for req in screen["requests"]:
            m = REQUEST.match(req["text"].strip())
            label = m[1] if m else req["text"]
            yield screen["id"], label, els, req["expected"], req["reason"]


def outcome(picked, expected) -> str:
    if expected is None:
        return "correct_refusal" if picked is None else "wrong_click"
    if picked is None:
        return "missed"
    return "correct_click" if picked == expected else "wrong_click"


def run() -> dict:
    rows = []
    t0 = time.perf_counter()
    for sid, label, els, expected, reason in cases():
        m = match_ax(label, els)
        picked = m[0].get("n") if m else None
        rows.append(
            {
                "screen": sid,
                "label": label,
                "reason": reason,
                "expected": expected,
                "picked": picked,
                "outcome": outcome(picked, expected),
            }
        )
    ms = (time.perf_counter() - t0) * 1000 / max(len(rows), 1)
    counts = Counter(r["outcome"] for r in rows)
    ok = counts["correct_click"] + counts["correct_refusal"]
    by_reason: dict[str, Counter] = {}
    for r in rows:
        by_reason.setdefault(r["reason"], Counter())[r["outcome"]] += 1
    return {
        "requests": len(rows),
        "first_action_accuracy": round(ok / len(rows), 4),
        "wrong_clicks": counts["wrong_click"],
        "missed": counts["missed"],
        "outcomes": dict(counts),
        "by_reason": {k: dict(v) for k, v in sorted(by_reason.items())},
        "mean_ms_per_request": round(ms, 3),
        "errors": [r for r in rows if r["outcome"] in ("wrong_click", "missed")],
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="print every wrong or missed case")
    rep = run()
    if not ap.parse_args().json:
        rep.pop("errors")
    print(json.dumps(rep, ensure_ascii=False, indent=2))
