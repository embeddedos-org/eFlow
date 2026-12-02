"""Tests for run_flow rejecting non-positive tick counts."""
from __future__ import annotations

import subprocess
import sys

import pytest

from eflow.interpreter import FlowError, run_flow

MINIMAL_FLOW = {
    "flow": "test",
    "version": 1,
    "nodes": [{"id": "s", "type": "sensor.tmp117"}],
    "edges": [],
}


class TestRunFlowTicksValidation:
    def test_zero_ticks_raises(self):
        with pytest.raises(FlowError, match="positive integer"):
            run_flow(MINIMAL_FLOW, ticks=0)

    def test_negative_ticks_raises(self):
        with pytest.raises(FlowError, match="positive integer"):
            run_flow(MINIMAL_FLOW, ticks=-5)

    def test_positive_ticks_ok(self):
        log = run_flow(MINIMAL_FLOW, ticks=1)
        assert isinstance(log, dict)


class TestCliTicksValidation:
    def test_cli_zero_ticks_exits_2(self, tmp_path):
        import json
        from pathlib import Path
        repo = str(Path(__file__).resolve().parents[1])
        flow_file = tmp_path / "flow.json"
        flow_file.write_text(json.dumps(MINIMAL_FLOW))
        result = subprocess.run(
            [sys.executable, "-m", "eflow", "run", str(flow_file), "--ticks", "0"],
            capture_output=True, text=True, cwd=repo,
        )
        assert result.returncode == 2
        output = json.loads(result.stdout)
        assert output["ok"] is False
        assert any("positive" in e for e in output["errors"])

    def test_cli_negative_ticks_exits_2(self, tmp_path):
        import json
        from pathlib import Path
        repo = str(Path(__file__).resolve().parents[1])
        flow_file = tmp_path / "flow.json"
        flow_file.write_text(json.dumps(MINIMAL_FLOW))
        result = subprocess.run(
            [sys.executable, "-m", "eflow", "run", str(flow_file), "--ticks", "-3"],
            capture_output=True, text=True, cwd=repo,
        )
        assert result.returncode == 2
        output = json.loads(result.stdout)
        assert output["ok"] is False
