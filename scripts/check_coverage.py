"""Enforce actual adapter execution and measure decision coverage separately."""

import json
from pathlib import Path
from xml.etree import ElementTree


def main():
    cases = ElementTree.parse("integration.xml").iter("testcase")
    passed = {
        case.attrib["classname"].split(".")[-1]
        for case in cases
        if not any(case.find(name) is not None for name in ("skipped", "failure", "error"))
    }
    missing = {"test_pandas", "test_arrow", "test_torch"} - passed
    if missing:
        raise SystemExit(f"No passing tests for {sorted(missing)}")
    summaries = {
        Path(key).stem: info["summary"]
        for key, info in json.loads(Path("coverage.json").read_text())["files"].items()
    }
    core = [
        "storage",
        "model",
        "trace",
        "budget",
        "pandas_adapter",
        "arrow_adapter",
        "torch_adapter",
    ]
    hit = sum(summaries[key]["covered_branches"] for key in core)
    total = sum(summaries[key]["num_branches"] for key in core)
    print(f"Core including adapters: {hit}/{total} branches")
    if not total or hit * 10 < total * 9:
        raise SystemExit("Measurement branch coverage below 90%")


if __name__ == "__main__":
    main()
