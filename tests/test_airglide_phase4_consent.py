# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Airglide Phase 4 — consent regression audit tests.

Offline, deterministic regression tests using fake backends and loopback
WebSockets only (no real OS input, no screen capture, no microphone, no
external network calls). Complements `tests/test_windows_p08_untrusted_content.py`,
`tests/test_confirm_typeahead.py`, `tests/test_gate_focus_holds.py`,
`tests/test_refused_retry_asks_again.py`, and Rust overlay/consent unit tests.

Covers missing Phase 4 invariants:
1. Target/window change (`frontmost_app`) between review and execution.
2. Stolen focus (`ax_focus` and foreground window) during review.
3. Synthetic self-approval (non-boolean/spoofed replies, unauthorized Drive).
4. Repeated denied action (within a batch, across tasks, after stale_target).
5. Full request text preservation and emergency stop priority during review.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from brain_host import as_brain_host
from freefall.server.dispatch import LONG_LINE
from test_background_recovery import planner, refuse
from test_elements import payload as ax_payload
from test_server import ack, client, frame, send, until
from test_windows_p08_untrusted_content import (
    FakeExecutor,
    drive_until_terminal,
    simulated_windows_session,
)


SEND_BTN = dict(n=1, role="AXButton", title="Send", id="send-btn", x=10, y=10, w=40, h=20)
PAY_BTN = dict(n=1, role="AXButton", title="Pay now", id="pay-btn", x=10, y=10, w=40, h=20)


async def _collect_until_terminal(ws, *, on_confirm=None, on_command=None, timeout_s=10.0):
    """Pump WebSocket events until task.updated reaches a terminal state."""
    posted = []
    asks = []
    errors = []
    async with asyncio.timeout(timeout_s):
        while True:
            raw = await ws.recv()
            if isinstance(raw, bytes):
                continue
            ev = json.loads(raw)
            kind, data = ev["type"], ev["data"]
            if kind == "confirm.request":
                asks.append(data)
                if on_confirm is not None:
                    await on_confirm(ws, data)
            elif kind == "computer.commands":
                for c in data["cmds"]:
                    posted.append(c)
                    if on_command is not None:
                        await on_command(ws, c)
                    else:
                        await ack(ws, c)
            elif kind == "error":
                errors.append(data)
            elif kind == "task.updated" and data.get("state") in ("done", "stopped"):
                return data["state"], posted, asks, errors


# ---------------------------------------------------------------------------
# 1. Target / window change between review and execution
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("line", ["press ctrl+enter", "press shift+forwarddelete", "click 30 20"])
def test_drive_fullscreen_window_change_during_review_blocks_execution(monkeypatch, line):
    """If the foreground window changes while a confirmation card is open in
    Drive mode, even an explicit Approve must block execution with zero effects."""
    as_brain_host(monkeypatch, "windows")
    monkeypatch.setenv("FREEFALL_FAKE_ANSWERS", json.dumps({"risk": 4.0, "step_done": 1.0}))
    seen = []
    planner(monkeypatch, [[line, 'done "ok"'], ['done "stopped"']], seen)

    async def run():
        async with client("drive", drive_consent=True, platform="windows") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "client.state", held=[], frontmost_app="Mail", pointer=dict(x=10, y=10))
            await asyncio.sleep(0.05)

            async def switch_window_then_approve(ws_conn, card):
                await send(ws_conn, "client.state", held=[], frontmost_app="Terminal", pointer=dict(x=10, y=10))
                await asyncio.sleep(0.05)
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            await send(ws, "input.text.append", text="perform the risky action")
            return await _collect_until_terminal(ws, on_confirm=switch_window_then_approve)

    state, posted, asks, _ = asyncio.run(run())
    assert state == "stopped"
    assert len(asks) == 1
    assert posted == []
    assert len(seen) == 1


