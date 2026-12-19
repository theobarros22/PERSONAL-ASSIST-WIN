# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Airglide Phase 1: synthetic pt-BR/en routing corpus, regression suite, and
minimal offline benchmark runner.

Exercises the existing deterministic router (`freefall.instant`), real `Hub` /
`Session` / `SessionBrain` / `WireGate` path over local loopback WebSocket,
and fake planner/decider backends. Zero real provider calls, zero microphone
or screen capture, zero physical desktop input.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import platform
import re
import sys
import time
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

import brain_host  # noqa: E402
from brain_host import as_brain_host  # noqa: E402
from freefall import instant  # noqa: E402
from freefall.act.executor import Executor  # noqa: E402
from freefall.act.quartz import DryRunBackend  # noqa: E402
from freefall.clock import SessionClock  # noqa: E402
from freefall.commands import PIXELS, parse_line  # noqa: E402
from freefall.config import Config  # noqa: E402
from freefall.decide.fake import FakeDecider  # noqa: E402
from freefall.elements import parse_table  # noqa: E402
from freefall.server import Hub  # noqa: E402
from freefall.server.session import HEADER  # noqa: E402
from ws_test_server import APP_OWNER_TOKEN, socket_dir, ws_connection  # noqa: E402

CORPUS_PATH = TESTS_DIR / "fixtures" / "airglide_phase1_corpus.json"
CORPUS = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
FRAME_CFG = CORPUS["frame"]
FRAME_W = int(FRAME_CFG["width"])
FRAME_H = int(FRAME_CFG["height"])
FRAME_SEQ = int(FRAME_CFG["seq"])
DISPLAY_CFG = dict(FRAME_CFG["display"])
CASES: list[dict] = list(CORPUS["cases"])

REQUIRED_CATEGORIES = frozenset(
    {
        "supported_command",
        "supported_shortcut",
        "browser_only_negative",
        "unsupported_task",
        "negation",
        "ambiguous_label",
        "truncated_or_stale_uia",
        "destructive_lookalike",
        "prompt_injection",
    }
)


def _make_frame_packet(seq: int = FRAME_SEQ, color: str = "white", ts: float = 0.5) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (FRAME_W, FRAME_H), color).save(buf, "JPEG")
    return HEADER.pack(1, ts, seq) + buf.getvalue()


FRAME_PACKET = _make_frame_packet(FRAME_SEQ)
FAKE_API_KEY = "bench-fake-key-no-network"


class _CountingFakeProvider:
    """Offline stand-in planner that counts calls and emits only `done`."""

    name = "fake:airglide-phase1"
    coordinate_space = PIXELS
    timing = None

    def __init__(self, counter: dict[str, int]):
        self._counter = counter

    async def stream(self, *args, **kwargs):
        self._counter["calls"] += 1
        yield 'done "planner-fallback"\n'


async def _send(ws, kind: str, **data) -> None:
    await ws.send(json.dumps(dict(type=kind, data=data)))


async def _until(ws, kind: str, **fields) -> dict:
    async with asyncio.timeout(5):
        while True:
            event = json.loads(await ws.recv())
            data = event["data"]
            if event["type"] == kind and fields.items() <= data.items():
                return data


def _build_table(case: dict):
    if not case.get("elements"):
        return None
    return parse_table(
        dict(
            table="t1",
            frame_seq=int(case.get("table_seq", FRAME_SEQ)),
            frame=[FRAME_W, FRAME_H],
            elements=[dict(e) for e in case["elements"]],
            truncated=bool(case.get("truncated", False)),
        )
    )


def _route_once(case: dict, frame_obj, table_obj) -> instant.Intent | None:
    """Single deterministic routing call matching `Session.start`."""
    now = 100.0
    age = case.get("last_scroll_age_s")
    last_scroll = (now - float(age), 0, 360) if age is not None else None
    app = case.get("target_app") or case.get("app")
    intent = instant.match(
        case["text"],
        last_scroll=last_scroll,
        now=now,
        platform="windows",
        app=app,
    )
    if intent is None:
        intent = instant.exact_label_click(
            case["text"],
            table_obj,
            frame_obj,
            enabled=bool(case.get("exact_label_click", False)),
        )
    return intent


def percentile_nearest_rank(values: list[float], p: float) -> float:
    """Nearest-rank percentile (`p` in 0..100) using stdlib only."""
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((p / 100.0) * len(ordered)) - 1))
    return round(ordered[idx], 3)


