#!/usr/bin/env python3
"""Smoke test blood-harness against a fake OpenAI-compatible endpoint.

Covers prompt conditionality, transcript edit adoption, broken JSON rollback,
API rejection rollback, meter events and black/white UI events.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def write_transcript_command(content: str) -> str:
    return "cat > .blood-harness/transcript.json <<'EOF'\n" + content + "\nEOF\n"


class FakeModel(BaseHTTPRequestHandler):
    requests = []
    retry_failed = False
    lock = threading.Lock()

    def log_message(self, fmt, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        messages = body.get("messages", [])
        system = messages[0].get("content", "") if messages else ""
        contents = [str(m.get("content") or "") for m in messages]
        joined = "\n".join(contents)
        with self.lock:
            FakeModel.requests.append(body)

        def respond(payload, status=200):
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def tool_call(command, name="bash", arguments=None):
            args = arguments if arguments is not None else json.dumps({"command": command})
            return {
                "id": "call_1",
                "type": "function",
                "function": {"name": name, "arguments": args},
            }

        def assistant(content=None, calls=None, usage=True):
            message = {"role": "assistant", "content": content}
            if calls:
                message["tool_calls"] = calls
            payload = {"choices": [{"message": message}]}
            if usage:
                payload["usage"] = {
                    "prompt_tokens": 30,
                    "completion_tokens": 7,
                    "total_tokens": 37,
                    "prompt_tokens_details": {"cached_tokens": 3},
                }
            return payload

        if "MANUAL-FULL-BODY" in joined and "manual-ok" not in joined:
            respond(assistant("manual-ok"))
            return
        if "fail case" in joined:
            respond({"error": {"message": "bad request"}}, 400)
            return
        if "retry case" in joined and "retry-ok" not in joined:
            if not FakeModel.retry_failed:
                FakeModel.retry_failed = True
                respond({"error": {"message": "temporary failure"}}, 500)
            else:
                respond(assistant("retry-ok"))
            return
        if "unknown-tool case" in joined and "unknown-tool-ok" not in joined:
            if "unknown tool" in joined:
                respond(assistant("unknown-tool-ok"))
            else:
                respond(assistant(None, [tool_call("", name="read", arguments="{}")]))
            return
        if "api-reject-marker" in joined:
            respond({"error": {"message": "rejected edit"}}, 400)
            return
        if "api-reject case" in joined and "api-reject-marker" not in joined:
            if "restored the last good transcript" in joined:
                respond(assistant("api-ok"))
            else:
                cmd = write_transcript_command('{"messages":[{"role":"user","content":"api-reject-marker"}]}')
                respond(assistant(None, [tool_call(cmd)]))
            return
        if "edited-marker" in joined and "adopted-ok" not in joined:
            respond(assistant("adopted-ok", usage=False))
            return
        if "adopt case" in joined and "edited-marker" not in joined:
            cmd = write_transcript_command('{"messages":[{"role":"user","content":"edited-marker"}]}')
            respond(assistant(None, [tool_call(cmd)]))
            return
        if "broken-json case" in joined and "broken-ok" not in joined:
            if "transcript.json edit rejected" in joined:
                respond(assistant("broken-ok"))
            else:
                respond(assistant(None, [tool_call(write_transcript_command("{broken"))]))
            return
        respond(assistant("fallback-ok"))


def start_harness(harness: Path, fake_port: int, workdir: Path, port: int) -> subprocess.Popen:
    env = os.environ.copy()
    env.update({
        "BLOOD_HARNESS_BASE_URL": f"http://127.0.0.1:{fake_port}/v1",
        "BLOOD_HARNESS_MODEL": "smoke-model",
        "BLOOD_HARNESS_API_KEY": "",
        "BLOOD_HARNESS_SESSION": ".blood-harness/session.jsonl",
        "BLOOD_HARNESS_CWD": str(workdir),
        "BLOOD_HARNESS_SKILLS": str(workdir / "skills"),
        "BLOOD_HARNESS_PORT": str(port),
        "BLOOD_HARNESS_BASH_TIMEOUT_MS": "10000",
    })
    proc = subprocess.Popen([str(harness), "serve"], cwd=str(workdir), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as res:
                if res.status == 200:
                    return proc
        except Exception:
            time.sleep(0.1)
    proc.kill()
    raise RuntimeError("harness did not start: " + (proc.stderr.read() if proc.stderr else ""))


def send(port: int, message: str) -> None:
    data = urllib.parse.urlencode({"message": message}).encode("utf-8")
    req = urllib.request.Request(f"http://127.0.0.1:{port}/", data=data, method="POST")
    with urllib.request.urlopen(req, timeout=30) as res:
        res.read()


def wait_ready(port: int) -> None:
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as res:
                if res.status == 200:
                    return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("harness not ready")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    harness = root / "blood_harness"
    if not harness.is_file():
        print("missing built binary; run blood-0.0.25 build first", file=sys.stderr)
        return 2
    workdir = Path(tempfile.mkdtemp(prefix="blood-harness-smoke-"))
    (workdir / "skills").mkdir()
    (workdir / ".blood-harness" / "log" / "outputs").mkdir(parents=True)
    fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeModel)
    fake_port = fake.server_address[1]
    thread = threading.Thread(target=fake.serve_forever, daemon=True)
    thread.start()
    port = free_port()
    proc = start_harness(harness, fake_port, workdir, port)
    try:
        # 1. Transcript edit adopted; no-skill prompt check; fallback meter without usage.
        send(port, "adopt case")
        wait_ready(port)
        assert FakeModel.requests, "no model requests"
        system = FakeModel.requests[0]["messages"][0]["content"]
        assert "skill" not in system.lower(), system
        assert ".blood-harness/transcript.json" in system
        assert "<environment>" in system
        adopted_request = FakeModel.requests[1]
        adopted_text = "\n".join(str(m.get("content") or "") for m in adopted_request["messages"])
        assert "edited-marker" in adopted_text, adopted_text
        assert "adopt case" not in adopted_text, adopted_text

        # 2. Broken JSON edit rolls back with a note.
        send(port, "broken-json case")
        wait_ready(port)
        broken_seen = any("transcript.json edit rejected" in str(m.get("content") or "")
                          for req in FakeModel.requests for m in req["messages"])
        assert broken_seen, "broken JSON note missing"

        # 3. API rejection rolls back last_good and retries once.
        send(port, "api-reject case")
        wait_ready(port)
        retry_reqs = [r for r in FakeModel.requests
                      if "restored the last good transcript" in "\n".join(str(m.get("content") or "") for m in r["messages"])]
        assert retry_reqs, "rollback note missing on retry"
        assert "api-reject-marker" not in "\n".join(str(m.get("content") or "") for m in retry_reqs[0]["messages"])
        journal_text = (workdir / ".blood-harness" / "session.jsonl").read_text(encoding="utf-8")
        assert "\"text\":\"api-ok\"" in journal_text, journal_text

        # 4. Manual-only skill expands full text; unknown skill is rejected with 400.
        (workdir / "skills" / "manual").mkdir()
        (workdir / "skills" / "manual" / "SKILL.md").write_text(
            "---\nname: manual\ndescription: Manual only\ndisable-model-invocation: true\n---\n# Manual\nMANUAL-FULL-BODY\n",
            encoding="utf-8",
        )
        send(port, "/skill:manual do it")
        wait_ready(port)
        manual_req = FakeModel.requests[-1]
        manual_system = manual_req["messages"][0]["content"]
        manual_user = str(manual_req["messages"][-1].get("content") or "")
        assert "skill" not in manual_system.lower(), manual_system
        assert "<skill name=\"manual\"" in manual_user and "MANUAL-FULL-BODY" in manual_user and "do it" in manual_user, manual_user
        before_unknown = len(FakeModel.requests)
        data = urllib.parse.urlencode({"message": "/skill:missing x"}).encode("utf-8")
        req = urllib.request.Request(f"http://127.0.0.1:{port}/", data=data, method="POST")
        try:
            urllib.request.urlopen(req, timeout=10)
            raise AssertionError("unknown skill should return 400")
        except urllib.error.HTTPError as exc:
            assert exc.code == 400, exc.code
        assert len(FakeModel.requests) == before_unknown, "unknown skill reached the model"

        # 5. AGENTS.md and named MCP config appear in the prompt only when present.
        (workdir / "AGENTS.md").write_text("# Rules\nContext rule.\n", encoding="utf-8")
        (workdir / ".blood-harness" / "mcp.json").write_text(
            json.dumps({"servers": {"fs": {"command": "npx", "args": ["-y", "fs-server"]}}}),
            encoding="utf-8",
        )
        send(port, "context case")
        wait_ready(port)
        ctx_system = FakeModel.requests[-1]["messages"][0]["content"]
        assert "<project_instructions>" in ctx_system and "Context rule." in ctx_system, ctx_system
        assert "<mcp_servers>" in ctx_system and "mcp-client list npx -y fs-server" in ctx_system, ctx_system

        # 6. Unknown tool and malformed arguments are rejected without execution.
        send(port, "unknown-tool case")
        wait_ready(port)
        unknown_text = "\n".join(str(m.get("content") or "") for m in FakeModel.requests[-1]["messages"])
        assert "unknown tool 'read'" in unknown_text and "unknown-tool-ok" in (
            workdir / ".blood-harness" / "session.jsonl"
        ).read_text(encoding="utf-8"), unknown_text

        # 7. Transient 500 is retried and succeeds.
        before_retry = len(FakeModel.requests)
        send(port, "retry case")
        wait_ready(port)
        assert len(FakeModel.requests) >= before_retry + 2, "transient failure not retried"
        assert '"text":"retry-ok"' in (workdir / ".blood-harness" / "session.jsonl").read_text(encoding="utf-8")

        # 8. Health endpoint and security headers.
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as res:
            assert res.status == 200
            assert res.headers.get_content_type() == "application/json"
            assert json.loads(res.read().decode("utf-8")) == {"ok": True}
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as res:
            assert res.headers.get("X-Content-Type-Options") == "nosniff"
            assert "default-src" in (res.headers.get("Content-Security-Policy") or "")
            assert res.headers.get("Cache-Control") == "no-store"

        # 9. Agent errors are persisted as journal events and rendered after reload.
        data = urllib.parse.urlencode({"message": "fail case"}).encode("utf-8")
        req = urllib.request.Request(f"http://127.0.0.1:{port}/", data=data, method="POST")
        try:
            urllib.request.urlopen(req, timeout=15)
            raise AssertionError("fail case should return 500")
        except urllib.error.HTTPError as exc:
            assert exc.code == 500, exc.code
            body = exc.read().decode("utf-8")
            assert "model HTTP 400" in body, body
        journal = (workdir / ".blood-harness" / "session.jsonl").read_text(encoding="utf-8").splitlines()
        events = [json.loads(line) for line in journal if line.strip()]
        meters = [e for e in events if e.get("kind") == "meter"]
        edits = [e for e in events if e.get("kind") == "transcript_edit"]
        errors = [e for e in events if e.get("kind") == "error"]
        assert meters, "no meter events"
        assert errors and "model HTTP 400" in errors[-1]["text"], "persisted error event missing"
        assert all(e["text"].startswith("[harness] turn ") for e in meters)
        assert any("context " in e["text"] and "elapsed " in e["text"] for e in meters)
        assert edits, "no transcript edit events"
        outputs = list((workdir / ".blood-harness" / "log" / "outputs").glob("*.txt"))
        assert outputs, "no saved bash outputs"
        page = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5).read().decode("utf-8")
        assert "[harness] turn" in page
        assert "transcript" in page
        assert "<script" not in page
        assert "adopted model transcript edit" in page
        assert "class=\"error\"" in page and "model HTTP 400" in page

        # 10. New session gets its own state, appears in the sidebar, and can be reset.
        default_before = (workdir / ".blood-harness" / "session.jsonl").read_text(encoding="utf-8")
        opener = urllib.request.build_opener()
        req_new = urllib.request.Request(f"http://127.0.0.1:{port}/new", data=b"", method="POST")
        with opener.open(req_new, timeout=10) as res:
            new_page = res.read().decode("utf-8")
            new_path = urllib.parse.urlparse(res.geturl()).path
        sid = new_path.rstrip("/").split("/")[-1]
        assert new_path.startswith("/s/") and sid, new_path
        assert "class=\"sessions\"" in new_page
        assert f'href="/s/{sid}"' in new_page, new_page
        assert f'action="/s/{sid}"' in new_page, new_page
        data = urllib.parse.urlencode({"message": "fresh session case"}).encode("utf-8")
        req_msg = urllib.request.Request(f"http://127.0.0.1:{port}/s/{sid}", data=data, method="POST")
        with opener.open(req_msg, timeout=20) as res:
            res.read()
        new_journal = workdir / ".blood-harness" / "sessions" / sid / "session.jsonl"
        new_journal_text = new_journal.read_text(encoding="utf-8")
        assert "fresh session case" in new_journal_text and '"text":"fallback-ok"' in new_journal_text
        assert "fresh session case" not in (workdir / ".blood-harness" / "session.jsonl").read_text(encoding="utf-8")
        root_page = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5).read().decode("utf-8")
        assert f'href="/s/{sid}"' in root_page and "fresh session case" in root_page
        req_reset = urllib.request.Request(f"http://127.0.0.1:{port}/s/{sid}/reset", data=b"", method="POST")
        with opener.open(req_reset, timeout=10) as res:
            reset_page = res.read().decode("utf-8")
        assert "fresh session case" not in new_journal.read_text(encoding="utf-8")
        assert "fresh session case" not in reset_page
        assert (workdir / ".blood-harness" / "session.jsonl").read_text(encoding="utf-8") == default_before

        print(f"PASS fake model smoke: {len(events)} journal events, {len(meters)} meters, {len(edits)} edits, {len(errors)} errors, session switch ok")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
        fake.shutdown()
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
