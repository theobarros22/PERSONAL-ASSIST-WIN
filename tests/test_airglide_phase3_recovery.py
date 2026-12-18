# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Airglide Phase 3 — safe recovery delta regression tests.

Covers the Phase 3 outcome table (success, cancellation, refusal, timeout,
target change, retryable failure) using fake backends and local loopback
WebSockets only: no real input injection, screen capture, microphone or
external network calls.
"""

from __future__ import annotations

import asyncio
import json
import time

import pytest

from brain_host import as_brain_host
from freefall.act.executor import ExecResult
from freefall.decide.fake import FakeDecider
from freefall.server import dispatch as dispatch_mod
from freefall.server.dispatch import MAX_RECOVERIES, recoverable
from test_background_recovery import planner, refuse
from test_brain import _live
from test_elements import payload as ax_payload
from test_server import ack, client, frame, send, until


NEXT_BTN = dict(n=1, role="AXButton", title="Next", id="next-btn", x=10, y=10, w=40, h=20)
PAY_BTN = dict(n=1, role="AXButton", title="Pay now", id="pay-btn", x=10, y=10, w=40, h=20)
SEND_BTN = dict(n=1, role="AXButton", title="Send", id="send-btn", x=10, y=10, w=40, h=20)
DELETE_BTN = dict(n=1, role="AXButton", title="Delete selected", id="del-btn", x=10, y=10, w=40, h=20)
SAFE_FIELD = dict(n=2, role="AXSearchField", title="Search", id="search-box", x=60, y=10, w=50, h=20)


async def _collect_until_terminal(ws, *, on_confirm=None, on_command=None, timeout_s=10.0):
    """Read WebSocket events until task.updated reaches a terminal state."""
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
# 1. Target change — bounded retries, fresh observation, fresh evaluation/consent
# ---------------------------------------------------------------------------


def test_stale_target_retries_are_bounded_by_max_recoveries(monkeypatch):
    """Continuous target changes must stop after MAX_RECOVERIES instead of
    looping until max_turns."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["click 10 10"]] * 8, seen)

    async def run():
        seq = 17
        colors = ["red", "blue"]

        async def stale_with_fresh_frame(ws, c):
            nonlocal seq
            seq += 1
            await ws.send(frame(seq, colors[seq % 2]))
            await send(ws, "media.frame.meta", seq=seq, display=7)
            await refuse(ws, c, "stale_target")

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            s.cfg.max_turns = 8
            await send(ws, "input.text.append", text="click the moving target")
            return await _collect_until_terminal(ws, on_command=stale_with_fresh_frame)

    state, posted, _, _ = asyncio.run(run())
    assert state == "stopped"
    assert len(seen) == MAX_RECOVERIES + 1
    assert len(posted) == MAX_RECOVERIES + 1


def test_mixed_recoverable_and_stale_target_share_recovery_budget(monkeypatch):
    """A stale_target after MAX_RECOVERIES pre-post refusals must stop rather
    than opening an extra unbounded retry loop."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["click 10 10"], ["click 20 20"], ["click 30 30"], ["click 40 40"]], seen)

    async def run():
        step = 0

        async def respond(ws, c):
            nonlocal step
            step += 1
            if step == 1:
                await refuse(ws, c, "no_target_app")
                await ws.send(frame(18))
            elif step == 2:
                await refuse(ws, c, "element_disabled")
                await ws.send(frame(19))
            else:
                await ws.send(frame(20, "red"))
                await send(ws, "media.frame.meta", seq=20, display=7)
                await refuse(ws, c, "stale_target")

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            s.cfg.max_turns = 8
            await send(ws, "input.text.append", text="finish the step")
            return await _collect_until_terminal(ws, on_command=respond)

    state, _, _, _ = asyncio.run(run())
    assert state == "stopped"
    assert len(seen) == MAX_RECOVERIES + 1


def test_unapproved_pixel_click_blocks_when_target_changes_to_risky_button_within_stale_window(monkeypatch):
    """A pixel click allowed on a safe button ('Next') must NOT execute if the
    element table swaps a risky button ('Pay now') under those coordinates
    before dispatch — even within the 1.5s stale window. Fresh evaluation and
    explicit consent are required on the new frame."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["click 30 20", 'done "ok"'], ["click 30 20", 'done "ok"']], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "ax.elements", **ax_payload(NEXT_BTN, table="t1", seq=17))
            await asyncio.sleep(0.05)

            real_label = s.label
            swapped = False

            async def swap_target_before_send(value):
                nonlocal swapped
                await real_label(value)
                if value == "Working" and not swapped:
                    swapped = True
                    s.media(frame(18, "red"))
                    s.elements.receive(ax_payload(PAY_BTN, table="t2", seq=18))

            s.label = swap_target_before_send

            async def decline(ws_conn, card):
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=False)

            await send(ws, "input.text.append", text="advance to next step")
            return await _collect_until_terminal(ws, on_confirm=decline)

    state, posted, asks, _ = asyncio.run(run())
    assert state == "stopped"
    assert posted == []
    assert len(asks) == 1
    assert "pay now" in asks[0]["summary"].lower()
    assert len(seen) == 2