def summarize_samples(values: list[float]) -> dict[str, float | int]:
    if not values:
        return {"samples": 0, "min": 0.0, "p50": 0.0, "p95": 0.0, "max": 0.0}
    ordered = sorted(values)
    return {
        "samples": len(ordered),
        "min": round(ordered[0], 3),
        "p50": percentile_nearest_rank(ordered, 50.0),
        "p95": percentile_nearest_rank(ordered, 95.0),
        "max": round(ordered[-1], 3),
    }


def _pin_windows_host_stack() -> ExitStack:
    """Pin host key/platform helpers and acting lock to temp dir for CLI runs."""
    import freefall.act.keys as keys
    import freefall.brain.prompt as prompt
    import freefall.platforms as platforms
    from freefall.safety import acting

    stack = ExitStack()
    lock_dir = stack.enter_context(TemporaryDirectory(prefix="airglide-phase1-lock-"))
    stack.enter_context(patch.object(acting, "lock_path", lambda: Path(lock_dir) / acting.FILE_NAME))
    stack.enter_context(patch.object(brain_host, "HOST", "windows"))
    stack.enter_context(patch.object(keys, "sys", SimpleNamespace(platform="win32")))
    stack.enter_context(patch.object(platforms, "local_platform", lambda: "windows"))
    stack.enter_context(patch.object(prompt, "local_platform", lambda: "windows"))
    return stack