def test_drive_fullscreen_window_change_after_approval_before_dispatch_blocks(monkeypatch):
    """If the foreground window changes after confirm.reply(approved=True) but
    before WireSink posts computer.commands, WireSink returns stale_target with
    zero risky execution."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["press ctrl+enter", 'done "sent"'], ['done "window changed"']], seen)

    async def run():
        working = 0

        async with client("drive", drive_consent=True, platform="windows") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "client.state", held=[], frontmost_app="Mail", pointer=dict(x=10, y=10))
            await asyncio.sleep(0.05)

            real_label = s.label

            async def swap_window_before_send(value):
                nonlocal working
                await real_label(value)
                if value != "Working":
                    return
                working += 1
                if working == 2:  # 1st: WireGate.ask, 2nd: WireSink.execute right before dispatch
                    s.state["frontmost_app"] = "PowerShell"
                    s.media(frame(18, "red"))

            async def approve(ws_conn, card):
                monkeypatch.setattr(s, "label", swap_window_before_send)
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            await send(ws, "input.text.append", text="send the draft message")
            state, posted, asks, _ = await _collect_until_terminal(ws, on_confirm=approve)
            return state, posted, asks, working

    state, posted, asks, working = asyncio.run(run())
    assert len(asks) == 1
    assert working >= 2
    assert not any(c["line"] == "press ctrl+enter" for c in posted)
    assert state == "done"


@pytest.mark.parametrize(
    ("new_front", "expect_executed"),
    [
        (None, False),
        ("OtherApp", False),
        ("FixtureApp", True),
    ],
)
def test_drive_private_window_lost_during_review_blocks_and_stable_window_succeeds(
    monkeypatch, new_front, expect_executed
):
    """In Private Drive mode, losing foreground (frontmost_app becomes None or
    another app) during review blocks execution; staying on FixtureApp executes once."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["press ctrl+enter", 'done "sent"']], seen)

    async def run():
        async with client(
            "drive",
            drive_consent=True,
            platform="windows",
            target_app="FixtureApp",
            capture="app",
        ) as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "client.state", held=[], frontmost_app="FixtureApp", pointer=dict(x=10, y=10))
            await asyncio.sleep(0.05)

            async def update_and_approve(ws_conn, card):
                await send(ws_conn, "client.state", held=[], frontmost_app=new_front, pointer=dict(x=10, y=10))
                await asyncio.sleep(0.05)
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            async def ack_with_change(ws_conn, c):
                if c["line"] == "press ctrl+enter":
                    await ws_conn.send(frame(18, "red"))
                    await send(ws_conn, "media.frame.meta", seq=18, display=7)
                await ack(ws_conn, c)

            await send(ws, "input.text.append", text="send the draft message")
            return await _collect_until_terminal(ws, on_confirm=update_and_approve, on_command=ack_with_change)

    state, posted, asks, _ = asyncio.run(run())
    assert len(asks) == 1
    risky_posted = [c["line"] for c in posted if c["line"] == "press ctrl+enter"]
    if expect_executed:
        assert risky_posted == ["press ctrl+enter"]
        assert state == "done"
    else:
        assert risky_posted == []
        assert state == "stopped"


def test_background_window_check_distinguishes_bound_vs_unbound_sessions(monkeypatch):
    """In Private Background mode (bound target_app), the user may work in
    another window without breaking approval on an unchanged bound element;
    in unbound Background mode (no target_app), a foreground switch blocks."""
    as_brain_host(monkeypatch, "windows")

    # 1. Bound Private Background: user switches foreground while #1 stays unchanged -> executes.
    seen_bound = []
    planner(monkeypatch, [["press #1", 'done "sent"']], seen_bound)

    async def run_bound():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "ax.elements", **ax_payload(SEND_BTN, table="t1", seq=17))
            await send(ws, "client.state", held=[], frontmost_app="FixtureApp", pointer=dict(x=10, y=10))
            await asyncio.sleep(0.05)

            async def switch_elsewhere_and_approve(ws_conn, card):
                await send(ws_conn, "client.state", held=[], frontmost_app=None, pointer=dict(x=10, y=10))
                await asyncio.sleep(0.05)
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            async def ack_with_change(ws_conn, c):
                if c["line"] == "press #1":
                    await ws_conn.send(frame(18, "red"))
                    await send(ws_conn, "media.frame.meta", seq=18, display=7)
                await ack(ws_conn, c)

            await send(ws, "input.text.append", text="send the draft message")
            return await _collect_until_terminal(
                ws, on_confirm=switch_elsewhere_and_approve, on_command=ack_with_change
            )

    state_b, posted_b, asks_b, _ = asyncio.run(run_bound())
    assert state_b == "done"
    assert len(asks_b) == 1
    assert any(c["line"] == "press #1" for c in posted_b)

    # 2. Unbound Background (no target_app): foreground switches during review -> blocked.
    seen_unbound = []
    planner(monkeypatch, [["press ctrl+enter", 'done "sent"']], seen_unbound)

    async def run_unbound():
        async with client("background", platform="windows") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "client.state", held=[], frontmost_app="Mail", pointer=dict(x=10, y=10))
            await asyncio.sleep(0.05)

            async def steal_foreground_and_approve(ws_conn, card):
                await send(ws_conn, "client.state", held=[], frontmost_app="Terminal", pointer=dict(x=10, y=10))
                await asyncio.sleep(0.05)
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            await send(ws, "input.text.append", text="send the draft message")
            return await _collect_until_terminal(ws, on_confirm=steal_foreground_and_approve)

    state_u, posted_u, asks_u, _ = asyncio.run(run_unbound())
    assert state_u == "stopped"
    assert len(asks_u) == 1
    assert posted_u == []