def test_unapproved_focus_key_blocks_when_focus_shifts_to_risky_button_before_send(monkeypatch):
    """An unapproved `press return` allowed while focus is in a search field
    must NOT execute if focus moves onto a risky 'Send' button before dispatch.
    It must replan on a fresh observation and ask for consent."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["press return", 'done "ok"'], ["press return", 'done "ok"']], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(
                ws,
                "client.state",
                held=[],
                frontmost_app="FixtureApp",
                ax_focus=dict(role="AXSearchField", title="Search"),
            )
            await asyncio.sleep(0.05)

            real_label = s.label
            shifted = False

            async def shift_focus_before_send(value):
                nonlocal shifted
                await real_label(value)
                if value == "Working" and not shifted:
                    shifted = True
                    s.state["ax_focus"] = dict(role="AXButton", title="Send")
                    s.media(frame(18, "red"))

            s.label = shift_focus_before_send

            async def decline(ws_conn, card):
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=False)

            await send(ws, "input.text.append", text="submit the search query")
            return await _collect_until_terminal(ws, on_confirm=decline)

    state, posted, asks, _ = asyncio.run(run())
    assert state == "stopped"
    assert posted == []
    assert len(asks) == 1
    assert "press return" in asks[0]["summary"].lower()
    assert len(seen) == 2


def test_target_change_without_fresh_frame_fails_closed(monkeypatch):
    """Permitted stale_target recovery requires a fresh observation (seq > old).
    If no fresh frame arrives, the task stops without retrying on the stale frame."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["click 10 10"], ["click 10 10"]], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            real_wait_for = s.ring.wait_for

            async def bounded_wait_for(predicate, timeout, poll=None):
                return await real_wait_for(predicate, min(timeout, 0.05), poll=poll)

            s.ring.wait_for = bounded_wait_for

            async def stale_no_frame(ws_conn, c):
                await refuse(ws_conn, c, "stale_target")

            await send(ws, "input.text.append", text="click button")
            return await _collect_until_terminal(ws, on_command=stale_no_frame)

    state, posted, _, errors = asyncio.run(run())
    assert state == "stopped"
    assert len(seen) == 1
    assert len(posted) == 1
    assert any("no fresh frame" in e["message"].lower() for e in errors)