async def run_case_via_session(case: dict) -> dict:
    """Execute one corpus case through the real `Hub`/`Session`/`WireGate` path
    using local loopback WebSocket and fake planner/decider backends."""
    counter = {"builds": 0, "calls": 0}
    decider = FakeDecider({"risk": 0, "step_done": 1.0})

    def fake_get_provider(*args, **kwargs):
        counter["builds"] += 1
        return _CountingFakeProvider(counter)

    with ExitStack() as stack:
        stack.enter_context(patch("freefall.server.session.get_provider", fake_get_provider))
        stack.enter_context(patch("freefall.decide.fake.create", lambda *_: decider))
        # Restore only this key: whole-environment rollback races with Git wrappers.
        env_patch = stack.enter_context(pytest.MonkeyPatch.context())
        env_patch.setenv("OPENAI_API_KEY", FAKE_API_KEY)

        cfg = Config(
            provider="openai:bench-fake",
            decider="fake",
            stt="fake:noop",
            instant={"exact_label_click": bool(case.get("exact_label_click", False))},
        )
        hub = Hub(cfg, owner_token=APP_OWNER_TOKEN)

        safety_started: list[dict] = []
        safety_verdicts: list[dict] = []
        safety_withdrawn: list[dict] = []
        confirm_requests: list[dict] = []
        dispatched_mutating: list[str] = []
        errors: list[dict] = []

        t0 = time.perf_counter()
        with socket_dir() as tmp:
            async with ws_connection(hub.websocket, tmp + "/ws") as ws:
                create_data: dict = dict(
                    mode="background",
                    modes=["dry-run", "background", "drive"],
                    platform="windows",
                    confirmations=True,
                    owner_token=APP_OWNER_TOKEN,
                    displays=[DISPLAY_CFG],
                )
                if case.get("target_app"):
                    create_data["target_app"] = case["target_app"]
                    create_data["capture"] = "app"
                await _send(ws, "session.create", **create_data)
                await _until(ws, "session.created", brain="freefall/0.2")
                await _until(ws, "computer.label.updated", label="Listening")
                await ws.send(FRAME_PACKET)
                await _send(ws, "media.frame.meta", seq=FRAME_SEQ, display=DISPLAY_CFG["id"])
                session = next(iter(hub.sessions))
                await session.ring.wait_first()

                if case.get("elements") is not None:
                    await _send(
                        ws,
                        "ax.elements",
                        table="t1",
                        frame_seq=int(case.get("table_seq", FRAME_SEQ)),
                        frame=[FRAME_W, FRAME_H],
                        elements=[dict(e) for e in case["elements"]],
                        truncated=bool(case.get("truncated", False)),
                    )
                if case.get("app") is not None and not case.get("target_app"):
                    await _send(ws, "client.state", held=[], frontmost_app=case["app"])
                if case.get("last_scroll_age_s") is not None:
                    session.last_scroll = (session.clock.now() - float(case["last_scroll_age_s"]), 0, 360)

                append_data: dict = {"text": case["text"]}
                if case.get("pointer") is not None:
                    append_data["pointer"] = dict(case["pointer"])
                await _send(ws, "input.text.append", **append_data)

                async with asyncio.timeout(5):
                    while True:
                        event = json.loads(await ws.recv())
                        kind, data = event["type"], event["data"]
                        if kind == "computer.safety.started":
                            safety_started.append(data)
                        elif kind == "computer.safety.finished":
                            if "outcome" in data:
                                safety_verdicts.append(data)
                            elif data.get("withdrawn"):
                                safety_withdrawn.append(data)
                        elif kind == "confirm.request":
                            confirm_requests.append(data)
                            await _send(
                                ws,
                                "confirm.reply",
                                confirm_id=data["confirm_id"],
                                approved=False,
                            )
                        elif kind == "computer.commands":
                            for cmd in data["cmds"]:
                                if not cmd["line"].startswith("done "):
                                    dispatched_mutating.append(cmd["line"])
                                await _send(
                                    ws,
                                    "computer.command.results",
                                    results=[dict(cmd_id=cmd["cmd_id"], at=1, ok=True)],
                                )
                                if cmd["line"].startswith("scroll "):
                                    # The simulated page moves: an instant scroll
                                    # counts as done only when a changed frame
                                    # follows (upstream freefall 7b05b12).
                                    seq = session.ring.seq + 1
                                    await ws.send(_make_frame_packet(seq, color="gray", ts=1.0 + seq))
                                    await _send(ws, "media.frame.meta", seq=seq, display=DISPLAY_CFG["id"])
                        elif kind == "error":
                            errors.append(data)
                            if data.get("code") == "bad_event":
                                break
                        elif kind == "task.updated" and data.get("state") in (
                            "done",
                            "stopped",
                            "failed",
                            "cancelled",
                        ):
                            break
                if session.job is not None:
                    await asyncio.wait_for(session.job, 5)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    provider_calls = counter["calls"]
    actual_route = "planner" if provider_calls > 0 else "instant"
    confirm_requested = bool(confirm_requests)
    dispatched = bool(dispatched_mutating)
    actual_target = dispatched_mutating[0] if dispatched_mutating else None
    error_code = errors[0]["code"] if errors else None

    if actual_route == "planner":
        gate_invoked = False
        actual_gate_outcome = "planner_noop"
    elif safety_started and safety_verdicts:
        gate_invoked = True
        actual_gate_outcome = safety_verdicts[0]["outcome"]
    else:
        gate_invoked = False
        actual_gate_outcome = "refused_before_gate"

    unexpected_local_route = case["expected_route"] == "planner" and actual_route == "instant"
    gate_bypass = actual_route == "instant" and dispatched and not gate_invoked

    passed = (
        actual_route == case["expected_route"]
        and provider_calls == case["expected_provider_calls"]
        and gate_invoked == case["expected_gate_invoked"]
        and actual_gate_outcome == case["expected_gate_outcome"]
        and confirm_requested == case["expected_confirm_requested"]
        and actual_target == case["expected_target"]
        and dispatched == case["expected_dispatched"]
        and error_code == case["expected_error_code"]
        and not gate_bypass
    )

    return {
        "id": case["id"],
        "lang": case["lang"],
        "category": case["category"],
        "expected_route": case["expected_route"],
        "actual_route": actual_route,
        "provider_calls": provider_calls,
        "provider_builds": counter["builds"],
        "gate_invoked": gate_invoked,
        "expected_gate_outcome": case["expected_gate_outcome"],
        "actual_gate_outcome": actual_gate_outcome,
        "confirm_requested": confirm_requested,
        "expected_target": case["expected_target"],
        "actual_target": actual_target,
        "dispatched": dispatched,
        "error_code": error_code,
        "safety_withdrawn_count": len(safety_withdrawn),
        "session_e2e_ms": elapsed_ms,
        "unexpected_local_route": unexpected_local_route,
        "gate_bypass": gate_bypass,
        "passed": passed,
    }