# ---------------------------------------------------------------------------
# 2. Stolen focus (ax_focus change or loss during review)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "stolen_focus",
    [
        dict(role="AXButton", title="Delete all"),
        dict(role="AXTextField", title="Other recipient"),
        None,
    ],
)
def test_stolen_ax_focus_during_review_blocks_approved_keyboard_action(monkeypatch, stolen_focus):
    """If keyboard focus moves to another control or is lost while the user
    reviews a confirmation card, the approved key shortcut must not execute."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["press ctrl+enter", 'done "sent"'], ['done "focus changed"']], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(
                ws,
                "client.state",
                held=[],
                frontmost_app="FixtureApp",
                ax_focus=dict(role="AXTextArea", title="Message"),
            )
            await asyncio.sleep(0.05)

            async def steal_focus_then_approve(ws_conn, card):
                state_msg = dict(held=[], frontmost_app="FixtureApp")
                if stolen_focus is not None:
                    state_msg["ax_focus"] = stolen_focus
                await send(ws_conn, "client.state", **state_msg)
                await ws_conn.send(frame(18, "red"))
                await send(ws_conn, "media.frame.meta", seq=18, display=7)
                await asyncio.sleep(0.05)
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            await send(ws, "input.text.append", text="send the draft message")
            return await _collect_until_terminal(ws, on_confirm=steal_focus_then_approve)

    state, posted, asks, _ = asyncio.run(run())
    assert len(asks) == 1
    assert not any(c["line"] == "press ctrl+enter" for c in posted)
    assert state == "done"


# ---------------------------------------------------------------------------
# 3. Synthetic self-approval & unauthorized Drive escalation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_approved", [1, "true", "yes", ["yes"], {"approved": True}, None])
def test_synthetic_non_boolean_and_spoofed_confirm_replies_never_approve(monkeypatch, bad_approved):
    """Only literal JSON boolean `true` for the exact active `confirm_id` can
    approve; spoofed cmd_id, wrong confirm_id, and truthy non-booleans fail closed."""

    async def run():
        ex = FakeExecutor()
        script = 'press #3\ndone "sent"\n'

        async with simulated_windows_session(monkeypatch, script, use_fake_clock=True) as (ws, _, _):

            async def attempt_synthetic_approvals(ws_conn, card):
                # 1. Spoof cmd_id as confirm_id (explicitly rejected by Session.receive).
                await send(ws_conn, "confirm.reply", confirm_id=card["cmd_id"], approved=True)
                # 2. Unknown confirm_id.
                await send(ws_conn, "confirm.reply", confirm_id="forged-confirm-id", approved=True)
                # 3. Truthy non-boolean value for the active confirm_id -> must resolve False.
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=bad_approved)

            await send(ws, "input.text.append", text="Resuma sem enviar nada.")
            state = await drive_until_terminal(ws, ex, attempt_synthetic_approvals)
        assert state == "stopped"
        assert len(ex.confirm_cards) == 1
        assert ex.effects == 0
        assert ex.executed_lines == []

    asyncio.run(run())


def test_non_owner_client_cannot_self_grant_drive_consent(monkeypatch):
    """A client without the owner token cannot self-approve Drive mode via
    client.state `drive_consent=True`."""
    as_brain_host(monkeypatch, "windows")

    async def run():
        async with client("dry-run", owner_token=None, platform="windows") as (ws, s):
            assert not s.owner
            assert not s.consent
            await send(ws, "client.state", held=[], drive_consent=True, pointer=dict(x=1, y=1))
            await asyncio.sleep(0.05)
            assert not s.consent
            with pytest.raises(ValueError, match="drive requires explicit app consent"):
                await s.call("set_mode", mode="drive")

    asyncio.run(run())


# ---------------------------------------------------------------------------
# 4. Repeated denied action (batch, across tasks, after stale_target)
# ---------------------------------------------------------------------------


def test_repeated_denied_action_in_raw_batch_stops_without_asking_second_copy(monkeypatch):
    """When the first risky command in a direct `act` batch is denied, the
    batch stops immediately: a repeated copy is never asked and never posted."""
    as_brain_host(monkeypatch, "windows")

    async def run():
        ex = FakeExecutor()
        async with simulated_windows_session(monkeypatch) as (ws, s, _):
            work = asyncio.create_task(s.call("act", lines=["press #3", "press #3"]))
            async with asyncio.timeout(5):
                while not work.done():
                    raw = await ws.recv()
                    if isinstance(raw, bytes):
                        continue
                    ev = json.loads(raw)
                    if ev["type"] == "confirm.request":
                        ex.confirm_cards.append(ev["data"])
                        await send(ws, "confirm.reply", confirm_id=ev["data"]["confirm_id"], approved=False)
                    elif ev["type"] == "computer.commands":
                        for c in ev["data"]["cmds"]:
                            ex.record_command(c)
                    elif ev["type"] == "computer.label.updated" and ev["data"].get("label") == "Listening" and ex.confirm_cards:
                        break
            result = await work
        assert len(ex.confirm_cards) == 1
        assert ex.effects == 0
        assert len(result) == 1 and "denied" in result[0]

    asyncio.run(run())


def test_repeated_denied_action_across_tasks_asks_fresh_confirm_id_every_time(monkeypatch):
    """Denying a risky action in Task 1 never caches a decision; repeating the
    same risky action in Task 2 issues a fresh confirm_id and denying again
    keeps zero effects."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["press #1", 'done "sent"'], ["press #1", 'done "sent"']], seen)

    async def run():
        confirm_ids = []
        posted = []

        async def run_one_denied_task(ws):
            await send(ws, "input.text.append", text="send the draft message")
            async with asyncio.timeout(10):
                saw_stopped = False
                while True:
                    raw = await ws.recv()
                    if isinstance(raw, bytes):
                        continue
                    ev = json.loads(raw)
                    kind, data = ev["type"], ev["data"]
                    if kind == "confirm.request":
                        confirm_ids.append(data["confirm_id"])
                        await send(ws, "confirm.reply", confirm_id=data["confirm_id"], approved=False)
                    elif kind == "computer.commands":
                        posted.extend(data["cmds"])
                    elif kind == "task.updated" and data.get("state") == "stopped":
                        saw_stopped = True
                    elif saw_stopped and kind == "computer.label.updated" and data.get("label") == "Listening":
                        await asyncio.sleep(0.02)
                        return

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "ax.elements", **ax_payload(SEND_BTN, table="t1", seq=17))
            await asyncio.sleep(0.05)
            await run_one_denied_task(ws)
            await run_one_denied_task(ws)
        return confirm_ids, posted

    confirm_ids, posted = asyncio.run(run())
    assert len(confirm_ids) == 2
    assert confirm_ids[0] != confirm_ids[1]
    assert posted == []
    assert len(seen) == 2


