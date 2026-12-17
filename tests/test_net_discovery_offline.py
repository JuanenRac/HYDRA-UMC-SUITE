# =============================================================================
# HYDRA-UMC-SUITE - tests/test_net_discovery_offline.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""hydra_suite/net/discovery.py with no network: the HTTP side answers from a mock transport, the multicast side from a fake zeroconf, and the machine's own addresses from a fake socket."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hydra_suite.net import discovery as dc  # noqa: E402

INFO = {"remoteApiVersion": 1, "appVersion": "9.9.9", "hostname": "robot-host", "controllerCount": 2, "robotCount": 3, "product": "Renamed", "uptimeSeconds": 7}


def run(coroutine):
    return asyncio.run(coroutine)


def install_servers(monkeypatch, answers: dict):
    """Every httpx.AsyncClient the module makes is answered by `answers`: {(scheme, host): payload-or-status}."""
    real = httpx.AsyncClient

    def handler(request: httpx.Request) -> httpx.Response:
        outcome = answers.get((request.url.scheme, request.url.host))
        if outcome is None:
            raise httpx.ConnectError("closed", request=request)
        if isinstance(outcome, int):
            return httpx.Response(outcome, text="no")
        if outcome == "text":
            return httpx.Response(200, text="not json")
        return httpx.Response(200, json=outcome)

    def factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real(*args, **kwargs)

    monkeypatch.setattr(dc.httpx, "AsyncClient", factory)


async def collect(generator):
    return [item async for item in generator]


def test_candidate_hosts():
    hosts = dc.candidate_hosts_for("192.168.7.20")
    assert len(hosts) == 253 and "192.168.7.20" not in hosts and "192.168.7.1" in hosts and "192.168.7.254" in hosts
    assert dc.candidate_hosts_for("not an address") == []


class FakeSocket:
    answer = "10.1.2.3"
    fail = False

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def connect(self, address):
        if self.fail:
            raise OSError("no route")

    def getsockname(self):
        return (self.answer, 0)


def test_local_addresses(monkeypatch):
    monkeypatch.setattr(dc.socket, "gethostname", lambda: "box")
    monkeypatch.setattr(dc.socket, "getaddrinfo", lambda host, port, family: [(0, 0, 0, "", ("127.0.0.1", 0)), (0, 0, 0, "", ("192.168.0.5", 0)), (0, 0, 0, "", ("192.168.0.5", 0))])
    monkeypatch.setattr(dc.socket, "socket", FakeSocket)
    assert dc.local_ipv4_addresses() == ["192.168.0.5", "10.1.2.3"]
    FakeSocket.answer = "192.168.0.5"
    assert dc.local_ipv4_addresses() == ["192.168.0.5"]
    FakeSocket.answer = "10.1.2.3"

    def broken(*args):
        raise OSError("no resolver")

    monkeypatch.setattr(dc.socket, "getaddrinfo", broken)
    FakeSocket.fail = True
    try:
        assert dc.local_ipv4_addresses() == []
    finally:
        FakeSocket.fail = False


def test_probe_host_http_https_and_nothing(monkeypatch):
    install_servers(monkeypatch, {("http", "a"): INFO, ("https", "b"): INFO})

    async def go():
        async with httpx.AsyncClient() as client:
            plain = await dc.probe_host(client, "a")
            secure = await dc.probe_host(client, "b", 3443)
            none = await dc.probe_host(client, "c")
        return plain, secure, none

    plain, secure, none = run(go())
    assert plain.host == "a" and plain.port == 3000 and plain.use_tls is False and plain.hostname == "robot-host" and plain.robot_count == 3
    assert secure.use_tls is True and secure.port == 3443
    assert none is None


