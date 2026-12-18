# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Airglide Phase 2: focused regression tests for pt-BR browser tab synonym ("guia").

On Windows in Brazilian Portuguese, Chrome and Microsoft Edge label browser tabs
as "guia" ("Nova guia", "Próxima guia", "Guia anterior"). On baseline d01d6a2:
- positive "guia" phrasings missed instant.py and fell through to the planner
  (1 provider call instead of 0);
- "abra a guia" / "abra guia" falsely matched `open "guia"` because `_PT_NOT_A_NAME`
  listed only `{"aba", "janela"}`.

Reuses the existing router (`freefall.instant`), `Hub`/`Session`/`WireGate`
session runner (`test_airglide_phase1_bench.run_case_via_session`), and fakes.
Zero live providers, zero physical input, zero microphone or capture.
"""

from __future__ import annotations

import asyncio

import pytest

from brain_host import as_brain_host
from freefall import instant
from freefall.config import Config
from test_airglide_phase1_bench import CASES, run_case_via_session


def _case(case_id: str, text: str, *, app: str | None, category: str, **overrides) -> dict:
    base = dict(
        CASES[0],
        id=case_id,
        lang="pt-BR",
        category=category,
        text=text,
        app=app,
        target_app=None,
        exact_label_click=False,
        last_scroll_age_s=None,
        pointer=None,
        elements=None,
        truncated=False,
    )
    base.update(overrides)
    return base


PHASE2_SESSION_CASES: list[dict] = [
    # Positives (red on base d01d6a2: base sends to planner with 1 provider call)
    _case(
        "pt_p2_new_tab_guia",
        "nova guia",
        app="chrome.exe",
        category="supported_shortcut",
        expected_route="instant",
        expected_provider_calls=0,
        expected_gate_invoked=True,
        expected_gate_outcome="allow",
        expected_confirm_requested=False,
        expected_target="press control+t",
        expected_dispatched=True,
        expected_error_code=None,
    ),
    _case(
        "pt_p2_open_new_tab_guia",
        "abra uma nova guia",
        app="msedge.exe",
        category="supported_shortcut",
        expected_route="instant",
        expected_provider_calls=0,
        expected_gate_invoked=True,
        expected_gate_outcome="allow",
        expected_confirm_requested=False,
        expected_target="press control+t",
        expected_dispatched=True,
        expected_error_code=None,
    ),
    _case(
        "pt_p2_next_tab_guia",
        "próxima guia",
        app="chrome.exe",
        category="supported_command",
        expected_route="instant",
        expected_provider_calls=0,
        expected_gate_invoked=True,
        expected_gate_outcome="allow",
        expected_confirm_requested=False,
        expected_target="press control+tab",
        expected_dispatched=True,
        expected_error_code=None,
    ),
    _case(
        "pt_p2_prev_tab_guia",
        "vá para a guia anterior",
        app="msedge.exe",
        category="supported_command",
        expected_route="instant",
        expected_provider_calls=0,
        expected_gate_invoked=True,
        expected_gate_outcome="allow",
        expected_confirm_requested=False,
        expected_target="press control+shift+tab",
        expected_dispatched=True,
        expected_error_code=None,
    ),
    # Negative false-positive fix (red on base d01d6a2: base matched `open "guia"`)
    _case(
        "pt_p2_open_bare_guia_fallback",
        "abra a guia",
        app="chrome.exe",
        category="unsupported_task",
        expected_route="planner",
        expected_provider_calls=1,
        expected_gate_invoked=False,
        expected_gate_outcome="planner_noop",
        expected_confirm_requested=False,
        expected_target=None,
        expected_dispatched=False,
        expected_error_code=None,
    ),
    # Negatives that must remain on the planner path (BROWSER_ONLY, negation, compound)
    _case(
        "pt_p2_new_tab_guia_in_notepad",
        "nova guia",
        app="notepad.exe",
        category="browser_only_negative",
        expected_route="planner",
        expected_provider_calls=1,
        expected_gate_invoked=False,
        expected_gate_outcome="planner_noop",
        expected_confirm_requested=False,
        expected_target=None,
        expected_dispatched=False,
        expected_error_code=None,
    ),
    _case(
        "pt_p2_open_new_tab_guia_unknown_app",
        "abra uma nova guia",
        app=None,
        category="browser_only_negative",
        expected_route="planner",
        expected_provider_calls=1,
        expected_gate_invoked=False,
        expected_gate_outcome="planner_noop",
        expected_confirm_requested=False,
        expected_target=None,
        expected_dispatched=False,
        expected_error_code=None,
    ),
    _case(
        "pt_p2_neg_new_tab_guia",
        "não abra uma nova guia",
        app="chrome.exe",
        category="negation",
        expected_route="planner",
        expected_provider_calls=1,
        expected_gate_invoked=False,
        expected_gate_outcome="planner_noop",
        expected_confirm_requested=False,
        expected_target=None,
        expected_dispatched=False,
        expected_error_code=None,
    ),
    _case(
        "pt_p2_compound_new_tab_guia",
        "abra uma nova guia com o gmail",
        app="chrome.exe",
        category="unsupported_task",
        expected_route="planner",
        expected_provider_calls=1,
        expected_gate_invoked=False,
        expected_gate_outcome="planner_noop",
        expected_confirm_requested=False,
        expected_target=None,
        expected_dispatched=False,
        expected_error_code=None,
    ),
]


@pytest.mark.parametrize(
    "text, english",
    [
        ("nova guia", "new tab"),
        ("abra uma nova guia", "new tab"),
        ("abrir nova guia", "new tab"),
        ("por favor, abra uma nova guia", "new tab"),
        ("próxima guia", "next tab"),
        ("guia seguinte", "next tab"),
        ("ir para a próxima guia", "next tab"),
        ("guia anterior", "previous tab"),
        ("vá para a guia anterior", "previous tab"),
    ],
)
def test_pt_guia_matches_like_english_in_browser(text, english):
    pt_win = instant.match(text, platform="windows", app="chrome.exe")
    en_win = instant.match(english, platform="windows", app="chrome.exe")
    assert pt_win is not None and pt_win == en_win

    pt_mac = instant.match(text, platform="macos", app="Safari")
    en_mac = instant.match(english, platform="macos", app="Safari")
    assert pt_mac is not None and pt_mac == en_mac


@pytest.mark.parametrize("app", ["notepad.exe", "code.exe", None])
@pytest.mark.parametrize("text", ["nova guia", "abra uma nova guia", "abrir nova guia"])
def test_pt_new_tab_guia_stays_browser_only(app, text):
    assert instant.match(text, platform="windows", app=app) is None


@pytest.mark.parametrize(
    "text",
    [
        "abra a guia",
        "abra guia",
        "abra a guia no Chrome",
        "não abra uma nova guia",
        "não vá para a próxima guia",
        "abra uma nova guia com o gmail",
        "nova guia com gmail",
        "próxima guia e feche",
        '"nova guia"',
    ],
)
def test_pt_guia_negatives_go_to_model(text):
    for app in ("chrome.exe", "explorer.exe", None):
        assert instant.match(text, platform="windows", app=app) is None, (text, app)


def test_exact_label_click_default_remains_disabled():
    assert Config().instant["exact_label_click"] is False


@pytest.mark.parametrize("case", PHASE2_SESSION_CASES, ids=[c["id"] for c in PHASE2_SESSION_CASES])
def test_phase2_session_routing_and_gate(monkeypatch, case):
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