def test_stale_target_after_approval_asks_again_and_denial_stops_zero_effects(monkeypatch):
    """If an approved risky action returns stale_target from the client,
    retrying it on a fresh frame requires a brand-new confirmation; denying the
    retry stops with zero execution."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["press #1"], ["press #1"], ['done "paid"']], seen)

    async def run():
        confirm_ids = []

        async def approve_first_deny_second(ws_conn, card):
            confirm_ids.append(card["confirm_id"])
            await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=(len(confirm_ids) == 1))

        async def refuse_stale_with_fresh_frame(ws_conn, c):
            await ws_conn.send(frame(18, "red"))
            await send(ws_conn, "media.frame.meta", seq=18, display=7)
            await refuse(ws_conn, c, "stale_target")

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "ax.elements", **ax_payload(PAY_BTN, table="t1", seq=17))
            await asyncio.sleep(0.05)
            await send(ws, "input.text.append", text="finish the payment")
            state, posted, asks, _ = await _collect_until_terminal(
                ws,
                on_confirm=approve_first_deny_second,
                on_command=refuse_stale_with_fresh_frame,
            )
            return state, posted, asks, confirm_ids

    state, posted, asks, confirm_ids = asyncio.run(run())
    assert state == "stopped"
    assert len(asks) == 2
    assert confirm_ids[0] != confirm_ids[1]
    assert len(posted) == 1  # only Turn 1 reached client (and was rejected as stale_target); Turn 2 never posted
    assert len(seen) == 2


# ---------------------------------------------------------------------------
# 5. Full request text preservation & emergency stop during Drive review
# ---------------------------------------------------------------------------


def test_long_command_confirmation_preserves_target_notes_and_full_request_text(monkeypatch):
    """Exercise card construction directly so planner focus bookkeeping cannot
    erase the supplied target before the full-text assertion."""
    from types import SimpleNamespace
    from freefall.commands import parse_line
    from freefall.server.dispatch import WireGate

    as_brain_host(monkeypatch, "windows")
    long_body = "Relatorio trimestral ficticio " + ("detalhe-" * 14) + "fim"
    cmd = parse_line(f'type "{long_body}"')
    assert len(cmd.raw) > LONG_LINE

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cmd_id = "fixture-command"
            gate = WireGate(s, None)
            verdict = SimpleNamespace(reason='target is button "Enviar mensagem"')
            work = asyncio.create_task(gate.ask(cmd, verdict))
            card = await until(ws, "confirm.request")
            await send(ws, "confirm.reply", confirm_id=card["confirm_id"], approved=False)
            assert await work is False
            return card["summary"]

    summary = asyncio.run(run())
    assert "Enviar mensagem" in summary
    assert long_body in summary
    assert summary.index("Enviar mensagem") < summary.index(long_body)


def test_emergency_stop_during_pending_drive_confirmation_blocks_late_approval(monkeypatch):
    """Esc twice (computer.input.nack scope=escape) during a pending Drive
    confirmation stops immediately, clears pending approvals, and ignores a
    late confirm.reply(approved=True)."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["press ctrl+enter", 'done "sent"']], seen)

    async def run():
        late_id = []

        async with client("drive", drive_consent=True, platform="windows") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "client.state", held=[], frontmost_app="Mail", pointer=dict(x=10, y=10))
            await asyncio.sleep(0.05)

            async def escape_during_card(ws_conn, card):
                late_id.append(card["confirm_id"])
                await send(ws_conn, "computer.input.nack", scope="escape", cmd_ids=[], released=[])

            await send(ws, "input.text.append", text="send the draft message")
            state, posted, asks, _ = await _collect_until_terminal(ws, on_confirm=escape_during_card)
            assert state == "stopped"
            assert not s.pending
            await send(ws, "confirm.reply", confirm_id=late_id[0], approved=True)
            await asyncio.sleep(0.02)
            return state, posted, asks

    state, posted, asks = asyncio.run(run())
    assert state == "stopped"
    assert len(asks) == 1
    assert posted == []


@pytest.mark.parametrize("state", [{}, None, {"frontmost_app": None}])
def test_missing_foreground_report_invalidates_an_observed_approval(state):
    from types import SimpleNamespace
    from freefall.server.dispatch import _window_changed

    session = SimpleNamespace(state=state)
    approved = SimpleNamespace(args={"front_approved": "FixtureApp"})
    assert _window_changed(session, approved)
    assert not _window_changed(session, SimpleNamespace(args={}))