def test_get_hydra_info_rejects_look_alikes(monkeypatch):
    bad_version = dict(INFO, remoteApiVersion="1")
    missing = {k: v for k, v in INFO.items() if k != "robotCount"}
    install_servers(monkeypatch, {("http", "ok"): INFO, ("http", "err"): 500, ("http", "text"): "text", ("http", "list"): [1], ("http", "ver"): bad_version, ("http", "miss"): missing})

    async def go():
        async with httpx.AsyncClient() as client:
            return {name: await dc._get_hydra_info(client, f"http://{name}:3000") for name in ("ok", "err", "text", "list", "ver", "miss", "gone")}

    results = run(go())
    assert results["ok"]["hostname"] == "robot-host"
    assert all(results[name] is None for name in ("err", "text", "list", "ver", "miss", "gone"))


def test_scan_subnets_streams_what_answers(monkeypatch):
    install_servers(monkeypatch, {("http", "10.0.0.2"): INFO, ("https", "10.0.0.3"): INFO})
    found = run(collect(dc.scan_subnets(["10.0.0.2", "10.0.0.3", "10.0.0.4", "10.0.0.2"])))
    assert sorted(item.host for item in found) == ["10.0.0.2", "10.0.0.3"]
    assert run(collect(dc.scan_subnets([]))) == []


def test_scan_subnets_defaults_to_this_machine_and_its_networks(monkeypatch):
    monkeypatch.setattr(dc, "local_ipv4_addresses", lambda: ["10.9.9.9"])
    probed = []

    async def fake_probe(client, host, port=3000):
        probed.append(host)
        if host == "127.0.0.1":
            raise RuntimeError("one host failing must not stop the scan")
        return dc.ServerInfo.from_hydra_info(host, port, INFO) if host == "10.9.9.9" else None

    monkeypatch.setattr(dc, "probe_host", fake_probe)
    found = run(collect(dc.scan_subnets()))
    assert [item.host for item in found] == ["10.9.9.9"]
    assert probed[0] == "127.0.0.1" and len(probed) == len(set(probed)) == 1 + 1 + 253


def test_scan_stops_its_workers_when_the_caller_leaves(monkeypatch):
    install_servers(monkeypatch, {("http", "10.0.0.2"): INFO})

    async def go():
        generator = dc.scan_subnets(["10.0.0.2", "10.0.0.3"])
        first = await generator.__anext__()
        await generator.aclose()
        return first

    assert run(go()).host == "10.0.0.2"


class FakeZeroconf:
    created = []
    fail = False

    def __init__(self):
        if FakeZeroconf.fail:
            raise OSError("no multicast")
        self.zeroconf = object()
        self.closed = False
        FakeZeroconf.created.append(self)

    async def async_close(self):
        self.closed = True


class FakeBrowser:
    names: list = []
    fail = False
    cancelled = False

    def __init__(self, zc, service_type, handlers):
        if FakeBrowser.fail:
            raise OSError("no socket")
        assert service_type == dc.MDNS_SERVICE_TYPE
        for name in FakeBrowser.names:
            handlers[0](zc, service_type, name, dc.ServiceStateChange.Added)
        handlers[0](zc, service_type, "removed._hydra._tcp.local.", dc.ServiceStateChange.Removed)

    async def async_cancel(self):
        FakeBrowser.cancelled = True


class FakeServiceInfo:
    table: dict = {}

    def __init__(self, service_type, name):
        self.name = name
        entry = FakeServiceInfo.table.get(name, {})
        self.port = entry.get("port")
        self._addresses = entry.get("addresses", [])
        self._resolves = entry.get("resolves", True)

    async def async_request(self, zc, timeout_ms):
        if self._resolves == "raise":
            raise OSError("boom")
        return self._resolves

    def parsed_addresses(self, version):
        return self._addresses


@pytest.fixture
def fake_mdns(monkeypatch):
    FakeZeroconf.created = []
    FakeZeroconf.fail = False
    FakeBrowser.names, FakeBrowser.fail, FakeBrowser.cancelled = [], False, False
    FakeServiceInfo.table = {}
    monkeypatch.setattr(dc, "AsyncZeroconf", FakeZeroconf)
    monkeypatch.setattr(dc, "AsyncServiceBrowser", FakeBrowser)
    monkeypatch.setattr(dc, "AsyncServiceInfo", FakeServiceInfo)
    return FakeServiceInfo