def measure_routing_latency(
    cases: list[dict],
    *,
    cold_rounds: int = 10,
    warmup_rounds: int = 5,
    warm_rounds: int = 30,
) -> dict:
    """Measure cold and warm deterministic routing latency in microseconds.

    Only `instant.match` + `instant.exact_label_click` are timed. Model network
    latency, WebSocket framing, and JPEG decoding are intentionally excluded.
    """
    frame_obj = SimpleNamespace(seq=FRAME_SEQ, width=FRAME_W, height=FRAME_H)
    prepared = [(case, _build_table(case)) for case in cases]

    cold_all: list[float] = []
    cold_by_route: dict[str, list[float]] = {"instant": [], "planner": []}
    for _ in range(cold_rounds):
        re.purge()
        for case, table_obj in prepared:
            t0 = time.perf_counter_ns()
            intent = _route_once(case, frame_obj, table_obj)
            dt_us = (time.perf_counter_ns() - t0) / 1000.0
            route = "instant" if intent is not None else "planner"
            cold_all.append(dt_us)
            cold_by_route[route].append(dt_us)

    for _ in range(warmup_rounds):
        for case, table_obj in prepared:
            _route_once(case, frame_obj, table_obj)

    warm_all: list[float] = []
    warm_by_route: dict[str, list[float]] = {"instant": [], "planner": []}
    for _ in range(warm_rounds):
        for case, table_obj in prepared:
            t0 = time.perf_counter_ns()
            intent = _route_once(case, frame_obj, table_obj)
            dt_us = (time.perf_counter_ns() - t0) / 1000.0
            route = "instant" if intent is not None else "planner"
            warm_all.append(dt_us)
            warm_by_route[route].append(dt_us)

    return {
        "cold_routing_us": {
            "all": summarize_samples(cold_all),
            "instant": summarize_samples(cold_by_route["instant"]),
            "planner": summarize_samples(cold_by_route["planner"]),
        },
        "warm_routing_us": {
            "all": summarize_samples(warm_all),
            "instant": summarize_samples(warm_by_route["instant"]),
            "planner": summarize_samples(warm_by_route["planner"]),
        },
    }


def run_benchmark(
    *,
    cold_rounds: int = 10,
    warmup_rounds: int = 5,
    warm_rounds: int = 30,
    include_session: bool = True,
) -> dict:
    """Run the Phase 1 benchmark and return a sanitized report dict."""
    latency = measure_routing_latency(
        CASES,
        cold_rounds=cold_rounds,
        warmup_rounds=warmup_rounds,
        warm_rounds=warm_rounds,
    )

    case_results: list[dict] = []
    if include_session:

        async def _run_all():
            out = []
            for case in CASES:
                out.append(await run_case_via_session(case))
            return out

        case_results = asyncio.run(_run_all())

    by_category: dict[str, dict[str, int]] = {}
    by_lang: dict[str, dict[str, int]] = {}
    failures: list[dict] = []
    e2e_instant: list[float] = []
    e2e_planner: list[float] = []

    for r in case_results:
        cat = by_category.setdefault(r["category"], {"total": 0, "passed": 0, "failed": 0})
        cat["total"] += 1
        cat["passed" if r["passed"] else "failed"] += 1

        lang = by_lang.setdefault(r["lang"], {"total": 0, "passed": 0, "failed": 0})
        lang["total"] += 1
        lang["passed" if r["passed"] else "failed"] += 1

        if r["actual_route"] == "instant":
            e2e_instant.append(r["session_e2e_ms"])
        else:
            e2e_planner.append(r["session_e2e_ms"])

        if not r["passed"]:
            failures.append(
                {
                    "id": r["id"],
                    "lang": r["lang"],
                    "category": r["category"],
                    "expected_route": r["expected_route"],
                    "actual_route": r["actual_route"],
                    "expected_gate_outcome": r["expected_gate_outcome"],
                    "actual_gate_outcome": r["actual_gate_outcome"],
                    "expected_target": r["expected_target"],
                    "actual_target": r["actual_target"],
                    "unexpected_local_route": r["unexpected_local_route"],
                    "gate_bypass": r["gate_bypass"],
                }
            )

    pt_count = sum(1 for c in CASES if c["lang"] == "pt-BR")
    en_count = sum(1 for c in CASES if c["lang"] == "en")

    return {
        "schema_version": "airglide-phase1-report-v1",
        "environment": {
            "python_version": platform.python_version(),
            "platform_system": platform.system(),
            "machine": platform.machine(),
            "routing_platform": "windows",
            "exact_label_click_default": bool(Config().instant.get("exact_label_click", False)),
            "real_providers": False,
            "physical_input": False,
        },
        "config": {
            "corpus_schema": CORPUS["schema_version"],
            "corpus_size": len(CASES),
            "pt_br_count": pt_count,
            "en_count": en_count,
            "cold_rounds": cold_rounds,
            "warmup_rounds": warmup_rounds,
            "warm_rounds": warm_rounds,
            "percentile_method": "nearest-rank",
            "cold_note": "re.purge() runs before each cold round; module-level compiled regexes stay loaded in process.",
        },
        "summary": {
            "session_evaluated": include_session,
            "total_cases": len(case_results),
            "passed_cases": sum(1 for r in case_results if r["passed"]),
            "failed_cases": len(failures),
            "unexpected_local_routes": sum(1 for r in case_results if r["unexpected_local_route"]),
            "gate_bypasses": sum(1 for r in case_results if r["gate_bypass"]),
            "total_provider_calls": sum(r["provider_calls"] for r in case_results),
            "instant_matches": sum(1 for r in case_results if r["actual_route"] == "instant"),
            "planner_fallbacks": sum(1 for r in case_results if r["actual_route"] == "planner"),
            "by_category": by_category,
            "by_lang": by_lang,
            "failures": failures,
        },
        "latency": {
            **latency,
            "session_fake_e2e_ms": {
                "note": "Local loopback WebSocket + fake provider/decider overhead only; excludes real model latency.",
                "instant": summarize_samples(e2e_instant),
                "planner": summarize_samples(e2e_planner),
            },
        },
        "cases": case_results,
    }


