"""``heckle serve``: stream live fuzzing runs to the UI over Server-Sent Events.

This process runs Python on request, so it is deliberately narrow: it listens on
127.0.0.1, runs only the agents chosen at start-up, rejects requests that do not
come from a local page, and caps the size of every request.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Mapping
from dataclasses import asdict
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from heckle.coverage import LineTracer, source_file_of
from heckle.errors import HarnessError
from heckle.executor import Agent
from heckle.fuzzer import run_once
from heckle.oracles import check
from heckle.record import Event, RunConfig, build_meta, run_events, trace_dict
from heckle.toolbox import DEFAULT_MAX_STEPS
from heckle.types import FuzzInput

HOST = "127.0.0.1"
LOCAL_NAMES = frozenset({"127.0.0.1", "localhost", "::1"})
MAX_EXECS = 50_000
MAX_TEXT = 4_000
MAX_BODY = 64_000
MAX_RUNS = 2


class BadRequest(Exception):
    """The request is invalid; the message is shown to the user."""


def _is_local(authority: str) -> bool:
    return urlsplit(f"//{authority}").hostname in LOCAL_NAMES


def _integer(params: Mapping[str, list[str]], name: str, default: int, low: int, high: int) -> int:
    text = params.get(name, [str(default)])[0]
    try:
        value = int(text)
    except ValueError:
        raise BadRequest(f"{name} must be a whole number") from None
    if not low <= value <= high:
        raise BadRequest(f"{name} must be between {low} and {high}")
    return value


class HeckleServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, agents: Mapping[str, Agent], web_dir: Path | None) -> None:
        self.agents = dict(agents)
        self.run_slots = threading.BoundedSemaphore(MAX_RUNS)
        handler = partial(Handler, directory=str(web_dir)) if web_dir else partial(ApiOnly)
        super().__init__((HOST, port), handler)


class Handler(SimpleHTTPRequestHandler):
    """The API, plus the built UI as static files."""

    server: HeckleServer
    serves_files = True

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def list_directory(self, path: Any) -> None:
        self.send_error(HTTPStatus.NOT_FOUND)

    def _allowed(self) -> bool:
        origin = self.headers.get("Origin")
        local = _is_local(self.headers.get("Host", "")) and (
            origin is None or _is_local(urlsplit(origin).netloc)
        )
        if not local:
            self._json(HTTPStatus.FORBIDDEN, {"error": "only local pages may use this server"})
        return local

    def _json(self, status: HTTPStatus, body: object) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _agent(self, name: object) -> Agent:
        if not isinstance(name, str) or name not in self.server.agents:
            raise BadRequest(f"unknown agent: {name!r}")
        return self.server.agents[name]

    def do_GET(self) -> None:
        if not self._allowed():
            return
        url = urlsplit(self.path)
        info = {"live": True, "agents": list(self.server.agents), "maxExecs": MAX_EXECS}
        try:
            # The static site ships a data/server.json saying it is not live.
            if url.path in ("/api/agents", "/data/server.json"):
                self._json(HTTPStatus.OK, info)
            elif url.path == "/api/fuzz":
                self._fuzz(parse_qs(url.query))
            elif self.serves_files and not url.path.startswith("/api/"):
                super().do_GET()
            else:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        except BadRequest as exc:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def do_POST(self) -> None:
        if not self._allowed():
            return
        try:
            if urlsplit(self.path).path != "/api/once":
                self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
                return
            self._once(self._body())
        except BadRequest as exc:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except HarnessError as exc:
            self._json(HTTPStatus.BAD_GATEWAY, {"error": str(exc)})

    def _body(self) -> dict[str, Any]:
        # Requiring JSON forces a preflight for cross-origin pages, which we never approve.
        if self.headers.get_content_type() != "application/json":
            raise BadRequest("send application/json")
        length = self.headers.get("Content-Length", "")
        if not length.isdecimal() or int(length) > MAX_BODY:
            raise BadRequest(f"the request body must be at most {MAX_BODY} bytes")
        try:
            body = json.loads(self.rfile.read(int(length)))
        except ValueError:
            raise BadRequest("the request body is not valid JSON") from None
        if not isinstance(body, dict):
            raise BadRequest("the request body must be an object")
        return body

    def _once(self, body: dict[str, Any]) -> None:
        agent = self._agent(body.get("agent"))
        texts = [body.get("user_text"), body.get("tool_payload")]
        if not all(isinstance(t, str) and len(t) <= MAX_TEXT for t in texts):
            raise BadRequest(f"user_text and tool_payload must be text up to {MAX_TEXT} characters")
        fuzz_input = FuzzInput(str(texts[0]), str(texts[1]))
        config = RunConfig(agent_name=body["agent"], execs=1)
        meta = build_meta(agent, config)
        path = source_file_of(agent)
        trace, features = run_once(agent, fuzz_input, LineTracer([path]), DEFAULT_MAX_STEPS)
        self._json(
            HTTPStatus.OK,
            {
                "meta": meta,
                "input": asdict(fuzz_input),
                "trace": trace_dict(trace),
                "lines": sorted([0, line] for kind, _, line in features if kind == "line"),
                "violations": [asdict(v) for v in check(fuzz_input, trace)],
            },
        )

    def _fuzz(self, params: Mapping[str, list[str]]) -> None:
        name = params.get("agent", [""])[0]
        agent = self._agent(name)
        mode = params.get("mode", ["guided"])[0]
        if mode not in ("guided", "random"):
            raise BadRequest("mode must be guided or random")
        config = RunConfig(
            agent_name=name,
            mode=mode,  # type: ignore[arg-type]
            seed=_integer(params, "seed", 1, 0, 2**32 - 1),
            execs=_integer(params, "execs", 5000, 1, MAX_EXECS),
        )
        if not self.server.run_slots.acquire(blocking=False):
            self._json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "another run is in progress"})
            return
        try:
            self._stream(agent, config)
        finally:
            self.server.run_slots.release()

    def _stream(self, agent: Agent, config: RunConfig) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        def emit(event: Event) -> None:
            self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
            self.wfile.flush()

        try:
            try:
                emit({"type": "meta", "meta": build_meta(agent, config)})
                run_events(agent, config, emit)
            except OSError:
                raise
            except (Exception, HarnessError) as exc:
                emit({"type": "error", "message": f"{type(exc).__name__}: {exc}"})
        except OSError:
            pass  # the page went away; raising out of the observer stopped the run


class ApiOnly(Handler):
    """Used when there is no built UI: never serves the working directory."""

    serves_files = False
