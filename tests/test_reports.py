import json
from pathlib import Path

import jsonschema
import numpy as np

import copyscope as cs


def test_reports(capsys, tmp_path):
    a = np.arange(1024, dtype=np.float32)
    path = "C:/private/<img onerror=alert(1)>.py"
    with cs.trace() as r:
        exec(compile("snapshot=np.copy(a)", path, "exec"), dict(np=np, a=a))
        b = np.asarray(a, dtype=np.float64)
    assert b.nbytes == 8192
    r.show()
    log = capsys.readouterr().err
    assert "12288" in log and "peak RAM" in log
    r.write_json(tmp_path / "a.json")
    r.write_html(tmp_path / "a.html")
    raw = (tmp_path / "a.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    html = (tmp_path / "a.html").read_text(encoding="utf-8")
    assert "<img" not in html and "private" not in html
    assert "0x" not in raw and str(a.ctypes.data) not in raw
    assert data["copied_bytes"] == 12288 and data["cast_bytes"] == 8192
    assert "12288" in html and "8192" in html
    assert data["events"][0]["file"] == "<img onerror=alert(1)>.py"
    schema = Path(__file__).parents[1] / "docs/report.schema.json"
    jsonschema.validate(data, json.loads(schema.read_text()))
    assert sum(e["copied_bytes"] for e in data["events"]) == 12288


def test_empty(capsys):
    with cs.trace() as r:
        pass
    r.show()
    assert "No operations observed" in capsys.readouterr().err
    assert r.to_dict()["status"] == "empty"


def test_repeated_input():
    x = np.arange(7)
    with cs.trace() as r:
        np.copy(x)
        np.copy(x)
        np.asarray([])
    assert r.to_dict()["status"] == "incomplete"
    assert r.events[0].source.ref == r.events[1].source.ref
    assert r.events[0].target.ref != r.events[1].target.ref