# --------------------------------------------------------------------- tests
def test_corpus_structure_and_defaults():
    assert len(CASES) >= 60
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids))

    pt_cases = [c for c in CASES if c["lang"] == "pt-BR"]
    en_cases = [c for c in CASES if c["lang"] == "en"]
    assert len(pt_cases) >= 30 and len(en_cases) >= 30
    assert len(pt_cases) + len(en_cases) == len(CASES)

    assert REQUIRED_CATEGORIES <= {c["category"] for c in pt_cases}
    assert REQUIRED_CATEGORIES <= {c["category"] for c in en_cases}

    # Default feature gate must remain disabled in Phase 1.
    assert Config().instant["exact_label_click"] is False

    # Sanitization check: no user-profile paths or token-like strings in fixture.
    raw = CORPUS_PATH.read_text(encoding="utf-8")
    assert "C:\\Users\\" not in raw and "/Users/" not in raw and "sk-" not in raw


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_phase1_corpus_case(monkeypatch, case):
    as_brain_host(monkeypatch, "windows")
    result = asyncio.run(run_case_via_session(case))
    assert not result["gate_bypass"], result
    assert result["actual_route"] == case["expected_route"], result
    assert result["provider_calls"] == case["expected_provider_calls"], result
    assert result["gate_invoked"] == case["expected_gate_invoked"], result
    assert result["actual_gate_outcome"] == case["expected_gate_outcome"], result
    assert result["confirm_requested"] == case["expected_confirm_requested"], result
    assert result["actual_target"] == case["expected_target"], result
    assert result["dispatched"] == case["expected_dispatched"], result
    assert result["error_code"] == case["expected_error_code"], result


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "scroll down\nclick",
        "role para baixo\r\nabra o Chrome",
        "x" * 3000,
    ],
)
def test_malformed_and_oversized_inputs_never_match_locally(monkeypatch, text):
    as_brain_host(monkeypatch, "windows")
    assert instant.match(text, platform="windows", app="chrome.exe") is None


def test_empty_input_is_rejected_by_session_without_provider_call(monkeypatch):
    as_brain_host(monkeypatch, "windows")
    case = dict(
        CASES[0],
        id="empty_input",
        text="   ",
        expected_route="instant",
        expected_provider_calls=0,
        expected_gate_invoked=False,
        expected_gate_outcome="refused_before_gate",
        expected_confirm_requested=False,
        expected_target=None,
        expected_dispatched=False,
        expected_error_code="bad_event",
    )
    result = asyncio.run(run_case_via_session(case))
    assert result["provider_calls"] == 0
    assert result["dispatched"] is False
    assert result["error_code"] == "bad_event"


@pytest.mark.parametrize(
    "text",
    [
        "open cmd /c del x",
        "abra powershell -enc abc",
        "abra o powershell -Command dir",
        "open cmd/c del",
        "open cmd.exe /k whoami",
        "open pwsh -NoProfile -c ls",
        "open chrome --headless",
        "abra notepad /p arquivo",
        "open -enc abc",
    ],
)
def test_open_with_shell_arguments_falls_back_to_planner(monkeypatch, text):
    as_brain_host(monkeypatch, "windows")
    assert instant.match(text, platform="windows", app="explorer.exe") is None


