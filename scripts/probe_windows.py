"""Offline observations for the Windows parity plan. No desktop or network access."""

from __future__ import annotations

import asyncio
import json
from contextlib import nullcontext
from types import SimpleNamespace as Stub

from PIL import Image

from freefall.capture.gate import ChangeGate, encode_jpeg
from freefall.live.agent import LiveAgent, diff_box
from freefall.live.resolve import Resolver
from freefall.open_links import link_error
from freefall.privacy import FrameGuard
from freefall.server.routines import replay


def live_session(**kwargs):
    return Stub(
        target_app=None, capture_mode="screen", display=0, state={},
        turn_busy=lambda: False, guard_tripped=lambda: False, **kwargs,
    )


async def visual_check():
    current = Stub(t=1.0, seq=1, meta={})

    async def wait_for(predicate, timeout):
        return current if predicate(current) else None

    async def decide(questions, images):
        seen.extend(f.seq for f in images)
        return [Stub(probability=0.95)]

    ring = Stub(newest=lambda: current, wait_for=wait_for)
    agent = LiveAgent(live_session(ring=ring), None, None, Stub(decide=decide))
    agent.last_act_t = 2.0
    rows = {}
    for seq, t in [(1, 1.0), (2, 2.3)]:
        current = Stub(t=t, seq=seq, meta={})
        seen = []
        verdict = await agent.tool_check()
        rows[seq] = {
            "frame_time": t,
            "model_received": seen,
            "answer": verdict.get("answer"),
            "error": verdict.get("error"),
        }
    return rows


async def batch(size):
    dispatched = []

    async def resolve(line):
        return line, None

    async def record(lines):
        dispatched.extend(lines)
        return [f"{lines[0]} (ok)"]

    session = live_session(live_turn=lambda: nullcontext(True), live_act=record, clock=Stub(now=lambda: 2.0))
    agent = LiveAgent(session, None, None, None)
    agent._resolve_line = resolve
    result = await agent.tool_act(["press tab"] * size)
    return {"requested": size, "simulated": len(dispatched), "ok": result["ok"]}


def guard():
    size = (128, 80)
    allowed = [[0, 0, 128, 80]]
    check = FrameGuard(allowed, size=size)
    jpeg = encode_jpeg(Image.new("RGB", size, "white"))
    initial = check(jpeg)
    check.learn(size, [])
    empty = check(jpeg)
    check.learn(size, allowed)
    return {"authorized": initial, "after_empty": empty, "relearned": check(jpeg)}


def changes(side):
    original = Image.new("RGB", (1920, 1080))
    modified = original.copy()
    modified.paste("white", (900, 500, 900 + side, 500 + side))
    gate = ChangeGate()
    gate.check(original, 0)
    keep, _, score = gate.check(modified, 0.1)
    _, box = diff_box(original, modified)
    return {"side": side, "gate_kept": keep, "score": round(score, 4), "live_box": box}


async def label(request):
    async def query():
        return [dict(role="AXButton", title="Salvar como", x=5, y=5, w=90, h=25)]

    result = await Resolver(query, None, lambda: None).find(request, wait_s=0)
    return None if result is None else result.label


async def routine_result(skipped):
    async def dispatch(cmd, timing, frame):
        timing.extra.update(verdict="allow", skipped=skipped)

    async def table_for(seq, width, height):
        return Stub(frame_seq=seq, fits=lambda w, h: (w, h) == (width, height))

    frame = Stub(t=1.0, seq=1, width=64, height=48)
    brain = Stub(
        acting=nullcontext,
        executor=Stub(s=Stub(guard_tripped=lambda: False, stopping=False)),
        ring=Stub(newest=lambda: frame, wait_first=lambda: asyncio.sleep(0, result=frame)),
        elements=Stub(wait_for=table_for),
        killswitch=Stub(stopped=False),
        interrupted=asyncio.Event(),
        clock=Stub(now=lambda: 2.0),
        timings=[],
        _dispatch=dispatch,
        _log=lambda *args, **kwargs: None,
    )
    step = Stub(action="press", resolve=lambda *_: Stub(raw="press tab"))
    result = await replay(brain, Stub(request="Aula", steps=[step]))
    return result.status if result else None


async def main():
    report = {
        "check": await visual_check(),
        "batch": [await batch(n) for n in (12, 13)],
        "guard": guard(),
        "pixels": [changes(n) for n in (0, 32, 64, 128)],
        "labels": {text: await label(text) for text in ("Salvar", "Salvar como")},
        "routine": {"normal": await routine_result(False), "skipped": await routine_result(True)},
        "drive_path_refused": bool(link_error(r"H:\Projetos\Aula")),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