def test_mdns_verifies_every_name_with_a_probe(monkeypatch, fake_mdns):
    install_servers(monkeypatch, {("http", "10.0.0.8"): INFO, ("http", "10.0.0.9"): INFO})
    FakeBrowser.names = ["a._hydra._tcp.local.", "dup._hydra._tcp.local.", "dead._hydra._tcp.local.", "noport._hydra._tcp.local.", "raises._hydra._tcp.local.", "stale._hydra._tcp.local."]
    fake_mdns.table = {
        "a._hydra._tcp.local.": {"port": 3000, "addresses": ["10.0.0.8"]},
        "dup._hydra._tcp.local.": {"port": 3000, "addresses": ["10.0.0.8", "10.0.0.9"]},
        "dead._hydra._tcp.local.": {"resolves": False},
        "noport._hydra._tcp.local.": {"addresses": ["10.0.0.5"]},
        "raises._hydra._tcp.local.": {"resolves": "raise"},
        "stale._hydra._tcp.local.": {"port": 3000, "addresses": ["10.0.0.77"]},
    }
    found = run(collect(dc.discover_mdns(timeout=0.3)))
    assert sorted(item.host for item in found) == ["10.0.0.8", "10.0.0.9"]
    assert FakeBrowser.cancelled and FakeZeroconf.created[0].closed


def test_mdns_without_multicast_ends_quietly(monkeypatch, fake_mdns):
    FakeZeroconf.fail = True
    assert run(collect(dc.discover_mdns(timeout=0.1))) == []
    FakeZeroconf.fail = False
    FakeBrowser.fail = True
    assert run(collect(dc.discover_mdns(timeout=0.1))) == []
    assert FakeZeroconf.created[-1].closed


def test_mdns_with_nothing_to_say_waits_out_the_timeout(monkeypatch, fake_mdns):
    install_servers(monkeypatch, {})
    assert run(collect(dc.discover_mdns(timeout=0.05))) == []


def test_discover_servers_merges_and_dedupes(monkeypatch):
    a = dc.ServerInfo.from_hydra_info("10.0.0.2", 3000, INFO)
    b = dc.ServerInfo.from_hydra_info("10.0.0.3", 3000, INFO)

    async def scan(hosts, port):
        yield a
        yield b

    async def mdns(timeout):
        yield dc.ServerInfo.from_hydra_info("10.0.0.2", 3000, INFO)

    monkeypatch.setattr(dc, "scan_subnets", scan)
    monkeypatch.setattr(dc, "discover_mdns", mdns)
    found = run(collect(dc.discover_servers(["x"], 3000, 0.1)))
    assert sorted(item.host for item in found) == ["10.0.0.2", "10.0.0.3"]


def test_discover_servers_survives_a_dying_source(monkeypatch):
    async def scan(hosts, port):
        yield dc.ServerInfo.from_hydra_info("10.0.0.2", 3000, INFO)
        raise RuntimeError("scan died")

    async def mdns(timeout):
        raise RuntimeError("mdns died")
        yield  # pragma: no cover

    monkeypatch.setattr(dc, "scan_subnets", scan)
    monkeypatch.setattr(dc, "discover_mdns", mdns)
    assert [item.host for item in run(collect(dc.discover_servers()))] == ["10.0.0.2"]


def test_discover_servers_can_be_left_early(monkeypatch):
    async def endless(*args):
        while True:
            yield dc.ServerInfo.from_hydra_info("10.0.0.2", 3000, INFO)
            await asyncio.sleep(0)

    monkeypatch.setattr(dc, "scan_subnets", endless)
    monkeypatch.setattr(dc, "discover_mdns", endless)

    async def go():
        generator = dc.discover_servers()
        first = await generator.__anext__()
        await generator.aclose()
        return first

    assert run(go()).host == "10.0.0.2"
