import json
import runpy
from pathlib import Path

import pytest


def test_reject_modified_wheel(tmp_path):
    module = runpy.run_path(str(Path(__file__).parents[1] / "scripts/acceptance.py"))
    path = tmp_path / module["NAME"]
    path.write_bytes(b"synthetic sample")
    digest = module["verify"](path).split()[-1]
    (tmp_path / "evidence.json").write_text(
        json.dumps({"commit": "local", "sha256": {path.name: digest}})
    )
    assert "local" in module["verify"](path)
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        module["verify"](path)