@pytest.mark.parametrize("error_code", ["stale_target", "element_disabled"])
def test_reused_frame_does_not_satisfy_fresh_observation_for_recovery(monkeypatch, error_code):
    """A reused heartbeat frame (capture.origin reused=True) advances seq but
    is NOT a fresh observation and must not authorize recovery."""
    as_brain_host(monkeypatch, "windows")
    monkeypatch.setattr(dispatch_mod, "STALE_FRAME_TIMEOUT_S", 0.08, raising=False)
    seen = []
    planner(monkeypatch, [["click 10 10"], ["click 20 20"]], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            s.capabilities.add("capture.origin")
            s._capture_generation = 1

            async def refuse_with_reused_frame(ws_conn, c):
                await ws_conn.send(frame(18, "white"))
                await send(ws_conn, "media.frame.meta", seq=18, display=7, generation=1, reused=True)
                await refuse(ws_conn, c, error_code)

            await send(ws, "input.text.append", text="click once")
            return await _collect_until_terminal(ws, on_command=refuse_with_reused_frame)

    state, posted, _, errors = asyncio.run(run())
    assert state == "stopped"
    assert len(seen) == 1
    assert len(posted) == 1
    assert any("no fresh frame" in e["message"].lower() for e in errors)


def test_recoverable_refusal_without_fresh_frame_fails_closed(monkeypatch):
    """Pre-post RECOVERY_HINTS refusals also require a genuinely fresh
    observation before retrying on the next turn."""
    as_brain_host(monkeypatch, "windows")
    monkeypatch.setattr(dispatch_mod, "STALE_FRAME_TIMEOUT_S", 0.08, raising=False)
    seen = []
    planner(monkeypatch, [["click 10 10"], ["click 20 20"]], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"

            async def refuse_no_frame(ws_conn, c):
                await refuse(ws_conn, c, "element_disabled")

            await send(ws, "input.text.append", text="click once")
            return await _collect_until_terminal(ws, on_command=refuse_no_frame)

    state, posted, _, errors = asyncio.run(run())
    assert state == "stopped"
    assert len(seen) == 1
    assert len(posted) == 1
    assert any("no fresh frame" in e["message"].lower() for e in errors)


# ---------------------------------------------------------------------------
# 2. Timeout after dispatch & uncertain outcome on non-idempotent actions
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kind", "line"),
    [
        ("send", "press ctrl+enter"),
        ("pay", "press #1"),
        ("delete", "press shift+forwarddelete"),
    ],
)
def test_timeout_after_dispatch_marks_outcome_unknown_and_never_retries(monkeypatch, kind, line):
    """Timeout waiting for acknowledgement after dispatch is an UNKNOWN outcome.
    Non-idempotent send/pay/delete actions must stop immediately and never auto-repeat."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [[line, 'done "ok"'], [line, 'done "ok"'], [line, 'done "ok"']], seen)

    async def run():
        dispatched = []
        captured_brain = []

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "ax.elements", **ax_payload(PAY_BTN, table="t1", seq=17))
            await asyncio.sleep(0.05)

            real_brain = s.brain

            def record_brain(*args, **kwargs):
                b = real_brain(*args, **kwargs)
                captured_brain.append(b)
                return b

            s.brain = record_brain

            real_request = s.request

            async def timeout_on_command(key, req_kind, timeout, **data):
                if req_kind == "computer.commands":
                    dispatched.extend(c["line"] for c in data["cmds"])
                    return None  # exact Session.request return value on TimeoutError
                return await real_request(key, req_kind, timeout, **data)

            s.request = timeout_on_command

            async def approve(ws_conn, card):
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            await send(ws, "input.text.append", text=f"perform {kind}")
            state, _, asks, errors = await _collect_until_terminal(ws, on_confirm=approve)
            return state, dispatched, asks, errors, captured_brain[-1].timings

    state, dispatched, asks, errors, timings = asyncio.run(run())
    assert state == "stopped"
    assert len(asks) == 1
    assert dispatched == [line]
    assert len(seen) == 1
    assert timings and timings[0].extra.get("outcome") == "unknown"
    assert any("unknown" in e["message"].lower() for e in errors)


@pytest.mark.parametrize(
    ("kind", "line", "element"),
    [
        ("send", "press #1", SEND_BTN),
        ("pay", "press #1", PAY_BTN),
        ("delete", "press #1", DELETE_BTN),
        ("pixel_pay", "click 30 20", PAY_BTN),
    ],
)
def test_confirmed_non_idempotent_action_with_no_visible_change_ends_unverified_without_retry(
    monkeypatch, kind, line, element
):
    """When a user-confirmed send/pay/delete action already ran and no screen
    change arrives within app_response_timeout_s, the brain must NOT tell the
    planner it did not take effect or loop for a second turn."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [[line, 'done "completed"'], [line, 'done "completed"']], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            s.cfg.app_response_timeout_s = 0.01
            s.cfg.max_turns = 3
            await send(ws, "ax.elements", **ax_payload(element, table="t1", seq=17))
            await asyncio.sleep(0.05)

            async def approve(ws_conn, card):
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            await send(ws, "input.text.append", text=f"execute {kind}")
            return await _collect_until_terminal(ws, on_confirm=approve)

    state, posted, asks, errors = asyncio.run(run())
    assert state == "stopped"
    assert len(seen) == 1
    assert len(asks) == 1
    assert [c["line"] for c in posted if c["line"] == line] == [line]
    assert any(e["code"] == "unverified" for e in errors)


@pytest.mark.parametrize(
    ("kind", "line", "element"),
    [
        ("send_btn", "press #1", SEND_BTN),
        ("send_shortcut", "press ctrl+enter", SEND_BTN),
        ("pay_btn", "press #1", PAY_BTN),
        ("pay_pixel", "click 30 20", PAY_BTN),
        ("delete_btn", "press #1", DELETE_BTN),
        ("delete_shortcut", "press shift+forwarddelete", DELETE_BTN),
    ],
)
def test_confirmed_non_idempotent_action_without_done_and_no_visible_change_ends_unverified(
    monkeypatch, kind, line, element
):
    """A user-confirmed send/pay/delete in a turn WITHOUT `done` that produces
    no visible screen change must end unverified instead of auto-looping into
    another planner turn."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [[line], [line]], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            s.cfg.app_response_timeout_s = 0.01
            s.cfg.max_turns = 3
            await send(ws, "ax.elements", **ax_payload(element, table="t1", seq=17))
            await asyncio.sleep(0.05)

            async def approve(ws_conn, card):
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            await send(ws, "input.text.append", text=f"execute {kind} step")
            return await _collect_until_terminal(ws, on_confirm=approve)

    state, posted, asks, errors = asyncio.run(run())
    assert state == "stopped"
    assert len(seen) == 1
    assert len(asks) == 1
    assert [c["line"] for c in posted if c["line"] == line] == [line]
    assert any(e["code"] == "unverified" for e in errors)


@pytest.mark.parametrize(
    ("kind", "line", "element"),
    [
        ("send", "press #1", SEND_BTN),
        ("pay", "press #1", PAY_BTN),
        ("delete", "press #1", DELETE_BTN),
    ],
)
def test_confirmed_action_followed_by_safe_single_line_type_still_halts_unverified(
    monkeypatch, kind, line, element
):
    """A later safe single-line type in the same turn must not overwrite the
    pending confirmed non-idempotent effect and allow a second turn to repeat it."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [[line, 'type #2 "note"'], [line]], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            s.cfg.app_response_timeout_s = 0.01
            s.cfg.max_turns = 3
            await send(ws, "ax.elements", **ax_payload(element, SAFE_FIELD, table="t1", seq=17))
            await asyncio.sleep(0.05)

            async def approve(ws_conn, card):
                await send(ws_conn, "confirm.reply", confirm_id=card["confirm_id"], approved=True)

            await send(ws, "input.text.append", text=f"execute {kind} then note")
            return await _collect_until_terminal(ws, on_confirm=approve)

    state, posted, asks, errors = asyncio.run(run())
    assert state == "stopped"
    assert len(seen) == 1
    assert len(asks) == 1
    assert [c["line"] for c in posted] == [line, 'type #2 "note"']
    assert any(e["code"] == "unverified" for e in errors)


def test_confirmed_action_with_low_step_done_does_not_loop_to_repeat(monkeypatch):
    """A low step_done score after an already-executed user-confirmed delete
    must end unverified instead of continuing to another turn that repeats it."""
    as_brain_host(monkeypatch, "windows")
    decider = FakeDecider({"risk": 4, "step_done": 0.1})
    brain, provider, backend, _ = _live(
        ['press shift+forwarddelete\ndone "deleted"\n', 'press shift+forwarddelete\ndone "deleted"\n'],
        decider=decider,
        platform="windows",
        max_turns=3,
        early_done_threshold=None,
    )
    brain.gate.live = True
    asks = 0

    async def approve(cmd, verdict):
        nonlocal asks
        asks += 1
        return True

    brain.gate.confirm = approve
    result = asyncio.run(brain.run("delete the selected item"))
    assert result.status == "unverified"
    assert asks == 1
    assert len(provider.calls) == 1
    deletes = [e for e in backend.posted if e.kind == "key_down" and e.key == "forwarddelete"]
    assert len(deletes) == 1


# ---------------------------------------------------------------------------
# 3. Stop priority, cancellation, deadline bounds
# ---------------------------------------------------------------------------


def test_killswitch_during_interrupt_idle_wait_stops_without_starting_next_turn(monkeypatch):
    """If the kill switch triggers while waiting for user idle after an
    interrupt, the run must stop immediately without starting another planner turn."""
    as_brain_host(monkeypatch, "windows")
    brain, provider, backend, _ = _live(
        ["click 10 10\n", 'click 20 20\ndone "ok"\n'],
        platform="windows",
        max_turns=4,
        early_done_threshold=None,
    )
    real_exec = brain.executor.execute

    async def interrupt_after_first(cmd, frame_obj):
        res = await real_exec(cmd, frame_obj)
        if cmd.verb == "click":
            brain.interrupt("user mouse_move")
        return res

    brain.executor.execute = interrupt_after_first

    def idle_then_stop():
        brain.killswitch.trigger("Stop")
        return 0.0

    brain.user_idle = idle_then_stop
    result = asyncio.run(brain.run("click once"))
    assert result.status == "stopped"
    assert result.summary == "Stop"
    assert len(provider.calls) == 1


def test_stop_priority_skips_stale_target_fresh_frame_wait(monkeypatch):
    """When killswitch is already triggered on a stale_target error, dispatch
    must not block waiting for a fresh frame."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["click 10 10"], ['done "ok"']], seen)

    async def run():
        wait_calls = []
        executed = []
        armed = False

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            real_brain = s.brain

            def patched_brain(*args, **kwargs):
                b = real_brain(*args, **kwargs)

                async def stop_and_stale(cmd, frame_obj):
                    nonlocal armed
                    executed.append(cmd.raw)
                    armed = True
                    b.killswitch.trigger("Stop")
                    return ExecResult(cmd, error="stale_target")

                b.executor.execute = stop_and_stale
                return b

            s.brain = patched_brain
            real_wait_for = s.ring.wait_for

            async def record_wait_for(predicate, timeout, poll=None):
                if not armed:
                    return await real_wait_for(predicate, timeout, poll=poll)
                wait_calls.append(timeout)
                return None

            s.ring.wait_for = record_wait_for

            await send(ws, "input.text.append", text="click once")
            state, posted, _, errors = await _collect_until_terminal(ws)
            return state, posted, errors, wait_calls, executed

    state, posted, errors, wait_calls, executed = asyncio.run(run())
    assert state == "stopped"
    assert executed == ["click 10 10"]
    assert posted == []
    assert wait_calls == []
    assert len(seen) == 1
    assert any("stop" in e["message"].lower() for e in errors)


def test_stop_interrupts_in_progress_fresh_frame_wait(monkeypatch):
    """A stop arriving while recovery is actively waiting for a fresh frame
    must abort the wait promptly rather than waiting for STALE_FRAME_TIMEOUT_S."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["click 10 10"], ['done "ok"']], seen)

    async def run():
        waiting = asyncio.Event()
        holder = {}
        armed = False

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            real_brain = s.brain

            def capture_brain(*args, **kwargs):
                b = real_brain(*args, **kwargs)
                holder["brain"] = b
                return b

            s.brain = capture_brain
            real_wait_for = s.ring.wait_for

            async def watch_wait_for(predicate, timeout, poll=None):
                if armed:
                    waiting.set()
                return await real_wait_for(predicate, timeout, poll=poll)

            s.ring.wait_for = watch_wait_for

            async def stale_and_arm(ws_conn, c):
                nonlocal armed
                armed = True
                await refuse(ws_conn, c, "stale_target")

            async def trigger_stop_once_waiting():
                await asyncio.wait_for(waiting.wait(), timeout=2.0)
                holder["brain"].killswitch.trigger("Stop")

            await send(ws, "input.text.append", text="click once")
            t0 = time.monotonic()
            stopper = asyncio.create_task(trigger_stop_once_waiting())
            try:
                state, posted, _, errors = await _collect_until_terminal(ws, on_command=stale_and_arm)
                await stopper
            finally:
                if not stopper.done():
                    stopper.cancel()
            return state, posted, errors, time.monotonic() - t0

    state, posted, errors, elapsed = asyncio.run(run())
    assert state == "stopped"
    assert len(posted) == 1
    assert len(seen) == 1
    assert elapsed < 1.5
    assert any("stop" in e["message"].lower() for e in errors)


def test_deadline_bounds_interrupt_idle_wait(monkeypatch):
    """The run deadline (max_seconds) must bound the post-interrupt idle wait
    and end with status='timeout' without starting another turn."""
    as_brain_host(monkeypatch, "windows")
    brain, provider, _, _ = _live(
        ["click 10 10\n", 'done "ok"\n'],
        platform="windows",
        max_turns=4,
        max_seconds=0.05,
        early_done_threshold=None,
    )
    real_exec = brain.executor.execute

    async def interrupt_after_first(cmd, frame_obj):
        res = await real_exec(cmd, frame_obj)
        if cmd.verb == "click":
            brain.interrupt("user mouse_move")
        return res

    brain.executor.execute = interrupt_after_first
    checks = 0

    def idle():
        nonlocal checks
        checks += 1
        return 0.0 if checks <= 3 else 2.0

    brain.user_idle = idle
    result = asyncio.run(brain.run("click once"))
    assert result.status == "timeout"
    assert len(provider.calls) == 1


def test_outcome_cancellation_stops_immediately_and_requires_fresh_frame(monkeypatch):
    """Esc twice (computer.input.nack) cancels immediately with zero replay,
    and a subsequent request must wait for a fresh observation."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["click 10 10", "click 20 20"], ['done "after fresh"']], seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "input.text.append", text="first request")
            first = (await until(ws, "computer.commands"))["cmds"][0]
            assert first["line"] == "click 10 10"
            await send(ws, "computer.input.nack", scope="escape", cmd_ids=[], released=[])
            await until(ws, "computer.label.updated", label="Paused")
            await until(ws, "task.updated", state="stopped")
            assert not s.pending

            await send(ws, "input.text.append", text="new request")
            await until(ws, "computer.label.updated", label="Thinking")
            await asyncio.sleep(0.02)
            await ws.send(frame(18, "red"))
            await send(ws, "media.frame.meta", seq=18, display=7)
            nxt = (await until(ws, "computer.commands"))["cmds"][0]
            assert nxt["seq"] == 18 and nxt["line"] == 'done "after fresh"'
            await ack(ws, nxt)
            await until(ws, "task.updated", state="done")

    asyncio.run(run())
    assert len(seen) == 2


# ---------------------------------------------------------------------------
# 4. Success, refusal, retryable failure vs safe alternative, 3-refusal limit
# ---------------------------------------------------------------------------


def test_outcome_success_executes_once_without_duplicate_side_effects(monkeypatch):
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["click 10 10", 'done "clicked"']], seen)

    async def run():
        async def ack_with_change(ws, c):
            if c["line"] == "click 10 10":
                await ws.send(frame(18, "red"))
                await send(ws, "media.frame.meta", seq=18, display=7)
            await ack(ws, c)

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "input.text.append", text="click once")
            return await _collect_until_terminal(ws, on_command=ack_with_change)

    state, posted, asks, errors = asyncio.run(run())
    assert state == "done"
    assert [c["line"] for c in posted] == ["click 10 10", 'done "clicked"']
    assert asks == [] and errors == []
    assert len(seen) == 1


@pytest.mark.parametrize("line", ["press ctrl+enter", "press #1", "press shift+forwarddelete"])
def test_outcome_refusal_never_replays_declined_action(monkeypatch, line):
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [[line, 'done "ok"'], [line, 'done "ok"']], seen)

    async def run():
        async def decline(ws, card):
            await send(ws, "confirm.reply", confirm_id=card["confirm_id"], approved=False)

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "ax.elements", **ax_payload(PAY_BTN, table="t1", seq=17))
            await asyncio.sleep(0.05)
            await send(ws, "input.text.append", text="do risky action")
            return await _collect_until_terminal(ws, on_confirm=decline)

    state, posted, asks, _ = asyncio.run(run())
    assert state == "stopped"
    assert len(asks) == 1
    assert posted == []
    assert len(seen) == 1


def test_different_safe_recovery_action_is_distinct_from_refusal_replay(monkeypatch):
    """After a brain-refused global shortcut or a pre-post client refusal,
    a different newly planned safe recovery action is allowed and completes."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(
        monkeypatch,
        [
            ["press win+r"],  # refused in Background mode (brain-side)
            ["click 10 10"],  # client refuses pre-post: element_disabled
            ["click 70 20", 'done "recovered safely"'],  # different safe recovery action
        ],
        seen,
    )

    async def run():
        async def respond(ws, c):
            if c["line"] == "click 10 10":
                await refuse(ws, c, "element_disabled")
                await ws.send(frame(18))
                return
            if c["line"] == "click 70 20":
                await ws.send(frame(19, "red"))
                await send(ws, "media.frame.meta", seq=19, display=7)
            await ack(ws, c)

        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            await send(ws, "ax.elements", **ax_payload(SAFE_FIELD, table="t1", seq=17))
            await asyncio.sleep(0.05)
            await send(ws, "input.text.append", text="focus search safely")
            return await _collect_until_terminal(ws, on_command=respond)

    state, posted, _, errors = asyncio.run(run())
    assert state == "done"
    assert [c["line"] for c in posted] == ["click 10 10", "click 70 20", 'done "recovered safely"']
    assert errors == []
    assert len(seen) == 3
    assert "did not run (element_disabled)" in seen[2][1]


