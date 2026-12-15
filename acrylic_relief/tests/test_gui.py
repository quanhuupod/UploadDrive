"""GUI front end: serves the page, lists inputs, rejects bad input and path traversal.
It only wraps the CLI (no engine logic), so no design numbers are tested here."""
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from acrylic_relief import gui


@pytest.fixture(scope="module")
def url():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), gui.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _req(u, data=None, headers=None):
    r = urllib.request.Request(u, data=data, headers=headers or {}, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(r) as f:
            return f.status, f.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_page_and_state(url):
    st, body = _req(url + "/")
    assert st == 200 and b"Acrylic Relief" in body
    st, body = _req(url + "/api/state")
    s = json.loads(body)
    assert "data/calibration.json" in s["inputs"] and "configs/calibration.json" in s["configs"]


def test_rejects_bad_json_and_bad_params(url):
    st, _ = _req(url + "/api/upload", b'{"x": 1}', {"X-Filename": "bad.json"})
    assert st == 400
    st, _ = _req(url + "/api/build", json.dumps({"input": "data/calibration.json", "extra": "abc"}).encode())
    assert st == 400
    st, _ = _req(url + "/api/build", json.dumps({"input": "../../etc/passwd"}).encode())
    assert st == 400


def test_no_path_traversal(url):
    st, _ = _req(url + "/out/..%2f..%2fREADME.md")
    assert st == 404
    assert gui._inside(gui.OUT, "../README.md") is None
    assert gui._safe_name("../../x y") == "x_y"