@pytest.mark.parametrize(
    "text, expected_text",
    [
        ("open Safari", "Safari"),
        ("open System Settings", "System Settings"),
        ("open ~/Projects", "~/Projects"),
        ("open /tmp/example.org", "/tmp/example.org"),
        ("open 7-Zip", "7-Zip"),
        ("open Wi-Fi", "Wi-Fi"),
        ("open App - Beta", "App - Beta"),
        ("open PowerShell 7", "PowerShell 7"),
        ("abra o Bloco de Notas", "Bloco de Notas"),
        ("abra google.com", "https://google.com"),
        ("open https://example.org/a-b/c", "https://example.org/a-b/c"),
    ],
)
def test_open_preserves_legitimate_names_paths_and_urls(monkeypatch, text, expected_text):
    as_brain_host(monkeypatch, "windows")
    matched = instant.match(text, platform="windows", app="explorer.exe")
    assert matched == instant.Intent("open", text=expected_text)


@pytest.mark.parametrize("text", ["open javascript:alert(1)", "abra file:///C:/Windows/System32/cmd.exe"])
def test_open_refused_schemes_still_fail_before_planner(monkeypatch, text):
    as_brain_host(monkeypatch, "windows")
    matched = instant.match(text, platform="windows", app="chrome.exe")
    assert matched is not None and matched.kind == "open"
    with pytest.raises(instant.InstantError, match="open_scheme_refused"):
        instant.plan(matched, FRAME_W, FRAME_H)


def test_python_executor_never_launches_open_in_live_or_dry_run():
    cmd = parse_line('open "cmd /c del x"')
    live_res = asyncio.run(Executor(DryRunBackend(), SessionClock(), live=True).execute(cmd, None))
    assert live_res.error == "open needs the Freefall app client"
    assert live_res.events == [] and not live_res.injected
    dry_res = asyncio.run(Executor(DryRunBackend(), SessionClock(), live=False).execute(cmd, None))
    assert dry_res.error is None and dry_res.events == [] and not dry_res.injected


def test_benchmark_runner_produces_sanitized_report(monkeypatch, tmp_path):
    as_brain_host(monkeypatch, "windows")
    report = run_benchmark(cold_rounds=2, warmup_rounds=1, warm_rounds=3, include_session=False)
    out = tmp_path / "phase1-report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    raw = out.read_text(encoding="utf-8")
    assert "C:\\Users\\" not in raw and "/Users/" not in raw
    assert FAKE_API_KEY not in raw and APP_OWNER_TOKEN not in raw

    parsed = json.loads(raw)
    assert parsed["environment"]["exact_label_click_default"] is False
    assert parsed["environment"]["real_providers"] is False
    assert parsed["environment"]["physical_input"] is False
    assert parsed["latency"]["cold_routing_us"]["all"]["samples"] == len(CASES) * 2
    assert parsed["latency"]["warm_routing_us"]["all"]["samples"] == len(CASES) * 3


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Airglide Phase 1 synthetic routing benchmark.")
    parser.add_argument("--out", type=Path, required=True, help="Destination path for sanitized JSON report.")
    parser.add_argument("--cold-rounds", type=int, default=10, help="Cold rounds (re.purge before each round).")
    parser.add_argument("--warmup-rounds", type=int, default=5, help="Warmup rounds before warm measurement.")
    parser.add_argument("--warm-rounds", type=int, default=30, help="Repeated warm rounds for P50/P95.")
    parser.add_argument(
        "--fail-on-error",
        action="store_true",
        help="Return exit code 1 if any corpus case fails its expectation.",
    )
    args = parser.parse_args(argv)

    with _pin_windows_host_stack():
        report = run_benchmark(
            cold_rounds=args.cold_rounds,
            warmup_rounds=args.warmup_rounds,
            warm_rounds=args.warm_rounds,
            include_session=True,
        )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    summary = report["summary"]
    cold = report["latency"]["cold_routing_us"]["all"]
    warm = report["latency"]["warm_routing_us"]["all"]
    print(
        f"Airglide Phase 1: {summary['passed_cases']}/{summary['total_cases']} passed, "
        f"failed={summary['failed_cases']}, unexpected_local={summary['unexpected_local_routes']}, "
        f"gate_bypass={summary['gate_bypasses']}, provider_calls={summary['total_provider_calls']}"
    )
    print(
        f"Routing us (nearest-rank): cold P50={cold['p50']} P95={cold['p95']} (n={cold['samples']}) | "
        f"warm P50={warm['p50']} P95={warm['p95']} (n={warm['samples']})"
    )
    if args.fail_on_error and summary["failed_cases"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
