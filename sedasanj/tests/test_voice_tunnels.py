import asyncio
import base64
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from redis.asyncio import Redis

from app import voice_sync
from app.errors import ApiError
from app.services import voice_relay as relay
from app.services import voice_tunnels as tunnels


@pytest.mark.asyncio
async def test_atomic_tunnel_reservations(monkeypatch):
    executable = shutil.which("redis-server")
    if not executable:
        pytest.skip("Install redis-server to run isolated lease tests")
    with tempfile.TemporaryDirectory() as directory:
        socket = Path(directory) / "redis.sock"
        process = await asyncio.create_subprocess_exec(
            executable,
            "--port",
            "0",
            "--unixsocket",
            str(socket),
            "--save",
            "",
            cwd=directory,
            stdout=subprocess.DEVNULL,
        )
        try:
            async with asyncio.timeout(5):
                while not socket.exists():
                    assert process.returncode is None
                    await asyncio.sleep(0.01)
            async with Redis(unix_socket_path=str(socket), decode_responses=True) as redis:
                public = base64.b64encode(b"p" * 32).decode()
                other = base64.b64encode(b"q" * 32).decode()
                server = base64.b64encode(b"s" * 32).decode()
                monkeypatch.setattr(tunnels.secrets, "randbelow", lambda n: 0)
                with pytest.raises(ValueError):
                    await tunnels.reserve(redis, "live", "t1", public)
                await redis.set("live", "1")
                results = await asyncio.gather(
                    tunnels.reserve(redis, "live", "t1", public),
                    tunnels.reserve(redis, "live", "t2", other),
                    return_exceptions=True,
                )
                address = "10.203.0.2"
                assert results.count(address) == 1
                index = results.index(address)
                assert isinstance(results[1 - index], ApiError)
                owner, loser = ("t2", "t1") if index else ("t1", "t2")
                if index:
                    public, other = other, public
                monkeypatch.setattr(tunnels.secrets, "randbelow", lambda n: 1)
                for trunk, key in ((owner, other), (loser, public)):
                    with pytest.raises(ApiError) as conflict:
                        await tunnels.reserve(redis, "live", trunk, key)
                    assert conflict.value.status_code == 409
                assert await tunnels.reserve(redis, "live", owner, public) == address
                assert not await tunnels.active(redis, loser, server)
                lease = await tunnels.active(redis, owner, server)
                assert lease["public_key"] == public and lease["address"] == address
                assert 88 <= lease["expires_at"] - int(time.time()) <= 90
                for name in (f"trunk:{owner}", f"ip:{address}", f"key:{public}"):
                    assert 0 < await redis.pttl("voice:wg:" + name) <= 90000
                first, second = (relay.digest(relay.new_token()) for _ in range(2))
                await tunnels.reserve(redis, "live", owner, public, first)
                assert not await relay._check(redis, first, "", "a")
                await redis.set(f"voice:trunk:{owner}", "1", ex=20)
                assert await relay._check(redis, first, "", "a") == owner
                assert not await relay._check(redis, first, "", "b")
                await tunnels.reserve(redis, "live", owner, public, second)
                assert not await redis.exists(f"voice:wg:token:{first}")
                assert 0 < await redis.ttl(f"voice:wg:token:{second}") <= tunnels.TTL
                assert await relay._check(redis, "", owner, "a") == owner
                await redis.delete(f"voice:wg:session:{owner}")
                assert not await relay._check(redis, first, "", "a")
                assert await relay._check(redis, second, "", "b") == owner
                assert not await relay._check(redis, "", owner, "a")
                await redis.pexpire(f"voice:wg:relay:{owner}", 500)
                assert not await relay._check(redis, "", owner, "b")
                await tunnels.reserve(redis, "live", owner, public, second)
                await redis.delete("live")
                assert not await relay._check(redis, "", owner, "b")
                await redis.set("live", "1")
                await redis.delete(f"voice:wg:key:{public}")
                assert not await relay._check(redis, "", owner, "b")
                assert not await tunnels.active(redis, owner, server)
        finally:
            if process.returncode is None:
                process.terminate()
                await asyncio.wait_for(process.wait(), timeout=5)


@pytest.mark.asyncio
async def test_sync_writes_private_snapshot_then_clears_it(monkeypatch, tmp_path):
    (tmp_path / "voice-sync.enabled").touch()
    snapshot = tmp_path / "voice-tunnels.json"
    settings = SimpleNamespace(
        voice_enabled=True, voice_gateway_secret=True, voice_wg_public_key="configured"
    )
    monkeypatch.setattr(voice_sync, "ROOT", tmp_path)
    monkeypatch.setattr(voice_sync, "get_settings", lambda: settings)
    monkeypatch.setattr(voice_sync.ratelimit, "redis_connection", AsyncMock)
    leases = [{"username": "t1", "public_key": "public", "address": "10.203.1.1", "expires_at": 42}]
    inventory = AsyncMock(return_value=("peers", "routes", {}, leases))
    monkeypatch.setattr(voice_sync.voice_accounts, "inventory", inventory)
    monkeypatch.setattr(voice_sync, "apply", lambda *_: None)
    seen = []

    def cli(_):
        seen.append(json.loads(snapshot.read_text()))
        raise ConnectionError

    async def stop(delay):
        assert delay == 5
        assert snapshot.read_text() == "[]"
        raise asyncio.CancelledError

    monkeypatch.setattr(voice_sync, "cli", cli)
    monkeypatch.setattr(voice_sync.asyncio, "sleep", stop)
    with pytest.raises(asyncio.CancelledError):
        await voice_sync.main()
    assert seen == [leases]
    assert snapshot.stat().st_mode & 0o777 == 0o600
    assert snapshot.read_text() == "[]"


@pytest.mark.asyncio
async def test_sync_disabled_clears_configuration_without_publishing(monkeypatch, tmp_path):
    (tmp_path / "voice-sync.enabled").touch()
    (tmp_path / "voice-peers.conf").write_text("stale peers")
    (tmp_path / "voice-routes.conf").write_text("stale routes")
    snapshot = tmp_path / "voice-tunnels.json"
    snapshot.write_text("stale leases")
    settings = SimpleNamespace(
        voice_enabled=False, voice_gateway_secret=True, voice_wg_public_key="configured"
    )
    monkeypatch.setattr(voice_sync, "ROOT", tmp_path)
    monkeypatch.setattr(voice_sync, "get_settings", lambda: settings)
    redis_connection = AsyncMock()
    inventory = AsyncMock()
    monkeypatch.setattr(voice_sync.ratelimit, "redis_connection", redis_connection)
    monkeypatch.setattr(voice_sync.voice_accounts, "inventory", inventory)
    commands = []
    monkeypatch.setattr(voice_sync, "cli", commands.append)

    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(voice_sync.main(), timeout=0.01)

    assert (tmp_path / "voice-peers.conf").read_text() == ""
    assert (tmp_path / "voice-routes.conf").read_text() == ""
    assert snapshot.read_text() == "[]"
    assert commands == ["dialplan reload", "module reload res_pjsip.so"]
    redis_connection.assert_not_called()
    inventory.assert_not_awaited()
