"""Windows control channel: loopback TCP port + per-run token.

The token server and the endpoint reader are plain asyncio TCP, so they are
tested on every platform; the end-to-end serve test runs only on Windows.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager

import pytest

from freefall import server
from freefall.config import Config
from freefall.mcp import Bridge


async def ask(port, payload):
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    try:
        writer.write((json.dumps(payload) + "\n").encode())
        await writer.drain()
        return json.loads(await reader.readline())
    finally:
        writer.close()


def test_control_port_needs_the_run_token_and_removes_its_endpoint(tmp_path):
    async def run():
        path = tmp_path / "control-1.json"
        control = await server._start_windows_control(server.Hub(Config()), path)
        async with control:
            endpoint = json.loads(path.read_text(encoding="utf-8"))
            expected_keys = {"port", "token", "pid", "created"} if sys.platform == "win32" else {"port", "token"}
            assert set(endpoint) == expected_keys and len(endpoint["token"]) == 64
            if sys.platform == "win32":
                from freefall.server.windows_private import process_created

                assert endpoint["pid"] == os.getpid()
                assert endpoint["created"] == process_created()
            port = endpoint["port"]
            assert await ask(port, {"op": "tasks"}) == {"error": "unauthorized"}
            assert await ask(port, {"op": "tasks", "token": "wrong"}) == {"error": "unauthorized"}
            assert await ask(port, {"op": "tasks", "token": endpoint["token"]}) == {"offline": True}
        assert not path.exists()

    asyncio.run(run())


def test_bridge_reads_the_endpoint_or_falls_back(tmp_path):
    async def run():
        async def handler(reader, writer):
            writer.close()

        listener = await asyncio.start_server(handler, "127.0.0.1", 0)
        port = listener.sockets[0].getsockname()[1]
        good = tmp_path / "good.json"
        good_payload = {"port": port, "token": "tok-123"}
        if sys.platform == "win32":
            from freefall.server.windows_private import process_created

            good_payload["pid"] = os.getpid()
            good_payload["created"] = process_created()
        good.write_text(json.dumps(good_payload), encoding="utf-8")
        reader, writer, token = await Bridge._open_windows(good)
        assert token == "tok-123"
        writer.close()
        await writer.wait_closed()
        bad_cases = [{"port": port}, {"port": "x", "token": "t"}, {"port": port, "token": 5}, []]
        if sys.platform == "win32":
            bad_cases.extend(
                [
                    {"port": port, "token": "tok-123"},
                    {"port": port, "token": "tok-123", "pid": os.getpid(), "created": good_payload["created"] + 1},
                    {"port": port, "token": "tok-123", "pid": 0, "created": good_payload["created"]},
                ]
            )
        for bad in bad_cases:
            (tmp_path / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            assert await Bridge._open_windows(tmp_path / "bad.json") is None, bad
        assert await Bridge._open_windows(tmp_path / "missing.json") is None
        listener.close()
        await asyncio.wait_for(listener.wait_closed(), 5)

    asyncio.run(run())


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only end to end")
def test_windows_serve_and_bridge_end_to_end(monkeypatch, tmp_path):
    import freefall.mcp as mcp

    async def run():
        ready = asyncio.get_running_loop().create_future()

        listen = server.listen

        @asynccontextmanager
        async def capture_port(*args, **kwargs):
            async with listen(*args, **kwargs) as listener:
                ready.set_result(listener.sockets[0].getsockname()[1])
                yield listener

        control = tmp_path / "control.json"
        monkeypatch.setattr(server, "listen", capture_port)
        monkeypatch.setattr(server, "socket_path", lambda port: control)
        monkeypatch.setattr(mcp, "socket_path", lambda port: control)
        task = asyncio.create_task(server.serve("127.0.0.1", 0, Config()))
        try:
            await asyncio.wait_for(ready, 5)
            for _ in range(100):
                if control.exists():
                    break
                await asyncio.sleep(0.01)
            peer = await Bridge._open_windows(control)
            assert peer is not None
            peer[1].close()
            await peer[1].wait_closed()
            bridge = Bridge()
            # No app connected: the brain answers offline and the bridge uses
            # its local dry-run session.
            assert isinstance(await bridge.call("tasks"), list)
            await bridge.close()
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        assert not control.exists()

    asyncio.run(run())


@pytest.mark.skipif(sys.platform != "win32", reason="Windows loopback peer check")
def test_bridge_sends_no_token_to_unverified_peer_and_handles_eof(monkeypatch, tmp_path):
    import freefall.mcp as mcp
    from freefall.server.windows_private import process_created

    async def run():
        received = []

        async def handler(reader, writer):
            data = await reader.read(4096)
            if data:
                received.append(data)
            writer.close()
            await writer.wait_closed()

        listener = await asyncio.start_server(handler, "127.0.0.1", 0)
        port = listener.sockets[0].getsockname()[1]
        control = tmp_path / "control.json"
        monkeypatch.setattr(mcp, "socket_path", lambda _port: control)
        try:
            # Wrong creation time: rejected before sending any bytes.
            control.write_text(
                json.dumps({"port": port, "token": "secret-tok", "pid": os.getpid(), "created": process_created() + 1}),
                encoding="utf-8",
            )
            assert await Bridge._open_windows(control) is None
            await asyncio.sleep(0.05)
            assert received == []

            # Verified peer that closes with EOF: Bridge.call falls back cleanly to local session.
            control.write_text(
                json.dumps({"port": port, "token": "secret-tok", "pid": os.getpid(), "created": process_created()}),
                encoding="utf-8",
            )
            bridge = Bridge()
            try:
                assert isinstance(await bridge.call("tasks"), list)
            finally:
                await bridge.close()
        finally:
            listener.close()
            await asyncio.wait_for(listener.wait_closed(), 5)

    asyncio.run(run())
