import importlib.metadata as md
import subprocess
import sys

import copyscope


def test_installed():
    assert md.version("copyscope") == copyscope.__version__ == "0.1.0"
    assert (
        subprocess.check_output(
            [sys.executable, "-m", "copyscope", "--version"], text=True
        ).strip()
        == "copyscope 0.1.0"
    )
    subprocess.check_call(
        [
            sys.executable,
            "-c",
            "import sys, copyscope; assert not {'torch','pandas','pyarrow'} & sys.modules.keys()",
        ]
    )
