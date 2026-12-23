"""Exercise the actual loopback protocol against a disposable store."""

from http.client import HTTPConnection
import json
from threading import Thread

import pytest

from tools import delta_assistant as service


def test_local_session_writer_restart_and_stop(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DEFAULT_STORE", tmp_path)
    monkeypatch.setattr(service, "discover_local_models", lambda: {})
    opened = []
    monkeypatch.setattr(service.webbrowser, "open", opened.append)
    old_token = None
    for cycle in range(2):
        with service.writer(tmp_path), service.AssistantServer(tmp_path) as server:
            with pytest.raises(RuntimeError, match="already running"):
                with service.writer(tmp_path):
                    pytest.fail("second writer acquired lock")
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()

            def request(path, body=None, **headers):
                conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                try:
                    conn.request("POST" if body is not None else "GET", path,
                                 json.dumps(body) if body is not None else None, headers)
                    response = conn.getresponse()
                    return response.status, json.loads(response.read())
                finally:
                    conn.close()

            try:
                assert server.server_address[0] == "127.0.0.1"
                assert request("/session", Host="example.invalid")[0] == 403
                assert request("/session", **{"Sec-Fetch-Site": "cross-site"})[0] == 403
                assert request("/../experiences.jsonl")[0] == 404
                assert service.reopen(server.server_port)
                assert opened[-1] == server.origin
                code, session = request("/session")
                assert code == 200 and session["token"] != old_token
                headers = {"Origin": server.origin, "X-Delta-Session": session["token"],
                           "Content-Type": "application/json"}
                for wrong in ({"Origin": "https://other.invalid"}, {"X-Delta-Session": old_token or "wrong"}):
                    assert request("/stop", {"confirm": "stop"}, **{**headers, **wrong})[0] == 403
                assert request("/stop", {}, **headers)[0] == 404
                if cycle == 0:
                    assert request("/teach", {"key": "Atlas", "value": "West"}, **headers)[0] == 200
                else:
                    result = request("/ask", {"text": "Atlas?"}, **headers)
                    assert result[0] == 200 and result[1]["answer"] == "Atlas: West"
                old_token = session["token"]
                assert request("/stop", {"confirm": "stop"}, **headers) == (200, {"stopped": True})
                thread.join(timeout=2)
                assert not thread.is_alive()
            finally:
                server.shutdown()
        assert not server.assistant.idle.thread.is_alive()
