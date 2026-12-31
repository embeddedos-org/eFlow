"""Tests for ``python -m eflow.interpreter``: a flow it cannot run is reported, not a traceback."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from eflow import interpreter

REPO = Path(__file__).resolve().parents[1]
FAN_CONTROL = REPO / "eflow" / "flows" / "fan_control.json"
SENSOR = {"id": "t", "type": "sensor.tmp117"}


def run(flow, *args):
    return subprocess.run(
        [sys.executable, "-m", "eflow.interpreter", str(flow), *args],
        capture_output=True, text=True, cwd=REPO, check=False)


def flow_text(**changes):
    return json.dumps(
        {"flow": "f", "version": 1, "nodes": [SENSOR], "edges": [], **changes})


def assert_reported(result, *messages):
    assert "Traceback" not in result.stderr
    lines = result.stderr.splitlines()
    assert len(lines) == len(messages), result.stderr
    for line, message in zip(lines, messages):
        assert line.startswith("eflow.interpreter: ") and message in line
    assert result.stdout == ""
    assert result.returncode == 2


def test_missing_file(tmp_path):
    assert_reported(run(tmp_path / "missing.json"), "cannot read file: ")


@pytest.mark.parametrize("content", [b"{ bad", b"", b"\xff\xfe{"],
                         ids=["bad-json", "empty", "not-utf-8"])
def test_file_that_is_not_json(tmp_path, content):
    path = tmp_path / "flow.json"
    path.write_bytes(content)
    assert_reported(run(path), "invalid JSON: ")


@pytest.mark.parametrize("text, messages", [
    ("[]", ["must be a JSON object"]),
    (flow_text(nodes=[{"type": "sensor.tmp117"}]), ["'id' must be"]),
    (flow_text(edges=[{"from": "t:out"}]), ["missing required key 'to'"]),
    (flow_text(nodes=[{"type": "sensor.tmp117"}], edges=[{"from": "t:out"}]),
     ["'id' must be", "missing required key 'to'"]),
    (flow_text(nodes=[{"id": "t", "type": "no.such"}]), ["unknown type"]),
], ids=["array", "no-id", "no-to", "two-errors", "unknown-type"])
def test_invalid_flow(tmp_path, text, messages):
    path = tmp_path / "flow.json"
    path.write_text(text, encoding="utf-8")
    assert_reported(run(path), *messages)


def test_zero_ticks(tmp_path):
    path = tmp_path / "flow.json"
    path.write_text(flow_text(), encoding="utf-8")
    assert_reported(run(path, "--ticks", "0"), "ticks must be a positive integer")


def test_valid_flow_still_prints_its_summary():
    result = run(FAN_CONTROL, "--ticks", "5")
    assert result.returncode == 0
    assert "(5 samples) ==" in result.stdout


def test_unknown_top_level_key_still_runs(tmp_path):
    path = tmp_path / "flow.json"
    path.write_text(flow_text(note="kept"), encoding="utf-8")
    result = run(path)
    assert (result.returncode, result.stderr) == (0, "")


def test_file_run_by_its_path():
    script = REPO / "eflow" / "interpreter.py"
    result = subprocess.run(
        [sys.executable, str(script), str(FAN_CONTROL), "--ticks", "5"],
        capture_output=True, text=True, cwd=REPO, check=False)
    assert result.returncode == 0, result.stderr
    assert "(5 samples) ==" in result.stdout


def test_fault_while_running_is_not_blamed_on_the_flow(tmp_path, monkeypatch):
    def broken_step(*args):
        raise KeyError("internal")

    monkeypatch.setattr(interpreter._Node, "step", broken_step)
    path = tmp_path / "flow.json"
    path.write_text(flow_text(note="kept"), encoding="utf-8")
    with pytest.raises(KeyError, match="internal"):
        interpreter.main([str(path)])