def test_three_refusal_limit_preserved_on_windows_background(monkeypatch):
    """The 3-refusal stop limit (REFUSED_TURNS_LIMIT = 3) remains intact."""
    as_brain_host(monkeypatch, "windows")
    seen = []
    planner(monkeypatch, [["press win+r", 'type "notepad"']] * 8, seen)

    async def run():
        async with client("background", platform="windows", target_app="FixtureApp", capture="app") as (ws, s):
            s.cfg.provider = "openrouter:test/planner"
            s.cfg.max_turns = 8
            await send(ws, "input.text.append", text="open Notepad and type hello")
            return await _collect_until_terminal(ws)

    state, posted, _, errors = asyncio.run(run())
    assert state == "stopped"
    assert posted == []
    assert len(seen) == 3
    assert any(e["code"] == "stuck" for e in errors)


def test_unknown_outcome_errors_are_never_recoverable():
    for mode in ("background", "dry-run", "drive", "guide"):
        for err in ("no acknowledgement", "timeout", "command_timeout", "target_changed"):
            assert recoverable(err, mode) is None
    assert dispatch_mod.outcome_unknown("no acknowledgement")
    assert dispatch_mod.outcome_unknown("timeout: ack missing")
    assert dispatch_mod.outcome_unknown("command_timeout")
    assert not dispatch_mod.outcome_unknown("element_disabled")
    assert not dispatch_mod.outcome_unknown("stale_target")
