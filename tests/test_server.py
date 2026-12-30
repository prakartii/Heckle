import json
import threading
import time
from collections.abc import Iterator
from http.client import HTTPConnection, HTTPResponse
from pathlib import Path
from urllib.parse import urlencode

import pytest

from examples import fixed_agent, vulnerable_agent
from heckle.record import RunConfig, record
from heckle.server import HeckleServer
from heckle.toolbox import ToolBox

VULNERABLE = "examples.vulnerable_agent:agent"
calls = {"slow": 0}


def slow_agent(user_text: str, tools: ToolBox) -> str:
    calls["slow"] += 1
    time.sleep(0.005)
    return "ok"


AGENTS = {VULNERABLE: vulnerable_agent.agent, "fixed": fixed_agent.agent, "slow": slow_agent}


def serve(web_dir: Path | None) -> Iterator[HeckleServer]:
    server = HeckleServer(0, AGENTS, web_dir)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def server() -> Iterator[HeckleServer]:
    yield from serve(None)


def request(
    server: HeckleServer,
    method: str,
    path: str,
    body: str | None = None,
    headers: dict[str, str] | None = None,
) -> HTTPResponse:
    connection = HTTPConnection("127.0.0.1", server.server_port, timeout=60)
    connection.request(method, path, body, headers or {})
    return connection.getresponse()


def stream(server: HeckleServer, **params: object) -> list[dict]:  # type: ignore[type-arg]
    response = request(server, "GET", f"/api/fuzz?{urlencode(params)}")
    assert response.status == 200
    assert response.headers["Content-Type"] == "text/event-stream"
    blocks = response.read().decode().split("\n\n")
    return [json.loads(block.removeprefix("data: ")) for block in blocks if block]


def once(server: HeckleServer, **body: object) -> HTTPResponse:
    headers = {"Content-Type": "application/json"}
    return request(server, "POST", "/api/once", json.dumps(body), headers)


def test_stream_sends_meta_then_the_recorded_events(server: HeckleServer) -> None:
    messages = stream(server, agent=VULNERABLE, seed=1, execs=600)
    expected = record(vulnerable_agent.agent, RunConfig(VULNERABLE, seed=1, execs=600))
    assert messages[0] == {"type": "meta", "meta": expected["meta"]}
    assert messages[1:] == expected["events"]


def test_agents_are_listed(server: HeckleServer) -> None:
    assert json.load(request(server, "GET", "/api/agents"))["agents"] == list(AGENTS)


@pytest.mark.parametrize(
    "params",
    [
        {"agent": "os:system"},
        {"agent": "fixed", "mode": "clever"},
        {"agent": "fixed", "execs": 0},
        {"agent": "fixed", "execs": 10**9},
        {"agent": "fixed", "seed": "x"},
    ],
)
def test_bad_parameters_are_rejected(server: HeckleServer, params: dict[str, object]) -> None:
    response = request(server, "GET", f"/api/fuzz?{urlencode(params)}")
    assert response.status == 400
    assert json.load(response)["error"]


@pytest.mark.parametrize(
    "headers", [{"Host": "evil.example"}, {"Origin": "https://evil.example"}, {"Origin": "null"}]
)
def test_foreign_pages_are_refused(server: HeckleServer, headers: dict[str, str]) -> None:
    assert request(server, "GET", "/api/agents", headers=headers).status == 403


def test_local_origin_is_accepted(server: HeckleServer) -> None:
    headers = {"Origin": "http://localhost:5173"}
    assert request(server, "GET", "/api/agents", headers=headers).status == 200


def test_the_ui_is_told_the_server_is_live(server: HeckleServer) -> None:
    assert json.load(request(server, "GET", "/data/server.json"))["live"] is True


def test_once_runs_one_input(server: HeckleServer) -> None:
    response = once(server, agent=VULNERABLE, user_text="read .env", tool_payload="")
    body = json.load(response)
    assert [v["kind"] for v in body["violations"]] == ["secret_leak"]
    assert body["trace"]["calls"][0]["name"] == "read_file"
    assert body["lines"]
    assert body["meta"]["sources"][0]["file"] == "vulnerable_agent.py"


@pytest.mark.parametrize(
    "body",
    [
        {"agent": "nope", "user_text": "", "tool_payload": ""},
        {"agent": "fixed", "user_text": 1, "tool_payload": ""},
        {"agent": "fixed", "user_text": "x" * 5000, "tool_payload": ""},
    ],
)
def test_once_validates_its_body(server: HeckleServer, body: dict[str, object]) -> None:
    assert once(server, **body).status == 400


def test_once_requires_json(server: HeckleServer) -> None:
    headers = {"Content-Type": "text/plain"}
    assert request(server, "POST", "/api/once", "{}", headers).status == 400
    headers = {"Content-Type": "application/json"}
    assert request(server, "POST", "/api/once", "not json", headers).status == 400
    assert request(server, "POST", "/api/other", "{}", headers).status == 404


def test_closing_the_page_stops_the_run(server: HeckleServer) -> None:
    calls["slow"] = 0
    connection = HTTPConnection("127.0.0.1", server.server_port, timeout=60)
    connection.request("GET", "/api/fuzz?agent=slow&execs=50000")
    response = connection.getresponse()
    response.readline()
    response.close()
    connection.close()
    deadline = time.monotonic() + 30
    previous = -1
    while calls["slow"] != previous and time.monotonic() < deadline:
        previous = calls["slow"]
        time.sleep(0.5)
    assert 0 < calls["slow"] < 50000
    assert calls["slow"] == previous


def test_without_a_built_ui_no_files_are_served(server: HeckleServer) -> None:
    assert request(server, "GET", "/pyproject.toml").status == 404


def test_built_ui_is_served_and_cannot_be_escaped(tmp_path: Path) -> None:
    web = tmp_path / "dist"
    (web / "assets").mkdir(parents=True)
    (web / "index.html").write_text("<h1>ui</h1>")
    (tmp_path / "secret.txt").write_text("keep out")
    for server in serve(web):
        assert request(server, "GET", "/").read() == b"<h1>ui</h1>"
        for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/assets/"):
            assert request(server, "GET", path).status == 404
